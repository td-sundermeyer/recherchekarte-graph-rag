import asyncio
import ipaddress
import socket

import httpx
import pytest

from app import fetch

PUBLIC = "93.184.216.34"
HTML = "<html><head><title>T</title></head><body>" + "".join(
    f"<p>Dies ist Absatz {i} mit genug Text, damit die Extraktion ihn als Inhalt erkennt und behält.</p>"
    for i in range(12)) + "</body></html>"


def fake_dns(monkeypatch, mapping, default=PUBLIC):
    def gai(host, port, *a, **k):
        try:
            ipaddress.ip_address(host)
            addr = host  # IP-Literal löst sich wie in echt selbst auf
        except ValueError:
            addr = mapping.get(host, default)
        fam = socket.AF_INET6 if ":" in addr else socket.AF_INET
        return [(fam, socket.SOCK_STREAM, 6, "", (addr, port))]
    monkeypatch.setattr(fetch.socket, "getaddrinfo", gai)


def run_one(handler, url="http://ok.example/"):
    async def go():
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler), follow_redirects=False) as c:
            return await fetch._fetch_one(c, asyncio.Semaphore(1), url)
    return asyncio.run(go())


@pytest.mark.parametrize("addr,ok", [
    ("127.0.0.1", False), ("10.0.0.5", False), ("192.168.1.1", False), ("172.16.0.1", False),
    ("169.254.169.254", False), ("0.0.0.0", False), ("224.0.0.1", False), ("100.64.0.1", False),
    ("::1", False), ("fe80::1", False), ("fc00::1", False), ("::ffff:127.0.0.1", False),
    ("::ffff:10.0.0.1", False), ("8.8.8.8", True), ("2606:4700:4700::1111", True),
])
def test_ip_allowed(addr, ok):
    assert fetch._ip_allowed(addr) is ok


def test_url_allowed_scheme_port_and_dns(monkeypatch):
    fake_dns(monkeypatch, {"intern.example": "10.1.2.3", "mixed.example": "10.1.2.3"})
    ok = lambda u: asyncio.run(fetch._url_allowed(u))
    assert ok("https://ok.example/x")
    assert ok("http://ok.example:80/x") and ok("https://ok.example:443/x")
    assert not ok("http://ok.example:8080/x")
    assert not ok("ftp://ok.example/x") and not ok("file:///etc/passwd")
    assert not ok("http://intern.example/")
    assert not ok("http://127.0.0.1/") and not ok("http://[::1]/")


def test_blocked_address_never_requested(monkeypatch):
    fake_dns(monkeypatch, {"intern.example": "127.0.0.1"})
    calls = []
    s = run_one(lambda r: calls.append(r) or httpx.Response(200), "http://intern.example/")
    assert not s.ok and s.error == "Adresse nicht erlaubt" and not calls


def test_redirect_to_private_is_blocked(monkeypatch):
    fake_dns(monkeypatch, {"intern.example": "10.0.0.1"})
    seen = []

    def handler(req):
        seen.append(req.url.host)
        return httpx.Response(302, headers={"location": "http://intern.example/secret"})
    s = run_one(handler)
    assert s.error == "Adresse nicht erlaubt" and seen == ["ok.example"]


def test_redirect_followed_manually_and_limited(monkeypatch):
    fake_dns(monkeypatch, {})

    def handler(req):
        if req.url.path == "/":
            return httpx.Response(301, headers={"location": "/ziel"})
        return httpx.Response(200, headers={"content-type": "text/html; charset=utf-8"}, content=HTML.encode())
    s = run_one(handler)
    assert s.ok, s.error

    loop = lambda req: httpx.Response(302, headers={"location": "/weiter"})
    assert run_one(loop).error == "Zu viele Weiterleitungen"


def test_size_limit(monkeypatch):
    fake_dns(monkeypatch, {})
    monkeypatch.setattr(fetch, "MAX_BYTES", 1000)

    def handler(req):
        return httpx.Response(200, headers={"content-type": "text/html"}, content=b"x" * 5000)
    assert run_one(handler).error == "Seite zu groß"


def test_content_type_checked_before_reading(monkeypatch):
    fake_dns(monkeypatch, {})
    s = run_one(lambda r: httpx.Response(200, headers={"content-type": "application/pdf"}, content=b"%PDF"))
    assert not s.ok and s.error.startswith("Kein HTML")


def test_slow_source_times_out(monkeypatch):
    fake_dns(monkeypatch, {})
    monkeypatch.setattr(fetch, "PER_SOURCE_TIMEOUT", 0.3)

    async def slow():
        yield b"<html>"
        await asyncio.sleep(5)
        yield b"</html>"

    def handler(req):
        return httpx.Response(200, headers={"content-type": "text/html"}, content=slow())
    s = run_one(handler)
    assert not s.ok and s.error == "Zeitüberschreitung"
