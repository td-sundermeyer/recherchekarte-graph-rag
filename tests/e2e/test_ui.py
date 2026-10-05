"""E2E-Klicktest der Oberfläche (Edge über Playwright). Nur mit E2E=1.

Start: $env:E2E=1; .venv\\Scripts\\python -m pytest tests/e2e -q
Nutzt eine Kopie von data/recherche.db (temporäres Verzeichnis), Untersuchungen 5 (TSMC) und 1 (Batterie).
Die Frage-Funktion kostet unter 1 Cent. Die echte Datenbank bleibt unberührt.
"""
import json
import os
import sqlite3
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import httpx
import pytest

pytest.importorskip("playwright")
from playwright.sync_api import sync_playwright  # noqa: E402

pytestmark = pytest.mark.skipif(os.environ.get("E2E") != "1", reason="E2E=1 nicht gesetzt")

ROOT = Path(__file__).resolve().parents[2]
PORT = 8014
BASE = f"http://127.0.0.1:{PORT}"
SHOTS = Path(os.environ.get("E2E_SHOTS", ROOT / "data" / "e2e_shots"))
TYPE_KEY = {"Unternehmen": "unternehmen", "Marke": "marke", "Produkt": "produkt", "Technologie": "technologie",
            "Organisation": "organisation", "Person / Sonstiges": "person_sonstiges"}


@pytest.fixture(scope="module")
def tmp_db():
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
        dst = Path(d) / "recherche.db"
        src_con = sqlite3.connect(str(ROOT / "data" / "recherche.db"))
        dst_con = sqlite3.connect(str(dst))
        try:
            src_con.backup(dst_con)  # konsistente Kopie, auch mit WAL
        finally:
            dst_con.close()
            src_con.close()
        yield str(dst)


@pytest.fixture(scope="module")
def server(tmp_db):
    env = dict(os.environ)
    env["BASIC_AUTH_USER"] = ""
    env["BASIC_AUTH_PASS"] = ""
    env["REQUIRE_AUTH"] = "0"
    env["AUTO_RESOLVE"] = "0"  # kein Auflösen beim Start (kostet API-Geld)
    env["DB_PATH"] = tmp_db
    proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app.main:app", "--port", str(PORT)],
        cwd=ROOT, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(60):
            try:
                if httpx.get(BASE + "/healthz", timeout=1).status_code == 200:
                    break
            except Exception:
                time.sleep(0.5)
        else:
            raise RuntimeError("Server startet nicht")
        yield proc
    finally:
        proc.terminate()  # nur dieser Prozess, nie alle python.exe
        try:
            proc.wait(10)
        except subprocess.TimeoutExpired:
            proc.kill()


@pytest.fixture(scope="module")
def page(server):
    SHOTS.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge", headless=True)
        ctx = browser.new_context(viewport={"width": 1500, "height": 900}, accept_downloads=True)
        pg = ctx.new_page()
        pg.errors = []
        pg.on("console", lambda m: pg.errors.append("console: " + m.text + " " + m.location.get("url", "")) if m.type == "error" else None)
        pg.on("pageerror", lambda e: pg.errors.append("pageerror: " + str(e)))
        yield pg
        browser.close()


def shot(page, name):
    page.screenshot(path=str(SHOTS / f"{name}.png"))


def open_inv(page, inv_id):
    page.goto("about:blank")
    page.goto(f"{BASE}/#{inv_id}")
    page.wait_for_function("window.__cy && window.__cy.nodes().length > 0")
    page.wait_for_timeout(300)


def rel_decision(inv_id, rel_id):
    data = httpx.get(f"{BASE}/api/investigations/{inv_id}").json()
    return next(r for r in data["relations"] if r["id"] == rel_id)["user_decision"]


def test_01_laden_liste_karte(page):
    page.goto(BASE + "/")
    page.wait_for_selector("#inv-list li")
    assert page.locator("#inv-list li").count() >= 5
    shot(page, "01_liste")
    open_inv(page, 5)
    assert page.locator("#head").is_visible()
    metrics = page.locator("#metrics").inner_text()
    assert "Kanten" in metrics and "45" in metrics and "Belegt" in metrics
    assert page.evaluate("window.__cy.nodes().length") > 5
    assert page.evaluate("window.__cy.edges().length") == 45
    shot(page, "02_karte")
    page.locator("#inv-list li").first.click()  # Klick in der Liste öffnet
    page.wait_for_selector("#head-q")
    assert page.locator("#head-q").inner_text().strip()


