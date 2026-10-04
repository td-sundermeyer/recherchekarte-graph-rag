from __future__ import annotations

import asyncio
import ipaddress
import socket
from dataclasses import dataclass
from datetime import datetime, timezone

import httpx
import trafilatura

from .config import Settings, get_settings

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36"
)
# Wikipedia und andere sperren gefälschte Browser-Kennungen, wollen aber eine ehrliche Bot-Kennung
BOT_USER_AGENT = "Recherchekarte/0.1 (Kursprojekt; https://td-sundermeyer.de)"
MIN_TEXT = 300
MAX_BYTES = 3 * 1024 * 1024
MAX_REDIRECTS = 5
PER_SOURCE_TIMEOUT = 20.0
TOTAL_TIMEOUT = 60.0


@dataclass
class Source:
    url: str
    title: str
    text: str
    fetched_at: str
    ok: bool
    error: str | None = None


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class FetchRefused(Exception):
    """Abruf bewusst abgebrochen (Adresse, Größe, Weiterleitungen)."""


def _ip_allowed(addr: str) -> bool:
    try:
        ip = ipaddress.ip_address(addr.split("%")[0])
    except ValueError:
        return False
    mapped = getattr(ip, "ipv4_mapped", None)
    if mapped is not None:
        ip = mapped
    if (ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved
            or ip.is_multicast or ip.is_unspecified):
        return False
    return ip.is_global


async def _url_allowed(url: str) -> bool:
    """Nur http(s) auf Port 80/443 und nur öffentliche Adressen (Schutz vor SSRF)."""
    try:
        u = httpx.URL(url)
        port = u.port
    except Exception:
        return False
    host = u.host
    if u.scheme not in ("http", "https") or not host or port not in (None, 80, 443):
        return False
    try:
        infos = await asyncio.to_thread(socket.getaddrinfo, host, port or (443 if u.scheme == "https" else 80),
                                        0, socket.SOCK_STREAM)
    except OSError:
        return False
    addrs = {i[4][0] for i in infos}
    return bool(addrs) and all(_ip_allowed(a) for a in addrs)


@dataclass
class _Page:
    status: int
    ctype: str
    html: str


async def _get(client: httpx.AsyncClient, url: str, headers: dict | None = None) -> _Page:
    """GET mit manuellen Weiterleitungen (jedes Ziel wird geprüft) und Größenlimit."""
    for _ in range(MAX_REDIRECTS + 1):
        if not await _url_allowed(url):
            raise FetchRefused("Adresse nicht erlaubt")
        async with client.stream("GET", url, headers=headers) as r:
            loc = r.headers.get("location")
            if r.status_code in (301, 302, 303, 307, 308) and loc:
                url = str(httpx.URL(url).join(loc))
                continue
            ctype = r.headers.get("content-type", "").lower()
            if r.status_code >= 400 or "html" not in ctype:
                return _Page(r.status_code, ctype, "")
            try:
                if int(r.headers.get("content-length", "0")) > MAX_BYTES:
                    raise FetchRefused("Seite zu groß")
            except ValueError:
                pass
            buf = bytearray()
            async for part in r.aiter_bytes():
                buf += part
                if len(buf) > MAX_BYTES:
                    raise FetchRefused("Seite zu groß")
            return _Page(r.status_code, ctype, bytes(buf).decode(r.encoding or "utf-8", errors="replace"))
    raise FetchRefused("Zu viele Weiterleitungen")


async def _fetch_body(client: httpx.AsyncClient, url: str) -> Source:
    try:
        page = await _get(client, url)
        if page.status == 403:
            page = await _get(client, url, {"User-Agent": BOT_USER_AGENT})
        if page.status >= 400:
            return Source(url, "", "", _now(), False, f"HTTP {page.status}")
        if "html" not in page.ctype:
            return Source(url, "", "", _now(), False, f"Kein HTML ({page.ctype or 'unbekannt'})")
        html = page.html
        text = await asyncio.to_thread(
            trafilatura.extract,
            html,
            include_comments=False,
            include_tables=True,
            favor_precision=True,
        )
        title = ""
        try:
            meta = await asyncio.to_thread(trafilatura.extract_metadata, html)
            title = (meta.title or "") if meta else ""
        except Exception:
            pass
        if not text or len(text) < MIN_TEXT:
            return Source(url, title, text or "", _now(), False, "Text zu kurz oder leer")
        return Source(url, title, text, _now(), True, None)
    except FetchRefused as e:
        return Source(url, "", "", _now(), False, str(e))
    except Exception as e:
        return Source(url, "", "", _now(), False, f"{type(e).__name__}: {e}"[:200])


async def _fetch_one(client: httpx.AsyncClient, sem: asyncio.Semaphore, url: str) -> Source:
    async with sem:
        try:
            return await asyncio.wait_for(_fetch_body(client, url), PER_SOURCE_TIMEOUT)
        except asyncio.TimeoutError:
            return Source(url, "", "", _now(), False, "Zeitüberschreitung")


async def _fetch_all(urls: list[str], settings: Settings) -> list[Source]:
    sem = asyncio.Semaphore(6)
    headers = {"User-Agent": USER_AGENT, "Accept": "text/html,application/xhtml+xml;q=0.9,*/*;q=0.8"}
    async with httpx.AsyncClient(
        timeout=settings.fetch_timeout, follow_redirects=False, headers=headers
    ) as client:
        tasks = [asyncio.ensure_future(_fetch_one(client, sem, u)) for u in urls]
        if tasks:
            await asyncio.wait(tasks, timeout=TOTAL_TIMEOUT)
        out: list[Source] = []
        for u, t in zip(urls, tasks):
            if t.done() and not t.cancelled() and t.exception() is None:
                out.append(t.result())
            else:
                t.cancel()
                out.append(Source(u, "", "", _now(), False, "Zeitüberschreitung"))
        return out


def fetch_all(urls: list[str], settings: Settings | None = None) -> list[Source]:
    settings = settings or get_settings()
    return asyncio.run(_fetch_all(urls, settings))