def test_01b_modal_filter_suche(page):
    open_inv(page, 5)
    # Modal Neue Recherche: öffnet, Beispiel füllt nur das Feld, Esc schließt
    page.locator("#new-btn").click()
    assert page.locator("#modal").is_visible()
    page.locator("#examples .chip").first.click()
    assert page.locator("#nq").input_value().strip()
    assert not page.locator("#progress").is_visible()
    page.keyboard.press("Escape")
    assert not page.locator("#modal").is_visible()
    page.locator("#new-btn").click()
    page.locator("#modal-close").click()
    assert not page.locator("#modal").is_visible()
    # Filter-Popover
    assert not page.locator("#filter-pop").is_visible()
    page.locator("#filter-btn").click()
    assert page.locator("#filter-pop").is_visible()
    assert page.locator("#filters .grp").count() >= 3
    page.keyboard.press("Escape")
    assert not page.locator("#filter-pop").is_visible()
    # Suche zentriert und wählt den Knoten
    name = page.evaluate("window.__cy.nodes().filter(n => n.style('display') !== 'none').sort((a, b) => b.degree() - a.degree())[0].data('name')")
    page.fill("#search", name[:5])
    page.wait_for_selector("#search-res li")
    page.press("#search", "Enter")
    page.wait_for_function("window.__cy.nodes(':selected').length === 1")
    assert page.evaluate("window.__cy.nodes(':selected')[0].data('name')").lower().startswith(name[:5].lower()) or name[:5].lower() in page.evaluate("window.__cy.nodes(':selected')[0].data('name')").lower()
    assert name[:5].lower() in page.locator("#beleg h2").inner_text().lower()
    shot(page, "02b_suche")


def test_02_kante_beleg_entscheidung(page):
    open_inv(page, 5)
    rel_id = page.evaluate("parseInt(window.__cy.edges()[0].id().slice(1))")
    assert rel_decision(5, rel_id) is None
    page.evaluate("window.__cy.edges()[0].emit('tap')")
    page.wait_for_selector("#beleg blockquote")
    box = page.locator("#beleg")
    assert box.locator("blockquote").first.inner_text().strip()
    assert box.locator("a[href^='http']").count() >= 1
    assert box.locator(".badge").count() >= 1
    assert box.get_by_role("button", name="Bestätigen").is_visible()
    assert box.get_by_role("button", name="Verwerfen").is_visible()
    shot(page, "03_belegpanel")
    try:
        box.get_by_role("button", name="Bestätigen").click()
        page.wait_for_function("document.querySelector('#beleg .dec-on')")
        assert rel_decision(5, rel_id) == "bestaetigt"
        shot(page, "04_bestaetigt")
    finally:
        httpx.post(f"{BASE}/api/relations/{rel_id}/decision", json={"decision": None})
    assert rel_decision(5, rel_id) is None


def test_03_knoten_weiterrecherchieren(page):
    open_inv(page, 5)
    page.evaluate("window.__cy.nodes()[0].emit('tap')")
    page.wait_for_selector("#beleg dl.kv")
    assert "Aliase" in page.locator("#beleg").inner_text()
    btn = page.get_by_role("button", name="Weiterrecherchieren")
    assert btn.is_visible()
    name = page.locator("#beleg h2").inner_text()
    btn.click()
    assert name in page.locator("#nq").input_value()
    assert page.locator("#modal").is_visible()
    assert not page.locator("#progress").is_visible()  # nicht abgesendet
    shot(page, "05_knoten")
    page.keyboard.press("Escape")


def test_04_filter(page):
    open_inv(page, 5)
    page.locator("#filter-btn").click()
    labels = page.locator("#filters .grp").first.locator("label")
    assert labels.count() >= 2
    label = labels.nth(1)
    typ = TYPE_KEY[label.inner_text().strip()]
    assert page.evaluate(f"window.__cy.nodes('[type = \"{typ}\"]').length") > 0
    label.locator("input").uncheck()
    assert page.evaluate(f"window.__cy.nodes('[type = \"{typ}\"]').map(n => n.style('display') !== 'none').filter(v => v).length") == 0
    shot(page, "06_filter")
    label.locator("input").check()
    page.keyboard.press("Escape")
    assert page.evaluate(f"window.__cy.nodes('[type = \"{typ}\"]').map(n => n.style('display') !== 'none').filter(v => !v).length") == 0


def test_05_fragen(page):
    open_inv(page, 5)
    page.locator(".tab[data-tab=fragen]").click()
    page.locator(".seg-btn[data-mode=both]").click()
    page.fill("#aq", "Welche Kunden hat TSMC?")
    page.locator("#ask-btn").click()
    page.wait_for_function("document.querySelectorAll('#answers .answer').length >= 2", timeout=120000)
    assert page.locator("#answers .answer").count() == 2  # Vergleich: zwei Antworten
    heads = page.locator("#answers .answer-head").all_inner_texts()
    assert heads == ["RAG", "Graph"], heads
    total_q = len(httpx.get(f"{BASE}/api/investigations/5").json()["questions"])
    assert page.locator("#history .hist-item").count() == total_q - 2  # neueste Antworten nicht doppelt im Verlauf
    refs = page.locator("#answers .answer button.ref")
    assert refs.count() >= 1, page.locator("#answers").inner_text()
    shot(page, "07_antwort")
    texts = [refs.nth(i).get_attribute("data-ref") for i in range(refs.count())]
    k = next((i for i, t in enumerate(texts) if t.startswith("K")), None)
    if k is not None:
        num = texts[k][1:]
        refs.nth(k).click()
        page.wait_for_selector("#beleg h2")
        assert "K" + num in page.locator("#beleg dl.kv").inner_text()
        assert page.evaluate(f"window.__cy.getElementById('k{num}').selected()")
        shot(page, "08_verweis_kante")
    a = next((i for i, t in enumerate(texts) if t.startswith("A")), None)
    if a is not None:
        page.locator(".tab[data-tab=fragen]").click()
        refs.nth(a).click()
        page.wait_for_selector("#beleg .chunk-text")
        shot(page, "09_verweis_abschnitt")
    assert k is not None or a is not None


def test_05b_hinweis_und_antwortformat(page):
    open_inv(page, 5)
    n_ok = sum(1 for x in httpx.get(f"{BASE}/api/investigations/5").json()["sources"] if x["ok"])
    page.locator(".tab[data-tab=fragen]").click()
    scope = page.locator("#ask-scope")
    assert f"Durchsucht nur die {n_ok} geladenen Quellen" in scope.inner_text()
    page.fill("#aq", "Welche Zulieferer liefern an Sony?")
    scope.get_by_role("link", name="Neue Recherche").click()
    assert page.locator("#modal").is_visible()
    assert page.locator("#nq").input_value() == "Welche Zulieferer liefern an Sony?"
    assert "Tipp: Nach Beziehungen fragen" in page.locator("#modal").inner_text()
    assert not page.locator("#progress").is_visible()
    page.keyboard.press("Escape")
    mock = "\n".join([
        "1. **Kurzantwort:** Sony wird nicht direkt beliefert.",
        "2. **Belege:**",
        "- TSMC fertigt Chips [K1].",
        "3. **Nicht belegt:** Zulieferer von Sony sind in den Quellen nicht genannt.",
    ])

    def handler(route):
        route.fulfill(status=200, content_type="application/json", body=json.dumps(
            {"answer": mock, "context_ids": ["K1"], "tokens_in": 1, "tokens_out": 1, "cost_usd": 0, "latency_s": 0.1}))
    page.route("**/api/investigations/*/ask", handler)
    try:
        page.locator(".seg-btn[data-mode=rag]").click()
        page.locator("#ask-btn").click()
        page.wait_for_selector("#answers .answer")
        ans = page.locator("#answers .answer")
        assert ans.locator(".asec-title").all_text_contents() == ["Kurzantwort", "Belege", "Nicht belegt"]
        assert "1." not in ans.locator(".asec-title").first.text_content()
        assert ans.locator(".asec.nicht-belegt").is_visible()
        assert ans.locator(".asec.belege li").count() == 1 and ans.locator("button.ref").count() == 1
        btn = page.get_by_role("button", name="Dazu neu recherchieren")
        assert btn.count() == 1
        os.makedirs(SHOTS, exist_ok=True)
        shot(page, "07b_antwort_format")
        btn.click()
        assert page.locator("#modal").is_visible()
        assert page.locator("#nq").input_value() == "Welche Zulieferer liefern an Sony?"
        assert not page.locator("#progress").is_visible()
        page.keyboard.press("Escape")
    finally:
        page.unroute("**/api/investigations/*/ask", handler)


def test_06_export_import(page, tmp_path):
    open_inv(page, 1)
    with page.expect_download() as dl:
        page.locator("#export-btn").click()
    f = tmp_path / "export.json"
    dl.value.save_as(str(f))
    data = json.loads(f.read_text(encoding="utf-8"))
    assert data["relations"]
    before = len(httpx.get(BASE + "/api/investigations").json())
    page.locator("#import-file").set_input_files(str(f))
    page.wait_for_function(f"document.querySelectorAll('#inv-list li').length > {before}")
    rows = httpx.get(BASE + "/api/investigations").json()
    assert len(rows) >= before + 1
    new_id = max(r["id"] for r in rows)
    print("IMPORT_ID", new_id)
    (SHOTS / "import_id.txt").write_text(str(new_id))
    shot(page, "10_import")


def test_07_handy(page):
    page.set_viewport_size({"width": 390, "height": 844})
    open_inv(page, 5)
    page.evaluate("window.__cy.edges()[0].emit('tap')")
    page.wait_for_timeout(500)
    shot(page, "11_handy")
    page.screenshot(path=str(SHOTS / "11_handy_voll.png"), full_page=True)
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    page.set_viewport_size({"width": 1500, "height": 900})


def test_99_keine_konsolenfehler(page):
    assert page.errors == []
