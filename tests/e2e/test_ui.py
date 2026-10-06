"""E2E-Klicktest der Oberfläche (Edge über Playwright). Nur mit E2E=1.

Start: $env:E2E=1; .venv\\Scripts\\python -m pytest tests/e2e -q
Nutzt eine Kopie von data/recherche.db (temporäres Verzeichnis), Untersuchungen 5 (TSMC) und 1 (Batterie).
Die Frage-Funktion kostet unter 1 Cent. Die echte Datenbank bleibt unberührt.
"""
import json
import os
import re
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
    env["RELEVANCE_LAZY_EMBED"] = "0"  # kein API-Aufruf beim Laden, sonst kann der Test an langsamen Antworten hängen
    env["DB_PATH"] = tmp_db
    proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app.main:app", "--port", str(PORT)],
        cwd=ROOT, env=env,
        stdout=open(os.environ["E2E_SERVER_LOG"], "w") if os.environ.get("E2E_SERVER_LOG") else subprocess.DEVNULL,
        stderr=subprocess.STDOUT)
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
        ctx.add_init_script("try { if (!sessionStorage.getItem('e2e_keep_help')) localStorage.setItem('rk_help_seen', '1'); } catch (e) {}")
        pg = ctx.new_page()
        pg.errors = []
        pg.on("console", lambda m: pg.errors.append("console: " + m.text + " " + m.location.get("url", "")) if m.type == "error" and "/suggestions" not in (m.text + m.location.get("url", "")) and "/briefing" not in (m.text + m.location.get("url", "")) else None)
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
    page.wait_for_function("document.querySelector('#metrics').innerText.includes('45')")  # Zähleffekt abwarten
    metrics = page.locator("#metrics").inner_text()
    assert "Kanten" in metrics and "45" in metrics and "Belegt" in metrics
    assert page.evaluate("window.__cy.nodes().length") > 5
    assert page.evaluate("window.__cy.edges('[status]').length") == 45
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
    page.evaluate("window.__cy.edges()[0].emit('tap'), null")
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
    page.evaluate("window.__cy.nodes()[0].emit('tap'), null")
    page.wait_for_selector("#beleg .node-panel")
    assert "Aliase" in page.locator("#beleg").inner_text()
    btn = page.get_by_role("button", name="Zur Karte hinzufügen", exact=True)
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
    vis_js = f"window.__cy.nodes('[type = \"{typ}\"]').filter(n => n.style('display') !== 'none').length"
    vis_before = page.evaluate(vis_js)
    label.locator("input").uncheck()
    assert page.evaluate(f"window.__cy.nodes('[type = \"{typ}\"]').map(n => n.style('display') !== 'none').filter(v => v).length") == 0
    shot(page, "06_filter")
    label.locator("input").check()
    page.keyboard.press("Escape")
    assert page.evaluate(vis_js) == vis_before  # Inseln im Kernnetz-Modus bleiben ausgeblendet


def test_05_fragen(page):
    # Gemockt, keine API-Kosten: je Modus eine Antwort mit Verweis auf eine echte Kante und einen echten Abschnitt
    d5 = httpx.get(f"{BASE}/api/investigations/5").json()
    rel = next(r for r in d5["relations"] if r["evidences"])
    rid, cid = rel["id"], rel["evidences"][0]["chunk_id"]

    def handler(route):
        mode = json.loads(route.request.post_data)["mode"]
        body = "\n".join([f"1. **Kurzantwort:** Antwort im Modus {mode} [K{rid}].", "2. **Belege:**", f"- Beleg [K{rid}] und [A{cid}]."])
        route.fulfill(status=200, content_type="application/json", body=json.dumps(
            {"answer": body, "context_ids": [f"K{rid}"], "tokens_in": 1, "tokens_out": 1, "cost_usd": 0, "latency_s": 0.1, "paths": []}))
    page.route("**/api/investigations/*/ask", handler)
    try:
        open_inv(page, 5)
        page.locator(".tab[data-tab=fragen]").click()
        page.locator(".mode-card[data-mode=both]").click()
        page.fill("#aq", "Welche Kunden hat TSMC?")
        page.locator("#ask-btn").click()
        page.wait_for_function("document.querySelectorAll('#answers .answer').length >= 2", timeout=30000)
        assert page.locator("#answers .answer").count() == 2  # Vergleich: zwei Antworten
        _test_05_rest(page, d5)
    finally:
        page.unroute("**/api/investigations/*/ask", handler)
        page.locator(".tab[data-tab=fragen]").click()
        page.locator(".mode-card[data-mode=graph]").click()


def _test_05_rest(page, d5):
    heads = page.locator("#answers .answer-head .mode-name").all_inner_texts()
    assert heads[0].startswith("Dem Netz folgen Graph") and heads[1].startswith("Textstellen suchen RAG"), heads  # Graph zuerst, daneben der Fachbegriff klein
    assert page.locator("#answers .answer-head").get_by_role("button", name="Antwort schließen").count() == 2
    total_q = len(d5["questions"])
    assert page.locator("#history .hist-item").count() == total_q  # neueste Antworten nicht doppelt im Verlauf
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
        page.locator(".mode-card[data-mode=rag]").click()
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
        page.locator(".mode-card[data-mode=graph]").click()


def test_06_export_import(page, tmp_path):
    open_inv(page, 1)
    page.locator("#export-btn").click()
    assert page.locator("#export-report").is_visible() and page.locator("#export-json").is_visible()
    with page.expect_download() as dl:
        page.locator("#export-json").click()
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
    page.evaluate("window.__cy.edges()[0].emit('tap'), null")
    page.wait_for_timeout(500)
    shot(page, "11_handy")
    # Ganzseitiger Screenshot entfernt: Edge headless blieb damit in langen Läufen hängen (05.10.)
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    page.set_viewport_size({"width": 1500, "height": 900})


# ---- Phase B: Fokus, Pfade, Verbindung finden, Erweitern, Schritte, zentrale Akteure ----
def _inv28():
    return httpx.get(f"{BASE}/api/investigations/28").json()


def _ent(data, name):
    return next(e for e in data["entities"] if e["name"] == name)


def _paths(a, b):
    return httpx.get(f"{BASE}/api/investigations/28/path", params={"a": a, "b": b}).json()["paths"]


def _components(data):
    parent = {e["id"]: e["id"] for e in data["entities"]}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    for r in data["relations"]:
        parent[find(r["subject_id"])] = find(r["object_id"])
    comps = {}
    for e in data["entities"]:
        comps.setdefault(find(e["id"]), []).append(e["id"])
    linked = {r["subject_id"] for r in data["relations"]} | {r["object_id"] for r in data["relations"]}
    return sorted(([i for i in c if i in linked] for c in comps.values()), key=len, reverse=True)


def _pick(page, field, name):
    page.fill(f"#{field}", name)
    page.locator(f"#{field}-res li", has_text=name).first.click()


def test_08_antwort_fokus_und_pfadkette(page):
    d = _inv28()
    bmw, vw = _ent(d, "BMW")["id"], _ent(d, "Volkswagen")["id"]
    paths = [[st["relation_id"] for st in p] for p in _paths(bmw, vw)]
    assert len(paths) >= 2
    p1, p2 = paths[0], paths[1]
    mock = "\n".join([
        f"1. **Kurzantwort:** BMW und Volkswagen hängen über zwei Wege zusammen [K{p1[0]}, K{p1[1]}].",
        "2. **Belege:**",
        f"- Erster Weg [K{p1[0]}] und [K{p1[1]}].",
        f"- Zweiter Weg [K{p2[0]}] und [K{p2[1]}].",
    ])
    flat = set(p1) | set(p2)

    def handler(route):
        route.fulfill(status=200, content_type="application/json", body=json.dumps(
            {"answer": mock, "context_ids": [], "tokens_in": 1, "tokens_out": 1, "cost_usd": 0, "latency_s": 0.1, "paths": [p1, p2]}))
    open_inv(page, 28)
    page.route("**/api/investigations/*/ask", handler)
    try:
        page.locator(".tab[data-tab=fragen]").click()
        page.fill("#aq", "Wie hängen BMW und Volkswagen zusammen?")
        page.locator("#ask-btn").click()
        page.wait_for_selector("#answers .answer")
        page.wait_for_function("window.__cy.edges('.fo').length > 0")
        assert page.evaluate("window.__cy.edges('.fo').length") == len(flat)
        assert page.evaluate("window.__cy.edges('.pe').length") == len(flat)
        assert page.evaluate("window.__cy.nodes('.fn').length") >= 3
        assert page.evaluate("window.__cy.elements('.dim').length") > 50
        chip = page.locator("#focus-chip")
        assert chip.is_visible()
        txt = chip.inner_text()
        assert "Antwort auf der Karte" in txt and f"{len(flat)} Kanten" in txt and "2 Pfade" in txt, txt
        # Pfadkette in der Antwort: zwei Ketten, Namen als Chips
        assert page.locator("#answers .pchain").count() == 2
        first = page.locator("#answers .pchain").first.inner_text()
        assert "BMW" in first and "Volkswagen" in first
        page.locator("#answers .parrow").first.click()
        assert page.evaluate("window.__cy.edges(':selected').length") == 1
        # Hover über einen Stichpunkt markiert dessen Verweise
        page.locator("#answers .asec.belege li").first.hover()
        assert page.evaluate("window.__cy.edges('.pv').length") == 2
        shot(page, "12_antwort_fokus")
        # Verweis-Chip öffnet weiter den Beleg
        page.locator("#answers button.ref").first.click()
        page.wait_for_selector("#beleg dl.kv")
        page.locator("#focus-clear").click()
        page.wait_for_function("window.__cy.elements('.dim').length === 0")
        assert not chip.is_visible()
        assert page.evaluate("window.__cy.edges('.fo').length") == 0
    finally:
        page.unroute("**/api/investigations/*/ask", handler)


def test_09_verbindung_finden(page):
    d = _inv28()
    bmw, vw = _ent(d, "BMW")["id"], _ent(d, "Volkswagen")["id"]
    open_inv(page, 28)
    page.locator("#connect-btn").click()
    assert page.locator("#connect-bar").is_visible()
    _pick(page, "c-from", "BMW")
    _pick(page, "c-to", "Volkswagen")
    page.wait_for_selector("#beleg .path-st")
    n_paths = len(_paths(bmw, vw))
    assert page.locator("#beleg .sec-title").count() == n_paths
    assert page.locator("#beleg .path-st").count() >= 2 * n_paths
    assert "Verbindung BMW bis Volkswagen" in page.locator("#focus-chip").inner_text()
    assert page.evaluate("window.__cy.edges('.pe').length") >= 4
    shot(page, "13_verbindung")
    page.locator("#focus-clear").click()
    # Kein Pfad: zwei Knoten aus verschiedenen Netzen
    comps = _components(d)
    a, b = comps[0][0], comps[1][0]
    name_a = next(e["name"] for e in d["entities"] if e["id"] == a)
    name_b = next(e["name"] for e in d["entities"] if e["id"] == b)
    assert _paths(a, b) == []
    page.locator("#c-from").fill("")
    _pick(page, "c-from", name_a)
    page.locator("#c-to").fill("")
    _pick(page, "c-to", name_b)
    page.wait_for_selector("#beleg .path-nohit")
    assert f"In dieser Karte gibt es keine Verbindung zwischen {name_a} und {name_b}" in page.locator("#beleg .path-nohit").inner_text()
    shot(page, "14_keine_verbindung")
    page.get_by_role("button", name="Zur Karte hinzufügen").click()
    assert page.locator("#modal").is_visible()
    assert page.locator("#modal-mode .seg-btn.active").get_attribute("data-mm") == "extend"
    assert page.locator("#nq").input_value() == f"Welche Verbindungen gibt es zwischen {name_a} und {name_b}?"
    assert not page.locator("#progress").is_visible()  # nicht abgesendet
    page.keyboard.press("Escape")


def test_10_modal_umschaltung_erweitern(page):
    open_inv(page, 28)
    page.locator("#new-btn").click()
    assert page.locator("#modal-mode").is_visible()
    assert page.locator("#modal-mode .seg-btn.active").get_attribute("data-mm") == "new"
    assert page.locator("#modal-title").inner_text() == "Neue Recherche"
    page.keyboard.press("Escape")
    page.evaluate("window.__cy.nodes()[0].emit('tap'), null")
    page.get_by_role("button", name="Zur Karte hinzufügen", exact=True).click()
    assert page.locator("#modal-mode .seg-btn.active").get_attribute("data-mm") == "extend"
    assert page.locator("#modal-title").inner_text() == "Zur Karte hinzufügen"
    assert page.locator("#extend-note").is_visible()
    shot(page, "15_modal_erweitern")
    page.locator("#modal-mode").get_by_role("button", name="Neue Untersuchung").click()
    assert page.locator("#modal-title").inner_text() == "Neue Recherche"
    page.keyboard.press("Escape")
    assert not page.locator("#progress").is_visible()
    # ohne offene Untersuchung gibt es die Umschaltung nicht
    page.goto("about:blank")
    page.goto(BASE + "/")
    page.wait_for_selector("#inv-list li")
    page.locator("#new-btn").click()
    assert not page.locator("#modal-mode").is_visible()
    page.keyboard.press("Escape")


def test_11_schritte_und_zentrale_akteure(page):
    open_inv(page, 28)
    chips = page.locator("#head-steps .step-chip")
    assert chips.count() >= 2
    assert chips.first.inner_text() == "Start"
    assert chips.nth(1).inner_text().startswith("+ ")
    assert "Quellen" in chips.nth(1).get_attribute("title")
    assert "Vernetzung" in page.locator("#metrics").inner_text()
    assert page.evaluate("window.__cy.nodes('.newer').length") > 0  # neue Knoten dauerhaft markiert
    chips.nth(1).click()
    page.wait_for_function("window.__cy.elements('.fo').length > 0")
    assert "Neu in diesem Schritt" in page.locator("#focus-chip").inner_text()
    page.locator("#focus-clear").click()
    box = page.locator("#beleg")
    assert "zentrale akteure" in box.inner_text().lower()
    assert page.locator("#beleg .actor").count() == 6
    assert "Verbindung finden" in box.locator(".tipp").inner_text()
    shot(page, "16_schritte_akteure")
    name = page.locator("#beleg .actor .nm").first.inner_text()
    page.locator("#beleg .actor").first.click()
    page.wait_for_selector("#beleg .node-panel")
    assert page.locator("#beleg h2").inner_text() == name
    page.get_by_role("button", name="Verbindung zu …").click()
    assert page.locator("#connect-bar").is_visible() and page.locator("#c-from").input_value() == name
    page.keyboard.press("Escape")


def test_12_quellen_reiter(page):
    open_inv(page, 28)
    d = _inv28()
    page.locator(".tab[data-tab=quellen]").click()
    assert page.locator("#tab-quellen").is_visible() and not page.locator("#tab-beleg").is_visible()
    n_ok = sum(1 for x in d["sources"] if x["ok"])
    sm = page.locator("#quellen .q-sum").inner_text()
    assert f"{n_ok} von {len(d['sources'])} Quellen geladen" in sm and "Domain" in sm and "Selection Bias" in sm, sm
    rows = page.locator("#quellen .src-row:not(.failed)")
    assert rows.count() == n_ok
    assert rows.first.locator(".src-ava").inner_text().strip() and rows.first.locator(".pill.ok").is_visible()
    assert "Öffnen" in rows.first.locator(".src-foot a").inner_text()
    n_bad = len(d["sources"]) - n_ok
    if n_bad:
        assert f"{n_bad} " in page.locator("#quellen .src-bad summary").inner_text()
    shot(page, "17_quellen")
    dom = rows.first.locator(".src-dom").inner_text().split()[0].strip()
    rows.first.locator(".src-main").click()
    page.wait_for_function("window.__cy.edges('.fo').length > 0")
    txt = page.locator("#focus-chip").inner_text()
    assert f"Quelle: {dom}" in txt and "Kante" in txt, txt
    assert page.locator("#quellen .src-row.on").count() == 1
    page.locator("#focus-clear").click()
    page.wait_for_function("window.__cy.elements('.dim').length === 0")
    assert page.locator("#quellen .src-row.on").count() == 0


def test_13_export_menue_bericht(page):
    open_inv(page, 28)
    page.locator("#export-btn").click()
    assert page.locator("#export-pop").is_visible()
    items = page.locator("#export-pop .menu-item").all_inner_texts()
    assert any("Bericht (Markdown)" in t for t in items) and any("Daten (JSON)" in t for t in items), items
    page.keyboard.press("Escape")
    assert not page.locator("#export-pop").is_visible()
    # Bericht mit gemocktem Endpunkt: Dateiname aus Content-Disposition
    def handler(route):
        route.fulfill(status=200, content_type="text/markdown; charset=utf-8", body="# Bericht",
                      headers={"Content-Disposition": 'attachment; filename="recherche-28-test.md"'})
    page.route("**/api/investigations/*/report", handler)
    try:
        page.locator("#export-btn").click()
        with page.expect_download() as dl:
            page.locator("#export-report").click()
        assert dl.value.suggested_filename == "recherche-28-test.md"
    finally:
        page.unroute("**/api/investigations/*/report", handler)
    # Fehler wird freundlich angezeigt
    page.route("**/api/investigations/*/report", lambda r: r.fulfill(status=500, content_type="application/json", body='{"detail": "Kaputt"}'))
    try:
        page.locator("#export-btn").click()
        page.locator("#export-report").click()
        page.wait_for_selector("#toast:not([hidden])")
        assert "Bericht nicht möglich" in page.locator("#toast").inner_text()
        page.errors[:] = [e for e in page.errors if "/report" not in e]  # erwarteter 500er aus dem Mock
    finally:
        page.unroute("**/api/investigations/*/report")


def test_14_kurzhilfe_leerzustand_kuerzel(page):
    page.goto("about:blank")
    page.goto(BASE + "/")
    page.wait_for_selector("#inv-list li")
    # Leerzustand: Chips öffnen das Modal vorbefüllt
    assert page.locator("#empty").is_visible()
    chips = page.locator("#empty-examples .chip")
    assert chips.count() == 3
    q = chips.first.inner_text()
    chips.first.click()
    assert page.locator("#modal").is_visible() and page.locator("#nq").input_value() == q
    page.keyboard.press("Escape")
    # Kurzhilfe per Knopf
    assert not page.locator("#help-modal").is_visible()
    page.locator("#help-btn").click()
    assert page.locator("#help-modal").is_visible()
    assert page.locator("#help-modal .help-steps li").count() == 4
    assert "Tastenkürzel" in page.locator("#help-modal").inner_text()
    shot(page, "18_kurzhilfe")
    page.keyboard.press("Escape")
    assert not page.locator("#help-modal").is_visible()
    # Kürzel: N öffnet das Modal, nicht in Eingabefeldern
    page.keyboard.press("n")
    assert page.locator("#modal").is_visible()
    page.fill("#nq", "nnn")
    assert page.locator("#nq").input_value() == "nnn"
    page.keyboard.press("Escape")
    # Titel und Suche per "/"
    open_inv(page, 28)
    assert page.title().startswith("Recherchekarte · ")
    page.locator("#center").click(position={"x": 5, "y": 5}) if False else page.evaluate("document.activeElement && document.activeElement.blur()")
    page.keyboard.press("/")
    assert page.evaluate("document.activeElement.id") == "search"
    page.keyboard.press("Escape")
    # Esc hebt Auswahl auf
    page.evaluate("window.__cy.edges()[0].emit('tap'), null")
    assert page.evaluate("window.__cy.elements(':selected').length") == 1
    page.keyboard.press("Escape")
    assert page.evaluate("window.__cy.elements(':selected').length") == 0


def test_15_kurzhilfe_erster_besuch(page):
    page.goto("about:blank")
    page.goto(BASE + "/")
    page.evaluate("localStorage.removeItem('rk_help_seen'); sessionStorage.setItem('e2e_keep_help', '1')")
    page.reload()
    page.wait_for_selector("#help-modal:not([hidden])")
    page.locator("#help-ok").click()
    assert not page.locator("#help-modal").is_visible()
    page.reload()
    page.wait_for_selector("#inv-list li")
    assert not page.locator("#help-modal").is_visible()
    page.evaluate("sessionStorage.removeItem('e2e_keep_help')")


def test_16_fenstergroesse(page):
    open_inv(page, 28)
    page.set_viewport_size({"width": 1100, "height": 700})
    page.wait_for_timeout(500)
    bb = page.evaluate("(() => { const b = window.__cy.elements().not('.fhide').renderedBoundingBox(); return [b.x1, b.x2, window.__cy.width()]; })()")
    assert bb[0] >= -5 and bb[1] <= bb[2] + 5, bb
    page.set_viewport_size({"width": 1500, "height": 900})


# ---- Runde 2: Kernnetz, Bündel, Legende, Panels, Antwortkarte ----
VISIBLE_NODES = "window.__cy.nodes('[type]').filter(n => n.style('display') !== 'none').length"


def _norm(t):
    return " ".join(t.split())


def test_17_kernnetz_inseln_legende(page):
    open_inv(page, 28)
    chip = page.locator("#core-row")
    assert chip.is_visible()
    txt = _norm(chip.inner_text())
    assert txt.startswith("Kernnetz") and "Firmen" in txt and "ausgeblendet" in txt, txt
    n_core = page.evaluate(VISIBLE_NODES)
    shot(page, "19_kernnetz")
    # Alle zeigen und zurück
    page.locator("#core-toggle").click()
    assert _norm(chip.inner_text()).startswith("Gesamtes Netz")
    n_all = page.evaluate(VISIBLE_NODES)
    assert n_all > n_core
    shot(page, "20_alle_zeigen")
    assert page.locator("#core-toggle").inner_text() == "Nur Kernnetz"
    page.locator("#core-toggle").click()
    assert page.evaluate(VISIBLE_NODES) == n_core
    # Filter-Popover hat dieselbe Option
    page.locator("#filter-btn").click()
    box = page.locator("#f-core")
    assert box.is_checked()
    box.uncheck()
    assert page.evaluate(VISIBLE_NODES) == n_all
    box.check()
    page.keyboard.press("Escape")
    assert page.evaluate(VISIBLE_NODES) == n_core
    # Inselliste im Reiter Beleg
    details = page.locator("#beleg #islands")
    assert details.is_visible()
    details.locator("summary").click()
    rows = details.locator(".island-row")
    assert rows.count() >= 2
    assert "Firmen" in rows.first.inner_text()
    shot(page, "21_inseln")
    rows.first.click()
    page.wait_for_function(f"{VISIBLE_NODES} > {n_core}")
    assert "ausgeblendet" in _norm(chip.inner_text())
    # Legende: sichtbar, einklappbar, Zustand bleibt
    leg = page.locator("#legend-box")
    assert leg.is_visible() and page.locator("#legend .lg-row").count() >= 2
    assert "belegt" in page.locator("#legend").inner_text() and "Unternehmen" in page.locator("#legend").inner_text()
    assert page.locator("#legend svg").count() >= 10
    page.locator("#legend-toggle").click()
    assert not page.locator("#legend").is_visible()
    assert page.evaluate("localStorage.getItem('rk_legend_open')") == "0"
    page.locator("#legend-toggle").click()
    assert page.locator("#legend").is_visible()
    assert page.evaluate("localStorage.getItem('rk_legend_open')") == "1"
    shot(page, "22_legende")


def test_18_buendel(page):
    open_inv(page, 8)
    names = page.evaluate("window.__cy.nodes('.bundle').map(n => n.data('name'))")
    assert names and all(n.startswith("+") for n in names), names
    # größtes Bündel nehmen (Reihenfolge hängt von den Daten ab)
    page.evaluate("window.__big = window.__cy.nodes('.bundle').sort((a, b) => parseInt(b.data('name').slice(1)) - parseInt(a.data('name').slice(1)))[0].id(), null")
    members = page.evaluate("""(() => { const b = window.__cy.getElementById(window.__big);
      const hub = b.neighborhood('node[type]')[0]; return {hub: hub.data('name'), n: parseInt(b.data('name').slice(1))}; })()""")
    assert members["n"] >= 6
    hidden = "window.__cy.nodes('[type]').filter(n => n.style('display') === 'none').length"
    before = page.evaluate(hidden)
    shot(page, "23_buendel_zu")
    page.evaluate("window.__cy.getElementById(window.__big).emit('tap'), null")
    page.wait_for_function(f"{hidden} <= {before} - {members['n']}")
    assert page.evaluate("window.__cy.nodes('.bundle.open').length") == 1
    page.wait_for_timeout(500)
    shot(page, "24_buendel_auf")
    page.evaluate("window.__cy.getElementById(window.__big).emit('tap'), null")
    page.wait_for_function(f"{hidden} === {before}")
    # Fokus klappt betroffene Bündel automatisch auf
    leaf_rel_id = page.evaluate("""(() => { const b = window.__cy.getElementById(window.__big);
      const hub = b.neighborhood('node[type]')[0];
      const leaf = window.__cy.nodes('[type]').filter(n => n.style('display') === 'none' && n.connectedEdges('[status]').length === 1
        && n.neighborhood('node[type]')[0].id() === hub.id())[0];
      return parseInt(leaf.connectedEdges('[status]')[0].id().slice(1)); })()""")
    leaf_rel = {"id": leaf_rel_id}
    mock = f"1. **Kurzantwort:** Test [K{leaf_rel['id']}].\n2. **Belege:**\n- Beleg [K{leaf_rel['id']}]."

    def handler(route):
        route.fulfill(status=200, content_type="application/json", body=json.dumps(
            {"answer": mock, "context_ids": [], "tokens_in": 1, "tokens_out": 1, "cost_usd": 0, "latency_s": 0.1, "paths": []}))
    page.route("**/api/investigations/*/ask", handler)
    try:
        page.locator(".tab[data-tab=fragen]").click()
        page.fill("#aq", "Test")
        page.locator("#ask-btn").click()
        page.wait_for_function("window.__cy.edges('.fo').length > 0")
        assert page.evaluate("window.__cy.nodes('.bundle.open').length") == 1
        assert page.evaluate("window.__cy.edges('.fo').filter(e => e.style('display') !== 'none').length") >= 1
    finally:
        page.unroute("**/api/investigations/*/ask", handler)
        page.locator("#focus-clear").click()


def test_19_belegpanel_satz_und_klartext(page):
    d = _inv28()
    rel = next(r for r in d["relations"] if r["predicate"] == "liefert_an" and r["status"] == "belegt" and len(r["evidences"]) > 1
               and any(r["subject_name"].lower() in e["quote"].lower() for e in r["evidences"]))
    open_inv(page, 28)
    page.evaluate(f"window.__cy.getElementById('k{rel['id']}').emit('tap'), null")
    page.wait_for_selector("#beleg .edge-panel")
    sent = _norm(page.locator("#beleg h2.sentence").inner_text())
    assert sent == f"{rel['subject_name']} liefert an {rel['object_name']}", sent
    badge = _norm(page.locator("#beleg .plaques .badge:not(.g2)").inner_text())
    assert badge.startswith("Wörtlich belegt in ") and "Quelle" in badge, badge
    assert _norm(page.locator("#beleg .plaques .chip.time").inner_text()) in ("aktuell", "früher", "Zeitpunkt offen")
    assert page.locator("#beleg .info-i").is_visible()
    page.locator("#beleg .info-i").hover()
    assert "Wort für Wort" in page.locator("#beleg .info-tip").inner_text()
    card = page.locator("#beleg .ev-card.best")
    assert card.locator("blockquote").is_visible() and card.locator("mark.nm-hl").count() >= 1
    assert card.locator(".src-card-dom").inner_text().strip() and card.locator(".src-ava").is_visible()
    assert card.locator("a[href^='http']").inner_text().startswith("Quelle öffnen")
    more = page.locator("#beleg details.more-ev")
    assert more.is_visible() and "weitere" in more.locator("summary").inner_text()
    assert not more.get_attribute("open")
    assert page.get_by_role("button", name="Bestätigen").is_visible()
    shot(page, "25_kante_satz")


def test_20_knotenpanel_zusammenfassung(page):
    open_inv(page, 28)
    bmw = next(e["id"] for e in _inv28()["entities"] if e["name"] == "BMW")
    page.evaluate(f"window.__cy.getElementById('e{bmw}').emit('tap'), null")
    page.wait_for_selector("#beleg .node-panel")
    panel = page.locator("#beleg .node-panel")
    assert panel.locator("h2.node-name").inner_text() == "BMW"
    assert "Verbindung" in panel.locator(".node-meta").inner_text() and panel.locator(".type-chip").is_visible()
    assert panel.locator(".sum-row").count() >= 1
    keys = panel.locator(".sum-k").all_inner_texts()
    assert any(k in ("Bezieht von", "Liefert an", "Beteiligt an", "Gehört zu", "Kooperiert mit", "Konkurrenten", "Nutzt", "Töchter", "Beteiligte") for k in keys), keys
    assert panel.locator(".sum-row .ent-chip").count() >= 1
    assert panel.get_by_role("button", name="Verbindung zu …").is_visible()
    shot(page, "26_knoten_neu")
    first = panel.locator(".sum-row .ent-chip").first
    nm = first.inner_text().strip()
    first.click()
    page.wait_for_function(f"document.querySelector('#beleg h2.node-name').textContent === {json.dumps(nm)}")


def test_21_antwortkarte_vorschlaege(page):
    mock = "\n".join([
        "1. **Kurzantwort:** CATL beliefert BMW und Tesla.",
        "2. **Belege:**",
        "- CATL liefert an BMW [K1].",
    ])
    sugg = {"suggestions": [{"text": "Wie hängen BMW und Tesla zusammen?", "kind": "pfad"}, {"text": "Wen beliefert CATL?", "kind": "lieferant"}]}
    asked = []

    def ask_handler(route):
        asked.append(json.loads(route.request.post_data)["question"])
        page.wait_for_timeout(700)
        route.fulfill(status=200, content_type="application/json", body=json.dumps(
            {"answer": mock, "context_ids": ["K1"], "tokens_in": 1, "tokens_out": 1, "cost_usd": 0, "latency_s": 0.1, "paths": []}))
    page.route("**/api/investigations/*/ask", ask_handler)
    page.route("**/api/investigations/*/suggestions", lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps(sugg)))
    try:
        open_inv(page, 28)
        page.locator(".tab[data-tab=fragen]").click()
        page.wait_for_selector("#followups .sugg-chip")
        assert "vorschläge zu dieser karte" in page.locator("#followups").inner_text().lower()
        assert page.locator("#followups .sugg-chip").count() == 2
        shot(page, "27_vorschlaege_leer")
        page.locator("#followups .sugg-chip").first.click()
        assert page.locator("#aq").input_value() == "Wie hängen BMW und Tesla zusammen?"
        page.wait_for_selector("#answers .skel")  # Ladezustand mit Schritten
        assert "Kontext sammeln" in page.locator("#answers .skel").inner_text()
        page.wait_for_selector("#answers .answer")
        assert asked == ["Wie hängen BMW und Tesla zusammen?"]
        size = page.evaluate("parseFloat(getComputedStyle(document.querySelector('#answers .asec.kurzantwort p')).fontSize)")
        assert size >= 17, size
        li = page.locator("#answers li.bel")
        assert li.count() == 1 and li.locator(".bel-refs button.ref").count() == 1
        assert "[K1]" not in li.inner_text()
        assert not page.locator("#answers details.meta-det").get_attribute("open")
        assert "Details" in page.locator("#answers .meta-det summary").inner_text()
        assert "weiterfragen" in page.locator("#followups").inner_text().lower()
        assert page.locator("#followups .sugg-chip").all_inner_texts() == ["Wen beliefert CATL?"]  # gestellte Frage nicht erneut vorschlagen
        shot(page, "28_antwortkarte")
    finally:
        page.unroute("**/api/investigations/*/ask", ask_handler)
        page.unroute("**/api/investigations/*/suggestions")
        page.locator("#focus-clear").click() if page.locator("#focus-clear").is_visible() else None


def test_22_keine_verbindung_zeigt_ganze_karte(page):
    d = _inv28()
    comps = _components(d)
    a, b = comps[0][0], [c for c in comps if c][-1][0]
    open_inv(page, 28)
    page.locator("#connect-btn").click()
    _pick(page, "c-from", next(e["name"] for e in d["entities"] if e["id"] == a))
    _pick(page, "c-to", next(e["name"] for e in d["entities"] if e["id"] == b))
    page.wait_for_selector("#beleg .path-nohit")
    page.wait_for_timeout(900)
    assert page.evaluate("window.__cy.nodes('.fn').length") == 2
    inside = page.evaluate("""(() => { const w = window.__cy.width(), h = window.__cy.height();
      return window.__cy.nodes('.fn').every(n => { const p = n.renderedPosition(); return p.x > 0 && p.x < w && p.y > 0 && p.y < h; }); })()""")
    assert inside
    assert page.evaluate("window.__cy.zoom()") < 1.0  # ganze Karte statt Zoom auf zwei Knoten
    page.locator("#focus-clear").click()
    page.locator("#connect-close").click()


# ---- Runde 3: Zeitfilter, Fortschritt, Fehlertexte, Layout ohne Kante, Verwerfen ----
def _status_json(step, status="laeuft", error=None):
    return json.dumps({"status": status, "step": step, "error": error, "last_extend_error": None})


def _visible_edge_ids(page):
    return page.evaluate("window.__cy.edges('[status]').filter(e => e.style('display') !== 'none').map(e => e.id())")


def _reliable(r):
    return r["user_decision"] == "bestaetigt" or not (r["status"] == "unbelegt" or r["verify_verdict"] == "traegt_nicht")


def test_23_zeitfilter(page):
    d = _inv28()
    rr = [r for r in d["relations"] if _reliable(r)]  # Standardansicht Verlässlich
    n_all = len(rr)
    hist = {"k%d" % r["id"] for r in rr if r["zeitbezug"] == "historisch"}
    n_akt = sum(1 for r in rr if r["zeitbezug"] == "aktuell")
    n_open = n_all - n_akt - len(hist)
    open_inv(page, 28)
    seg = page.locator("#time-seg")
    assert seg.is_visible()
    txt = _norm(seg.inner_text())
    assert txt == f"Alle {n_all} Aktuell {n_akt} Früher {len(hist)} Offen {n_open}", txt
    before = _visible_edge_ids(page)
    assert before
    page.locator("#time-seg [data-time=historisch]").click()
    after = _visible_edge_ids(page)
    assert after and set(after) <= hist and len(after) < len(before), (len(after), len(before))
    assert page.locator("#time-seg [data-time=historisch]").get_attribute("aria-pressed") == "true"
    # im Filter-Popover gespiegelt, Zähler am Filter-Knopf
    page.locator("#filter-btn").click()
    assert page.locator("input[name=ftime][value=historisch]").is_checked()
    assert page.locator("#filter-label .count").inner_text() == "1"
    # Knoten ohne sichtbare Kante sind weg (hideIso)
    iso_visible = page.evaluate("window.__cy.nodes('[type]').filter(n => n.style('display') !== 'none' && n.connectedEdges('[status]').filter(e => e.style('display') !== 'none').length === 0).length")
    assert iso_visible == 0
    # Umschalten im Popover wirkt auf die Kopfzeile
    page.locator("input[name=ftime][value=aktuell]").check()
    assert page.locator("#time-seg [data-time=aktuell]").get_attribute("aria-pressed") == "true"
    page.keyboard.press("Escape")
    page.locator("#time-seg [data-time=historisch]").click()
    page.wait_for_timeout(700)
    shot(page, "29_zeitfilter_frueher")
    # Tooltip einer früheren Kante nennt das Kennzeichen
    page.evaluate("(() => { const e = window.__cy.edges('[status]').filter(e => e.style('display') !== 'none')[0]; "
                  "e.emit({ type: 'mouseover', renderedPosition: e.renderedMidpoint() }); })(), null")
    page.wait_for_selector("#tip:not([hidden])")
    assert "früher" in page.locator("#tip").inner_text()
    page.evaluate("window.__cy.edges('[status]')[0].emit('mouseout'), null")
    page.locator("#legend-more").click()
    assert "früher = Beziehung beendet" in _norm(page.locator("#legend").inner_text())
    page.locator("#legend-more").click()
    page.locator("#time-seg [data-time=all]").click()
    assert len(_visible_edge_ids(page)) == len(before)


def test_24_fortschrittsbalken_gemockt(page):
    calls = {"n": 0, "done": False}
    steps = ["Suche über SearXNG (10 Treffer gesucht)", "10 URLs, lade Seiten", "6 von 10 Quellen geladen", "120 Chunks",
             "80 Chunks nach Vorfilter, starte Extraktion", "Extraktion 8/16", "Extraktion 12/16"]

    def post_handler(route):
        if route.request.method == "POST":
            route.fulfill(status=200, content_type="application/json", body='{"id": 9999}')
        else:
            route.fallback()

    def status_handler(route):
        if calls["done"]:
            route.fulfill(status=200, content_type="application/json", body=_status_json("Fertig", "fertig"))
            return
        i = min(calls["n"], len(steps) - 1)
        calls["n"] += 1
        route.fulfill(status=200, content_type="application/json", body=_status_json(steps[i]))
    page.route("**/api/investigations", post_handler)
    page.route("**/api/investigations/9999/status", status_handler)
    try:
        open_inv(page, 5)
        page.locator("#new-btn").click()
        page.fill("#nq", "Wer liefert an wen? (Test)")
        page.locator("#start-btn").click()
        page.wait_for_selector("#progress .pbar")
        bar = page.locator("#progress .pbar")
        assert bar.get_attribute("role") == "progressbar"
        page.wait_for_function("parseFloat(document.querySelector('#progress .pbar').getAttribute('aria-valuenow')) >= 60", timeout=25000)
        assert "%" in page.locator("#progress .ppct").inner_text()
        page.wait_for_function("document.querySelector('#progress .peta').textContent.startsWith('noch ca.')", timeout=25000)
        eta = page.locator("#progress .peta").inner_text()
        assert eta.startswith("noch ca. ") and (eta.endswith(" s") or eta.endswith(" min")), eta
        assert page.locator("#live").get_attribute("aria-live") == "polite"
        shot(page, "30_fortschritt")
        # Wechsel zu einer anderen Untersuchung: Fortschritt darf nicht über die Karte blenden
        page.evaluate("location.hash = '#8'")
        page.wait_for_function("document.querySelector('#head-q') && window.__cy && window.__cy.nodes().length > 100")
        assert not page.locator("#progress").is_visible()
        head_before = page.locator("#head-q").inner_text()
        page.wait_for_timeout(3500)
        assert not page.locator("#progress").is_visible()
        # Ende der Recherche: kein ungefragter Sprung, stattdessen Toast mit Knopf
        calls["done"] = True
        page.wait_for_selector("#toast:not([hidden])", timeout=10000)
        assert "Recherche fertig, öffnen?" in page.locator("#toast").inner_text()
        assert page.locator("#toast").get_by_role("button", name="Öffnen").is_visible()
        assert page.locator("#head-q").inner_text() == head_before
        assert not page.locator("#progress").is_visible()
        page.evaluate("document.getElementById('toast').hidden = true")
    finally:
        page.unroute("**/api/investigations", post_handler)
        page.unroute("**/api/investigations/9999/status", status_handler)


def test_25_fehlermeldung_gemockt(page):
    def post_handler(route):
        if route.request.method == "POST":
            route.fulfill(status=200, content_type="application/json", body='{"id": 9998}')
        else:
            route.fallback()
    page.route("**/api/investigations", post_handler)
    page.route("**/api/investigations/9998/status", lambda r: r.fulfill(status=200, content_type="application/json", body=_status_json(
        "Extraktion 3/16", "fehler", "Error code: 401 - {'error': {'message': 'Incorrect API key provided: sk-xxx'}}")))
    try:
        open_inv(page, 5)
        page.locator("#new-btn").click()
        page.fill("#nq", "Fehlertest")
        page.locator("#start-btn").click()
        page.wait_for_selector("#progress .progress-card.error")
        msg = page.locator("#progress .step-raw").inner_text()
        assert msg == "Der OpenAI-Schlüssel ist ungültig oder abgelaufen. Bitte in Coolify erneuern.", msg
        assert "sk-" not in page.locator("#progress").inner_text()
        assert page.locator("#progress").get_by_role("button", name="Erneut versuchen").is_visible()
        shot(page, "31_fehler")
        page.locator("#progress").get_by_role("button", name="Schließen").click()
        assert not page.locator("#progress").is_visible()
    finally:
        page.unroute("**/api/investigations", post_handler)
        page.unroute("**/api/investigations/9998/status")


def test_26_friendly_error_ask_und_texte(page):
    fe = "window.__friendlyError"
    assert page.evaluate(f"{fe}('Es läuft bereits eine Recherche')") == "Es läuft bereits eine Recherche. Bitte kurz warten."
    assert page.evaluate(f"{fe}('Gesamtbudget erreicht')") == "Das Kostenlimit ist erreicht."
    assert page.evaluate(f"{fe}('RuntimeError: Keine Quelle ladbar')").startswith("Keine der gefundenen Seiten ließ sich laden.")
    assert page.evaluate(f"{fe}('Server nicht erreichbar')") == "Keine Verbindung zum Server."
    assert page.evaluate(f"{fe}('TypeError: fetch failed')") == "Keine Verbindung zum Server."
    assert len(page.evaluate(f"{fe}('x'.repeat(500))")) <= 160
    page.route("**/api/investigations/*/ask", lambda r: r.fulfill(status=401, content_type="application/json", body='{"detail": "Incorrect API key provided: sk-xxx"}'))
    try:
        open_inv(page, 5)
        page.locator(".tab[data-tab=fragen]").click()
        page.fill("#aq", "Testfrage zum Fehler")
        page.locator("#ask-btn").click()
        page.wait_for_selector("#answers .answer.err")
        txt = page.locator("#answers .answer.err").inner_text()
        assert "Der OpenAI-Schlüssel ist ungültig oder abgelaufen. Bitte in Coolify erneuern." in txt and "sk-" not in txt, txt
        assert page.locator("#answers .answer.err").get_by_role("button", name="Erneut versuchen").is_visible()
        shot(page, "32_antwort_fehler")
    finally:
        page.unroute("**/api/investigations/*/ask")
        page.errors[:] = [e for e in page.errors if "/ask" not in e]  # erwarteter 401 aus dem Mock


def test_27_knoten_ohne_kante_haben_positionen(page):
    open_inv(page, 28)
    iso_js = "window.__cy.nodes('[type]').filter(n => n.connectedEdges('[status]').length === 0)"
    assert page.evaluate(f"{iso_js}.length") >= 10
    assert page.evaluate(f"{iso_js}.filter(n => n.style('display') !== 'none').length") == 0  # standardmäßig ausgeblendet
    page.locator("#filter-btn").click()
    page.get_by_label("Knoten ohne Kante ausblenden").uncheck()
    page.keyboard.press("Escape")
    n_vis = page.evaluate(f"{iso_js}.filter(n => n.style('display') !== 'none').length")
    assert n_vis >= 10
    pos = page.evaluate(f"{iso_js}.map(n => [Math.round(n.position().x), Math.round(n.position().y)])")
    assert len({tuple(p) for p in pos}) > len(pos) * 0.9, "Einzelknoten stapeln sich"
    assert sum(1 for p in pos if p == [0, 0]) <= 1
    shot(page, "33_einzelknoten")
    page.locator("#filter-btn").click()
    page.get_by_label("Knoten ohne Kante ausblenden").check()
    page.keyboard.press("Escape")


def test_28_verwerfen_entfernt_nachbarn_im_knotenpanel(page):
    d = httpx.get(f"{BASE}/api/investigations/5").json()
    deg, nb = {}, {}
    for r in d["relations"]:
        for a, b in ((r["subject_id"], r["object_id"]), (r["object_id"], r["subject_id"])):
            deg[a] = deg.get(a, 0) + 1
            nb.setdefault(a, set()).add(b)
    rel = next(r for r in d["relations"] if r["subject_id"] != r["object_id"] and deg[r["object_id"]] == 1 and len(nb[r["subject_id"]]) <= 6)
    hub, leaf, rid = rel["subject_id"], rel["object_name"], rel["id"]
    assert rel_decision(5, rid) is None
    try:
        open_inv(page, 5)
        page.evaluate(f"window.__cy.getElementById('e{hub}').emit('tap'), null")
        page.wait_for_selector("#beleg .node-panel")
        assert leaf in page.locator("#beleg .node-panel .sum .ent-chip").all_inner_texts()
        page.evaluate(f"window.__cy.getElementById('k{rid}').emit('tap'), null")
        page.wait_for_selector("#beleg .edge-panel")
        page.get_by_role("button", name="Verwerfen").click()
        page.wait_for_function("document.querySelector('#beleg .dec-on')")
        assert rel_decision(5, rid) == "verworfen"
        page.evaluate(f"window.__cy.getElementById('e{hub}').emit('tap'), null")
        page.wait_for_selector("#beleg .node-panel")
        assert leaf not in page.locator("#beleg .node-panel .sum .ent-chip").all_inner_texts()
    finally:
        httpx.post(f"{BASE}/api/relations/{rid}/decision", json={"decision": None})
    assert rel_decision(5, rid) is None


def test_29_bedienbarkeit(page):
    open_inv(page, 28)
    # Icon-Knöpfe mit aria-label und title
    bad = page.evaluate("""[...document.querySelectorAll('button.icon, #zoom-in, #zoom-out, #zoom-fit, .btn.icon')]
      .filter(b => !(b.getAttribute('aria-label') && b.getAttribute('title'))).map(b => b.id || b.textContent)""")
    assert bad == [], bad
    # Reiter: tablist/tab, Pfeiltasten wechseln
    assert page.locator("#right [role=tablist] [role=tab]").count() == 3
    page.locator("#tabbtn-beleg").focus()
    page.keyboard.press("ArrowRight")
    assert page.locator("#tab-fragen").is_visible() and page.locator("#tabbtn-fragen").get_attribute("aria-selected") == "true"
    assert page.evaluate("document.activeElement.id") == "tabbtn-fragen"
    page.keyboard.press("End")
    assert page.locator("#tab-quellen").is_visible()
    page.keyboard.press("Home")
    assert page.locator("#tab-beleg").is_visible()
    # Modal: Fokus hinein, Falle, zurück zum Auslöser
    page.locator("#new-btn").focus()
    page.keyboard.press("Enter")
    assert page.locator("#modal").is_visible()
    assert page.evaluate("document.activeElement.id") == "nq"
    for _ in range(14):
        page.keyboard.press("Tab")
        assert page.evaluate("!!document.activeElement.closest('#modal')")
    page.keyboard.press("Escape")
    assert page.evaluate("document.activeElement.id") == "new-btn"
    # Live-Region vorhanden
    assert page.locator("#live[aria-live=polite]").count() == 1


# ---- Wow-Runde: Gate 2, Abspielen, Überraschendes, Belegstärke, Startseite, Legende ----
def _domains(r):
    from urllib.parse import urlparse
    return {(urlparse(e["source_url"]).hostname or "").removeprefix("www.") for e in r["evidences"]}


def _edge_shown(page, rid):
    return page.evaluate(f"window.__cy.getElementById('k{rid}').style('display') !== 'none'")


def test_30_gate2_plakette_und_ansicht(page):
    d = _inv28()
    rels = d["relations"]
    teil = next((r for r in rels if r["id"] == 722 and r["verify_verdict"] == "teilweise"), None) \
        or next(r for r in rels if r["verify_verdict"] == "teilweise" and r["verify_note"])
    open_inv(page, 28)
    page.evaluate(f"window.__cy.getElementById('k{teil['id']}').emit('tap'), null")
    page.wait_for_selector("#beleg .g2-block")
    blk = _norm(page.locator("#beleg .g2-block").inner_text())
    assert "Inhalt trägt teilweise" in blk and "Grund:" in blk and "KI-Prüfung (nano), bitte selbst kontrollieren" in blk, blk
    assert _norm(teil["verify_note"])[:40] in blk
    assert page.locator("#beleg .plaques .badge.g2").is_visible() and page.locator("#beleg .plaques .badge:not(.g2)").is_visible()
    page.locator("#beleg .g2-i").hover()
    assert "Bitte selbst kontrollieren" in page.locator("#beleg .g2-tip").inner_text()
    shot(page, "34_gate2")
    # Standard: Verlässlich. Fragliche Kanten (unbelegt oder "trägt nicht") sind weg, Zähler nennt sie.
    page.locator("#focus-clear").click() if page.locator("#focus-clear").is_visible() else None
    page.evaluate("window.__cy.elements().unselect(), null")
    fragl = [r["id"] for r in rels if not _reliable(r)]
    bad = [r["id"] for r in rels if r["verify_verdict"] == "traegt_nicht"]
    assert fragl and bad
    seg = page.locator("#view-seg")
    assert seg.locator("[data-view=reliable]").get_attribute("aria-pressed") == "true"
    assert _norm(seg.inner_text()) == "Verlässlich Alle Kanten"
    assert _norm(page.locator("#view-note").inner_text()) == f"{len(fragl)} fragliche Kanten ausgeblendet", page.locator("#view-note").inner_text()
    assert not any(_edge_shown(page, rid) for rid in fragl)
    assert sum(1 for r in rels if _reliable(r) and _edge_shown(page, r["id"])) > 20
    # Knoten ohne sichtbare Kante sind mit weg
    assert page.evaluate("window.__cy.nodes('[type]').filter(n => n.style('display') !== 'none' && n.connectedEdges('[status]').filter(e => e.style('display') !== 'none').length === 0).length") == 0
    assert all(page.evaluate(f"window.__cy.getElementById('k{rid}').hasClass('g2bad')") for rid in bad)
    shot(page, "34b_verlaesslich")
    # Klick auf eine fragliche Kante zeigt sie trotzdem, mit Hinweis
    rid = bad[0]
    page.evaluate(f"window.__cy.getElementById('k{rid}').emit('tap'), null")
    page.wait_for_selector("#beleg .warn-box.weak")
    assert "Fraglich" in page.locator("#beleg .warn-box.weak").inner_text()
    assert _edge_shown(page, rid)
    page.locator("#beleg .back-link").click()
    assert not _edge_shown(page, rid)
    # Alle Kanten: fragliche Kanten sind wieder da, Zähler zeigt "eingeblendet"
    page.locator("#view-seg [data-view=all]").click()
    page.wait_for_function("window.__cy && !window.__cy.destroyed() && window.__cy.edges('[status]').length > 0")
    page.wait_for_function("window.__cy.nodes('[type]').filter(n => n.style('display') !== 'none').length > 5")
    assert seg.locator("[data-view=all]").get_attribute("aria-pressed") == "true"
    assert _norm(page.locator("#view-note").inner_text()) == f"{len(fragl)} fragliche Kanten eingeblendet"
    assert any(_edge_shown(page, rid) for rid in bad)
    assert len(_visible_edge_ids(page)) > sum(1 for r in rels if _reliable(r) and _edge_shown(page, r["id"]))
    shot(page, "34c_alle_kanten")
    # Kachel mit Prüfquote, Legende nennt die Markierung (unter "Mehr")
    assert "Inhalt trägt" in page.locator("#metrics").inner_text()
    page.locator("#legend-more").click()
    assert "trägt nicht" in page.locator("#legend").inner_text()
    page.locator("#legend-more").click()
    page.locator("#view-seg [data-view=reliable]").click()
    page.wait_for_function("window.__cy && !window.__cy.destroyed() && window.__cy.edges('[status]').length > 0")


def _mock_paths_answer(page, d):
    bmw, vw = _ent(d, "BMW")["id"], _ent(d, "Volkswagen")["id"]
    paths = [[st["relation_id"] for st in p] for p in _paths(bmw, vw)]
    p1, p2 = paths[0], paths[1]
    mock = f"1. **Kurzantwort:** BMW und Volkswagen hängen zusammen [K{p1[0]}, K{p1[1]}].\n2. **Belege:**\n- Weg [K{p1[0]}] und [K{p1[1]}]."

    def handler(route):
        route.fulfill(status=200, content_type="application/json", body=json.dumps(
            {"answer": mock, "context_ids": [], "tokens_in": 1, "tokens_out": 1, "cost_usd": 0, "latency_s": 0.1, "paths": [p1, p2]}))
    return handler, p1, p2


def test_31_antwort_abspielen(page):
    d = _inv28()
    handler, p1, p2 = _mock_paths_answer(page, d)
    open_inv(page, 28)
    page.route("**/api/investigations/*/ask", handler)
    try:
        page.locator(".tab[data-tab=fragen]").click()
        page.fill("#aq", "Wie hängen BMW und Volkswagen zusammen?")
        page.locator("#ask-btn").click()
        page.wait_for_selector("#answers .play-btn")
        shot(page, "35_antwort_mit_abspielen")
        page.locator("#answers .play-btn").first.click()
        page.wait_for_selector("#story:not([hidden])")
        page.keyboard.press(" ")  # sofort anhalten, damit der Test nicht vom Takt abhängt
        assert page.locator("#story-pause-txt").inner_text() == "Weiter"
        n = len(p1) + len(p2)
        assert f"Station 1 von {n}" in page.locator("#story-pos").text_content()
        assert "Pfad 1 von 2" in page.locator("#story-ttl").inner_text()
        sent = _norm(page.locator("#story .story-sent").inner_text())
        r0 = next(r for r in d["relations"] if r["id"] == p1[0])
        assert r0["subject_name"] in sent and r0["object_name"] in sent, sent
        assert page.locator("#story .story-quote").is_visible() and page.locator("#story .story-plq .badge").count() >= 1
        assert page.locator("#story .story-dom-n").inner_text().strip()
        page.wait_for_function("window.__cy.edges('.sv').length >= 1", timeout=5000)
        assert page.evaluate("window.__cy.elements('.sdim').length") > 50  # Karte ist gedimmt
        shot(page, "36_abspielen_station1")
        page.keyboard.press("ArrowRight")
        assert f"Station 2 von {n}" in page.locator("#story-pos").text_content()
        page.wait_for_timeout(1700)
        shot(page, "37_abspielen_station2")
        page.keyboard.press("ArrowLeft")
        assert f"Station 1 von {n}" in page.locator("#story-pos").text_content()
        page.locator("#story-pause").click()  # Weiter
        assert page.locator("#story-pause-txt").inner_text() == "Pause"
        page.keyboard.press(" ")
        assert page.locator("#story-pause-txt").inner_text() == "Weiter"
        # Esc schließt und räumt auf
        page.keyboard.press("Escape")
        assert not page.locator("#story").is_visible()
        page.wait_for_function("window.__cy.elements('.sdim, .sv, .sc').length === 0")
        # Nochmal abspielen und bis zum Ende vorspringen: am Ende steht der Fokus-Modus mit allen Kanten
        page.locator("#answers .play-btn").first.click()
        page.keyboard.press(" ")
        for _ in range(n - 1):
            page.keyboard.press("ArrowRight")
        assert f"Station {n} von {n}" in page.locator("#story-pos").text_content()
        page.locator("#story-next").click()
        assert not page.locator("#story").is_visible()
        page.wait_for_function("window.__cy.edges('.fo').length > 0")
        txt = page.locator("#focus-chip").inner_text()
        assert "Abgespielt" in txt and f"{len(set(p1) | set(p2))} Kanten" in txt, txt
        page.locator("#focus-clear").click()
    finally:
        page.unroute("**/api/investigations/*/ask", handler)


def test_32_ueberraschende_verbindungen(page):
    open_inv(page, 28)
    page.locator("#tabbtn-beleg").click() if not page.locator("#tab-beleg").is_visible() else None
    page.wait_for_selector("#beleg .surp-card", timeout=90000)
    cards = page.locator("#beleg .surp-card")
    assert 1 <= cards.count() <= 3
    first = _norm(cards.first.inner_text())
    assert "↔" in first and "kein direkter Beleg, aber verbunden über" in first, first
    assert "überraschende verbindungen" in page.locator("#beleg").inner_text().lower()
    shot(page, "38_ueberraschend")
    cards.first.locator(".play-btn").click()
    page.wait_for_selector("#story:not([hidden])")
    page.keyboard.press(" ")
    assert "Station 1 von" in page.locator("#story-pos").text_content()
    assert page.locator("#story .story-sent").inner_text().strip()
    page.keyboard.press("Escape")
    assert not page.locator("#story").is_visible()
    cards.first.get_by_role("button", name="Auf Karte zeigen").click()
    page.wait_for_function("window.__cy.edges('.fo').length > 0")
    assert "Verbindung" in page.locator("#focus-chip").inner_text()
    page.locator("#focus-clear").click()


def test_33_belegstaerke_kantendicke(page):
    d = _inv28()
    rels = [r for r in d["relations"] if r["status"] == "belegt" and not r["user_decision"]]
    thick = next(r for r in rels if len(_domains(r)) >= 3)
    thin = next(r for r in rels if len(_domains(r)) == 1 and len({e["source_url"] for e in r["evidences"]}) == 1)
    open_inv(page, 28)
    w_thick = page.evaluate(f"window.__cy.getElementById('k{thick['id']}').numericStyle('width')")
    w_thin = page.evaluate(f"window.__cy.getElementById('k{thin['id']}').numericStyle('width')")
    assert w_thick > w_thin * 1.5 and w_thick <= w_thin * 2.2, (w_thick, w_thin)
    page.evaluate(f"window.__cy.getElementById('k{thick['id']}').emit('tap'), null")
    page.wait_for_selector("#beleg .chip.strength")
    assert _norm(page.locator("#beleg .chip.strength").inner_text()) == f"unabhängig bestätigt · {len(_domains(thick))} Domains"
    shot(page, "39_belegstaerke")
    page.evaluate(f"window.__cy.getElementById('k{thin['id']}').emit('tap'), null")
    page.wait_for_function("document.querySelector('#beleg .chip.strength') && document.querySelector('#beleg .chip.strength').textContent === '1 Quelle'")
    page.locator("#legend-more").click()
    assert "Dicke = Quellen" in page.locator("#legend").inner_text()
    page.locator("#legend-more").click()


def test_34_startseite_beispielnetz(page):
    page.set_viewport_size({"width": 1366, "height": 768})
    page.goto("about:blank")
    page.goto(BASE + "/")
    page.wait_for_selector("#inv-list li")
    hero = page.locator("#empty.hero")
    assert hero.is_visible()
    assert page.locator("#empty .hn-node").count() == 8 and page.locator("#empty .hn-edge").count() == 9
    assert page.locator("#empty .hero-title").inner_text() == "Belegte Zusammenhänge statt Behauptungen"
    steps = _norm(page.locator("#empty .hero-steps").inner_text())
    assert "Fragen" in steps and "Belegen" in steps and "Verbinden" in steps, steps
    assert page.locator("#empty-new").is_visible() and page.locator("#empty-examples .chip").count() == 3
    # passt ohne Scrollen in 1366x768
    fits = page.evaluate("""(() => { const e = document.querySelector('#empty'); const c = document.querySelector('#empty-examples').getBoundingClientRect();
      const t = document.querySelector('#empty .hero-net').getBoundingClientRect();
      return [e.scrollHeight <= e.clientHeight + 1, c.bottom <= window.innerHeight, t.top >= 0, document.documentElement.scrollHeight <= window.innerHeight + 1]; })()""")
    assert all(fits), fits
    page.wait_for_timeout(3000)  # Aufbau abwarten, dann steht das Netz ruhig
    shot(page, "40_startseite")
    page.set_viewport_size({"width": 1500, "height": 900})


def test_35_legende_gross(page):
    try:
        for w, h in ((1920, 1080), (1366, 768)):
            page.set_viewport_size({"width": w, "height": h})
            open_inv(page, 28)
            page.evaluate("localStorage.setItem('rk_legend_open', '1')")
            page.reload()
            page.wait_for_function("window.__cy && window.__cy.nodes().length > 0")
            assert page.locator("#legend").is_visible()
            fs = page.evaluate("parseFloat(getComputedStyle(document.querySelector('#legend .lg-item')).fontSize)")
            assert fs >= 15, fs  # vorher 11,5 px, mindestens 15 px
            ico = page.evaluate("document.querySelector('#legend .lg-ico').getBoundingClientRect().height")
            assert ico >= 14 * 1.4, ico
            if w == 1920:
                rows = page.evaluate("[...document.querySelectorAll('#legend > .lg-row')].map(r => Math.round(r.getBoundingClientRect().height))")
                assert len(rows) == 2 and all(x <= 36 for x in rows), rows  # bei 1920 px je Zeile eine Zeile
            hbox = page.evaluate("document.getElementById('legend-box').getBoundingClientRect().height")
            assert hbox <= (84 if w == 1920 else 118), hbox  # bei 1366 px höchstens drei Zeilen
            page.locator("#legend-more").click()
            assert page.locator("#legend-extra").is_visible() and "Größe = Verbindungen" in page.locator("#legend-extra").inner_text()
            shot(page, f"41_legende_mehr_{w}")
            page.locator("#legend-more").click()
            assert not page.locator("#legend-extra").is_visible()
            shot(page, f"41_legende_{w}")
    finally:
        page.set_viewport_size({"width": 1500, "height": 900})


def _ask_mock(page, answer, paths=None, record=None):
    def handler(route):
        body = json.loads(route.request.post_data)
        if record is not None:
            record.append(body["mode"])
        route.fulfill(status=200, content_type="application/json", body=json.dumps(
            {"answer": answer, "context_ids": [], "tokens_in": 1, "tokens_out": 1, "cost_usd": 0, "latency_s": 0.1, "paths": paths or []}))
    page.route("**/api/investigations/*/ask", handler)
    return handler


def test_36_antwortmodus_karten(page):
    asked = []
    handler = _ask_mock(page, "1. **Kurzantwort:** Test.\n2. **Belege:**\n- Beleg.", record=asked)
    try:
        open_inv(page, 28)
        page.locator(".tab[data-tab=fragen]").click()
        cards = page.locator("#mode-cards .mode-card")
        assert cards.count() == 3
        txt = [_norm(t) for t in cards.all_inner_texts()]
        assert txt[0].startswith("Dem Netz folgen Graph") and "nutzt Verbindungen und Umwege, findet indirekte Zusammenhänge" in txt[0], txt
        assert txt[1].startswith("Textstellen suchen RAG") and "durchsucht passende Absätze der Quellen, gut für Einzelfakten" in txt[1], txt
        assert txt[2].startswith("Beides vergleichen") and "zeigt beide Antworten nebeneinander, kostet doppelt" in txt[2], txt
        assert cards.locator("svg.mode-art").count() == 3
        assert page.locator("input[name=amode]:checked").get_attribute("value") == "graph"
        shot(page, "42_modus_karten")
        # Standard "Dem Netz folgen" sendet graph
        page.fill("#aq", "Testfrage zum Modus")
        page.locator("#ask-btn").click()
        page.wait_for_selector("#answers .answer")
        assert asked == ["graph"], asked
        # Tastatur: Pfeil nach unten wählt die nächste Karte
        page.locator("input[name=amode]:checked").focus()
        page.keyboard.press("ArrowDown")
        assert page.locator("input[name=amode]:checked").get_attribute("value") == "rag"
        assert cards.nth(1).evaluate("e => getComputedStyle(e).borderTopColor") != cards.nth(0).evaluate("e => getComputedStyle(e).borderTopColor")
        page.locator("#ask-btn").click()
        page.wait_for_function("document.querySelectorAll('#answers .answer').length === 1")
        assert asked[-1] == "rag", asked
        cards.nth(2).click()
        assert page.locator("input[name=amode]:checked").get_attribute("value") == "both"
        n_before = len(asked)
        page.locator("#ask-btn").click()
        page.wait_for_function("document.querySelectorAll('#answers .answer').length === 2")
        assert asked[n_before:] == ["graph", "rag"], asked
    finally:
        page.unroute("**/api/investigations/*/ask", handler)
        page.locator(".mode-card[data-mode=graph]").click()


def test_37_antwort_schliessen(page):
    d = _inv28()
    h, p1, p2 = _mock_paths_answer(page, d)
    open_inv(page, 28)
    page.route("**/api/investigations/*/ask", h)
    try:
        page.locator(".tab[data-tab=fragen]").click()
        page.fill("#aq", "Wie hängen BMW und Volkswagen zusammen?")
        for how in ("knopf", "esc"):
            page.locator("#ask-btn").click()
            page.wait_for_selector("#answers .answer")
            page.wait_for_function("window.__cy.elements('.dim').length > 50")
            chip = page.locator("#focus-chip")
            assert chip.is_visible() and chip.get_by_role("button", name="Zur ganzen Karte").is_visible()
            close = page.locator("#answers").get_by_role("button", name="Antwort schließen")
            assert close.is_visible()
            if how == "knopf":
                shot(page, "43_antwort_schliessen")
                close.click()
            else:
                page.keyboard.press("Escape")
            assert page.locator("#answers .answer").count() == 0
            assert not chip.is_visible()
            page.wait_for_function("window.__cy.elements('.dim, .fo, .fn').length === 0")
            assert page.locator("#aq").input_value() == "Wie hängen BMW und Volkswagen zusammen?"  # Fragefeld bleibt
            assert page.locator("#history .hist-item").count() >= 1  # geschlossene Antwort steht unter "Frühere Fragen"
        # "Zur ganzen Karte" im Hinweis-Chip
        page.locator("#ask-btn").click()
        page.wait_for_function("window.__cy.edges('.fo').length > 0")
        page.locator("#focus-clear").click()
        page.wait_for_function("window.__cy.elements('.dim').length === 0")
        assert page.locator("#answers .answer").count() == 1  # Antwort bleibt lesbar
        page.locator("#answers").get_by_role("button", name="Antwort schließen").click()
    finally:
        page.unroute("**/api/investigations/*/ask", h)


def test_38_rohbegriffe_werden_ersetzt(page):
    mock = "\n".join([
        "1. **Kurzantwort:** Alno —besitzt_beteiligung→ AFP und Alno -liefert_an-> Bosch.",
        "2. **Belege:**",
        "- Bosch gehoert_zu BSH, kooperiert_mit Siemens, nutzt_technologie Lasertechnik, konkurriert_mit Miele [K1].",
    ])
    h = _ask_mock(page, mock)
    try:
        open_inv(page, 28)
        page.locator(".tab[data-tab=fragen]").click()
        page.fill("#aq", "Rohbegriff-Test")
        page.locator("#ask-btn").click()
        page.wait_for_selector("#answers .answer")
        txt = _norm(page.locator("#answers .answer").inner_text())
        assert "Alno ist beteiligt an AFP und Alno liefert an Bosch." in txt, txt
        assert "Bosch gehört zu BSH, kooperiert mit Siemens, nutzt Lasertechnik, konkurriert mit Miele" in txt, txt
        for raw in ("besitzt_beteiligung", "liefert_an", "gehoert_zu", "kooperiert_mit", "nutzt_technologie", "konkurriert_mit", "→", "->"):
            assert raw not in txt, (raw, txt)
        page.locator("#answers").get_by_role("button", name="Antwort schließen").click()
    finally:
        page.unroute("**/api/investigations/*/ask", h)


def _contrast(page, sel_fg, sel_bg=None):
    return page.evaluate(r"""([fg, bg]) => {
      const parse = (c) => c.match(/[\d.]+/g).map(Number);
      const lum = ([r, g, b]) => { const f = (v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); }; return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b); };
      const el = document.querySelector(fg);
      let b = el, back = [255, 255, 255];
      for (; b; b = b.parentElement) { const c = parse(getComputedStyle(b).backgroundColor); if (c.length < 4 || c[3] > 0.5) { back = c.slice(0, 3); break; } }
      const f = parse(getComputedStyle(el).color).slice(0, 3);
      const [l1, l2] = [lum(f), lum(back)].sort((x, y) => y - x);
      return (l1 + 0.05) / (l2 + 0.05);
    }""", [sel_fg, sel_bg])


def test_39_dunkelmodus(page):
    try:
        open_inv(page, 28)
        assert page.evaluate("document.documentElement.getAttribute('data-theme')") == "light"
        light_bg = page.evaluate("getComputedStyle(document.body).backgroundColor")
        light_label = page.evaluate("window.__cy.nodes('[type]')[0].style('color')")
        for sel in ("#head-q", "#left .brand-name", "#total-cost", "#tabbtn-beleg", "#view-note", "#legend .lg-item"):
            assert _contrast(page, sel) >= 4.5, ("hell", sel, _contrast(page, sel))
        shot(page, "44_hell")
        page.locator("#theme-btn").click()
        assert page.evaluate("document.documentElement.getAttribute('data-theme')") == "dark"
        assert page.evaluate("localStorage.getItem('rk_theme')") == "dark"
        assert page.evaluate("getComputedStyle(document.body).backgroundColor") != light_bg
        assert page.locator("#theme-btn").get_attribute("aria-label") == "Hellmodus einschalten"
        assert page.evaluate("window.__cy.nodes('[type]')[0].style('color')") != light_label  # Kartenbeschriftung wechselt mit
        page.wait_for_timeout(500)  # CSS-Übergänge abwarten
        for sel in ("#head-q", "#left .brand-name", "#total-cost", "#tabbtn-beleg", "#view-note", "#legend .lg-item", ".btn.primary"):
            assert _contrast(page, sel) >= 4.5, ("dunkel", sel, _contrast(page, sel))
        page.wait_for_timeout(300)
        shot(page, "45_dunkel")
        # bleibt nach dem Neuladen
        page.reload()
        page.wait_for_function("window.__cy && window.__cy.nodes().length > 0")
        assert page.evaluate("document.documentElement.getAttribute('data-theme')") == "dark"
        page.locator("#theme-btn").click()
        assert page.evaluate("document.documentElement.getAttribute('data-theme')") == "light"
    finally:
        page.evaluate("localStorage.removeItem('rk_theme')")
        page.evaluate("document.documentElement.setAttribute('data-theme', 'light')")


def test_40_untersuchung_loeschen(page):
    calls = []
    mode = {"status": 204}

    def handler(route):
        if route.request.method == "DELETE":
            calls.append(route.request.url)
            if mode["status"] == 204:
                route.fulfill(status=204, body="")
            else:
                route.fulfill(status=409, content_type="application/json", body='{"detail": "Untersuchung läuft noch"}')
        else:
            route.fallback()
    page.route("**/api/investigations/5", handler)
    try:
        open_inv(page, 5)
        q5 = httpx.get(f"{BASE}/api/investigations/5").json()["investigation"]["question"]
        li = page.locator("#inv-list li.active")
        assert li.count() == 1
        li.hover()
        btn = li.locator(".inv-del")
        assert btn.is_visible() and btn.get_attribute("aria-label").endswith("löschen")
        btn.click()
        dlg = page.locator("#del-modal")
        assert dlg.is_visible()
        t = _norm(dlg.inner_text())
        assert "löschen? Das lässt sich nicht rückgängig machen." in t and "„" in t, t
        assert dlg.get_by_role("button", name="Abbrechen").is_visible() and dlg.get_by_role("button", name="Löschen").is_visible()
        shot(page, "46_loesch_dialog")
        # Abbrechen löscht nichts
        dlg.get_by_role("button", name="Abbrechen").click()
        assert not dlg.is_visible() and calls == []
        # Esc schließt ebenfalls
        li.hover(); btn.click(); page.keyboard.press("Escape")
        assert not dlg.is_visible() and calls == []
        # Fehler 409 freundlich, Dialog bleibt
        mode["status"] = 409
        li.hover(); btn.click()
        dlg.get_by_role("button", name="Löschen").click()
        page.wait_for_selector("#del-error:not([hidden])")
        assert "läuft noch" in page.locator("#del-error").inner_text() and dlg.is_visible()
        page.errors[:] = [e for e in page.errors if "409" not in e]  # erwarteter 409 aus dem Mock
        dlg.get_by_role("button", name="Abbrechen").click()
        # Löschen: DELETE gesendet, Startseite
        mode["status"] = 204
        li.hover(); btn.click()
        dlg.get_by_role("button", name="Löschen").click()
        page.wait_for_function("document.querySelector('#head-q').textContent === 'Keine Untersuchung geöffnet'")
        assert len(calls) == 2 and calls[-1].endswith("/api/investigations/5")
        assert not dlg.is_visible() and page.locator("#empty.hero").is_visible()
        assert not page.locator("#legend-box").is_visible()
        shot(page, "47_nach_loeschen")
    finally:
        page.unroute("**/api/investigations/5", handler)
        assert httpx.get(f"{BASE}/api/investigations/5").status_code == 200  # nichts echt gelöscht


def test_41_tiefe_im_modal(page):
    sent = []

    def post_handler(route):
        if route.request.method == "POST":
            sent.append(json.loads(route.request.post_data))
            route.fulfill(status=200, content_type="application/json", body='{"id": 9997}')
        else:
            route.fallback()
    step = "Runde 2 von 3: Lieferanten, Kunden und Beteiligungen von CATL"
    page.route("**/api/investigations", post_handler)
    page.route("**/api/investigations/9997/status", lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps(
        {"status": "laeuft", "step": step, "error": None, "last_extend_error": None, "depth": 3, "round": 2})))
    try:
        open_inv(page, 5)
        page.locator("#new-btn").click()
        cards = page.locator("#depth-cards .mode-card")
        assert cards.count() == 2
        t = [_norm(x) for x in cards.all_inner_texts()]
        assert t[0] == "Schnell 1 Runde ca. 5 Cent · ca. 1 Minute", t
        assert t[1] == "Gründlich 3 Runden, baut ein großes Netz ca. 20 Cent · ca. 3 bis 4 Minuten", t
        assert page.locator("input[name=depth]:checked").get_attribute("value") == "1"
        shot(page, "48_modal_tiefe")
        cards.nth(1).click()
        assert page.locator("input[name=depth]:checked").get_attribute("value") == "3"
        shot(page, "48b_modal_tiefe_gruendlich")
        page.fill("#nq", "Wer liefert an wen? (Tiefentest)")
        page.locator("#start-btn").click()
        page.wait_for_selector("#progress .pbar")
        assert sent and sent[0]["depth"] == 3, sent
        page.wait_for_function("document.querySelector('#progress').innerText.includes('Runde 2 von 3')", timeout=15000)
        txt = _norm(page.locator("#progress").inner_text())
        assert "Lieferanten, Kunden und Beteiligungen von CATL" in txt and "Gründliche Recherche" in txt, txt
        assert int(page.locator("#progress .pbar").get_attribute("aria-valuenow")) == 33  # Runde 2 von 3 = ein Drittel fertig
        shot(page, "49_fortschritt_runde")
        # Schnell sendet depth 1
        page.locator("#progress").get_by_role("button", name="Schließen").click() if page.locator("#progress").get_by_role("button", name="Schließen").count() else None
        page.evaluate("document.getElementById('progress').hidden = true")
        open_inv(page, 5)
        page.locator("#new-btn").click()
        page.fill("#nq", "Schnelltest")
        page.locator("#start-btn").click()
        page.wait_for_timeout(300)
        assert sent[-1]["depth"] == 1, sent
    finally:
        page.unroute("**/api/investigations", post_handler)
        page.unroute("**/api/investigations/9997/status")


def test_42_pruefhinweis_ungeprueft(page):
    """Untersuchung 5 hat keine KI-Prüfung: Hinweis mit Kostenschätzung, Klick ruft POST /verify (gefaked) und lädt neu."""
    state = {"posted": 0, "done": False}

    def verify_handler(route):
        state["posted"] += 1
        state["done"] = True
        time.sleep(0.4)
        route.fulfill(status=200, content_type="application/json", body=json.dumps(
            {"checked": 45, "pending": 45, "failed": 0, "distribution": {"traegt": 30, "teilweise": 10, "traegt_nicht": 5}, "cost_usd": 0.01}))

    def inv_handler(route):
        resp = route.fetch()
        data = resp.json()
        if state["done"]:
            for i, r in enumerate(data["relations"]):
                if r["status"] != "unbelegt":
                    r["verify_verdict"] = "traegt_nicht" if i % 9 == 0 else "traegt"
        route.fulfill(response=resp, body=json.dumps(data))

    page.route("**/api/investigations/5/verify", verify_handler)
    page.route(re.compile(r".*/api/investigations/5$"), inv_handler)
    try:
        open_inv(page, 5)
        hint = page.locator("#verify-hint")
        assert hint.is_visible()
        assert _norm(hint.inner_text()) == "45 Kanten sind noch nicht inhaltlich geprüft. Jetzt prüfen (ca. 1 Cent)", hint.inner_text()
        shot(page, "42_pruefhinweis")
        before = page.evaluate("window.__cy.nodes('[type]').length")
        page.locator("#verify-btn").click()
        page.wait_for_function("document.querySelector('#verify-btn') && document.querySelector('#verify-btn').disabled")
        assert "Prüfe …" in hint.inner_text() and "bis zu einer Minute" in hint.inner_text()
        page.wait_for_selector("#toast:not([hidden])")
        page.wait_for_function("document.querySelector('#toast').innerText.includes('Geprüft')")
        assert "Geprüft: 30 tragen, 10 teilweise, 5 tragen nicht" in page.locator("#toast").inner_text()
        assert state["posted"] == 1
        assert not hint.is_visible()
        assert page.evaluate("window.__cy.nodes('[type]').length") == before
        assert "Inhalt trägt" in page.locator("#metrics").inner_text()
    finally:
        page.unroute("**/api/investigations/5/verify")
        page.unroute(re.compile(r".*/api/investigations/5$"))
    # Untersuchung mit vollständiger Prüfung (28) zeigt keinen Hinweis
    open_inv(page, 28)
    assert not page.locator("#verify-hint").is_visible()


def test_43_pruefung_fehler_402(page):
    page.route("**/api/investigations/5/verify", lambda route: route.fulfill(
        status=402, content_type="application/json", body=json.dumps({"detail": "Gesamtbudget 5.00 USD erreicht"})))
    try:
        open_inv(page, 5)
        page.locator("#verify-btn").click()
        page.wait_for_function("document.querySelector('#toast').innerText.includes('Prüfung fehlgeschlagen')")
        assert "Das Kostenlimit ist erreicht." in page.locator("#toast").inner_text()
        assert page.locator("#verify-btn").is_enabled()
        page.errors[:] = [e for e in page.errors if "402" not in e]  # erwartete Browser-Meldung des gefakten Fehlers
    finally:
        page.unroute("**/api/investigations/5/verify")


def _nonfirm_visible(page):
    return page.evaluate("window.__cy.nodes('[type]').filter(n => n.style('display') !== 'none' && "
                         "['produkt','technologie','person_sonstiges'].includes(n.data('type'))).length")


def test_44_nur_firmen(page):
    open_inv(page, 8)
    page.evaluate("try { localStorage.removeItem('rk_firms'); } catch (e) {}")
    page.reload()
    page.wait_for_function("window.__cy && window.__cy.nodes().length > 0")
    btn = page.locator("#firm-btn")
    assert btn.is_visible() and btn.get_attribute("aria-pressed") == "false"
    assert _norm(btn.inner_text()) == "Nur Firmen"
    vis_before = _nonfirm_visible(page)
    edges_before = len(_visible_edge_ids(page))
    kanten_tile_before = page.locator("#metrics .tile").first.inner_text()
    assert vis_before > 0
    shot(page, "44_firmen_aus")
    btn.click()
    page.wait_for_function("document.querySelector('#firm-btn').getAttribute('aria-pressed') === 'true'")
    page.wait_for_timeout(300)
    assert _nonfirm_visible(page) == 0
    assert len(_visible_edge_ids(page)) < edges_before
    # alle sichtbaren Kanten verbinden nur Firmen, Organisationen oder Marken
    assert page.evaluate("window.__cy.edges('[status]').filter(e => e.style('display') !== 'none').filter(e => "
                         "['produkt','technologie','person_sonstiges'].includes(e.source().data('type')) || "
                         "['produkt','technologie','person_sonstiges'].includes(e.target().data('type'))).length") == 0
    assert page.evaluate("localStorage.getItem('rk_firms')") == "1"
    assert page.locator("#metrics .tile").first.inner_text() != kanten_tile_before
    shot(page, "44_firmen_an")
    # Firmen-Panel nennt die ausgeblendeten Produkte und Technologien
    data = httpx.get(f"{BASE}/api/investigations/8").json()
    ents = {e["id"]: e for e in data["entities"]}
    hid = {"produkt", "technologie", "person_sonstiges"}
    cand = None
    for r in data["relations"]:
        a, b = ents[r["subject_id"]], ents[r["object_id"]]
        if r["status"] != "unbelegt" and a["type"] == "unternehmen" and b["type"] in hid:
            cand = a
            break
    assert cand
    on_map = page.evaluate(f"window.__cy.getElementById('e{cand['id']}').style('display') !== 'none'")
    if on_map:
        page.evaluate(f"window.__cy.getElementById('e{cand['id']}').emit('tap'), null")
        page.wait_for_selector("#beleg .node-panel")
        assert "Produkte und Technologien:" in page.locator("#beleg .node-panel").inner_text()
        page.locator("#beleg .back-link").click()
    # Reload behält den Schalter
    page.reload()
    page.wait_for_function("window.__cy && window.__cy.nodes().length > 0")
    page.wait_for_timeout(300)
    assert page.locator("#firm-btn").get_attribute("aria-pressed") == "true" and _nonfirm_visible(page) == 0
    # aus: Produkte sind wieder da
    page.locator("#firm-btn").click()
    page.wait_for_function("document.querySelector('#firm-btn').getAttribute('aria-pressed') === 'false'")
    page.wait_for_timeout(300)
    assert _nonfirm_visible(page) == vis_before
    assert len(_visible_edge_ids(page)) == edges_before
    assert page.evaluate("localStorage.getItem('rk_firms')") == "0"


def test_42_lagebild(page):
    data = httpx.get(f"{BASE}/api/investigations/28").json()
    good = [r for r in data["relations"] if r["status"] == "belegt"]
    assert len(good) >= 4
    ids = [r["id"] for r in good[:4]]
    players = [e for e in data["entities"] if e["type"] == "unternehmen"][:2]
    brief = {"headline": "Testlagebild: Wer hängt woran?",
             "findings": [{"text": "Erste Kernaussage.", "edges": ids[:2]}, {"text": "Zweite Kernaussage.", "edges": ids[2:4]}],
             "players": [{"name": e["name"], "entity_id": e["id"], "role": "Testrolle"} for e in players],
             "connections": [{"text": "Versteckte Verbindung.", "edges": ids[1:3]}],
             "gaps": ["Eine Lücke."], "next_questions": ["Wer liefert noch an diese Firmen?"],
             "dropped": 1, "n_usable": 30, "n_total": 40, "prompt_version": "B1", "model": "test-modell",
             "cached": True, "created_at": "2026-10-06T10:00:00", "cost_usd": 0.01}
    calls = []

    def handler(route):
        calls.append(route.request.method)
        if route.request.method == "GET" and len([c for c in calls if c == "GET"]) == 1:
            route.fulfill(status=404, content_type="application/json", body='{"detail": "kein aktuelles Lagebild"}')
        else:
            route.fulfill(status=200, content_type="application/json", body=json.dumps(brief))
    page.route("**/api/investigations/28/briefing", handler)
    try:
        open_inv(page, 28)
        assert page.locator("#brief-btn").is_visible() and not page.locator("#brief").is_visible()
        page.locator("#brief-btn").click()
        page.wait_for_selector("#brief .brief-head")  # GET 404, dann POST
        assert calls == ["GET", "POST"]
        assert "Testlagebild" in page.locator("#brief .brief-head").inner_text()
        assert page.locator("#brief .brief-card").count() == 3
        foot = page.locator("#brief .brief-foot").inner_text()
        assert "30 von 40 Kanten belastbar" in foot and "1 Aussage ohne Beleg verworfen" in foot and "1,0 Cent" in foot
        page.wait_for_timeout(900)
        shot(page, "46_lagebild")
        # Belege zeigen hebt genau die Kanten hervor
        page.locator("#brief .brief-show").first.click()
        page.wait_for_function("window.__cy.edges('.fo').length > 0")
        fo = page.evaluate("window.__cy.edges('.fo').map(e => e.id())")
        assert sorted(fo) == sorted(f"k{i}" for i in ids[:2])
        assert page.locator("#brief .brief-show").first.get_attribute("aria-pressed") == "true"
        assert page.locator("#focus-chip").is_visible() and "2 Belege" in page.locator("#focus-text").inner_text()
        shot(page, "47_lagebild_belege")
        # Kante tippen öffnet das Belegpanel
        page.evaluate(f"window.__cy.getElementById('k{ids[0]}').emit('tap'), null")
        page.wait_for_selector("#beleg .ev-card, #beleg .ev, #beleg blockquote")
        # Schlüsselakteur wählt den Knoten
        page.locator("#brief .brief-chip.player").first.click()
        page.wait_for_selector("#beleg .node-panel")
        # Nächste Frage füllt das Fragefeld, ohne abzusenden
        page.locator("#brief .brief-chip.question").click()
        assert page.locator("#aq").input_value() == "Wer liefert noch an diese Firmen?"
        assert page.locator("#tab-fragen").is_visible()
        assert page.locator("#answers .answer").count() == 0
        # Esc schließt und setzt die Hervorhebung zurück
        page.locator("body").click(position={"x": 5, "y": 5})
        page.keyboard.press("Escape")
        assert not page.locator("#brief").is_visible()
        assert page.evaluate("window.__cy.edges('.fo').length") == 0
        # zweiter Klick: GET liefert jetzt den Cache, kein POST mehr
        page.locator("#brief-btn").click()
        page.wait_for_selector("#brief .brief-head")
        assert calls == ["GET", "POST", "GET"]
        page.locator("#brief .brief-show").nth(2).click()  # versteckte Verbindung
        page.wait_for_function("window.__cy.edges('.fo').length === 2")
        page.locator("#brief .brief-close").click()
        assert not page.locator("#brief").is_visible() and page.evaluate("window.__cy.edges('.fo').length") == 0
        # Neu erstellen sendet force=true
        page.locator("#brief-btn").click()
        page.wait_for_selector("#brief .brief-renew")
        with page.expect_request(lambda r: r.method == "POST" and r.url.endswith("/28/briefing")) as rq:
            page.locator("#brief .brief-renew").click()
        assert json.loads(rq.value.post_data)["force"] is True
        page.wait_for_selector("#brief .brief-head")
        page.keyboard.press("Escape")
    finally:
        page.unroute("**/api/investigations/28/briefing", handler)


def _tl_visible(page):
    return page.evaluate("window.__cy.edges('[status]').not('.fhide').not('.tlhide').length")


def _tl_total(page):
    return page.evaluate("window.__cy.edges('[status]').not('.fhide').length")


def test_45_zeitraffer_schritte_und_esc(page):
    open_inv(page, 36)
    btn = page.locator("#tl-btn")
    assert btn.is_visible() and "Zeitraffer" in btn.inner_text()
    total = _tl_total(page)
    assert total > 20
    pos_js = "JSON.stringify(window.__cy.nodes('[type]').map(n => [n.id(), Math.round(n.position().x), Math.round(n.position().y)]))"
    pos_before = page.evaluate(pos_js)
    btn.click()
    page.wait_for_selector("#tl-box:not([hidden])")
    page.wait_for_timeout(400)
    first = _tl_visible(page)
    assert 0 < first < total
    title = page.locator("#tl-title").inner_text()
    assert re.match(r"Schritt 1 von \d+: .+ · \+\d+ Kanten?$", title), title
    assert re.match(r"Firmen \d+ · Kanten \d+$", page.locator("#tl-count").inner_text())
    shot(page, "45_zeitraffer")
    seen = [first]
    for _ in range(4):
        page.wait_for_timeout(1000)
        seen.append(_tl_visible(page))
    assert seen == sorted(seen) and seen[-1] > first, seen
    # Layout bleibt stabil
    assert page.evaluate(pos_js) == pos_before
    page.keyboard.press("Escape")
    assert not page.locator("#tl-box").is_visible()
    assert _tl_visible(page) == total
    assert page.evaluate("window.__cy.elements('.tlhide').length") == 0
    # zweiter Lauf, Abbruch per Stopp-Knopf
    btn.click()
    page.wait_for_selector("#tl-box:not([hidden])")
    page.locator("#tl-stop").click()
    assert not page.locator("#tl-box").is_visible() and _tl_visible(page) == total


def test_45b_zeitraffer_wellen_ansicht_und_reduziert(page):
    open_inv(page, 8)  # ein Schritt: Wellen nach Grad
    total = _tl_total(page)
    page.locator("#tl-btn").click()
    page.wait_for_selector("#tl-box:not([hidden])")
    page.wait_for_timeout(300)
    title = page.locator("#tl-title").inner_text()
    assert re.match(r"Etappe 1 von 6 · \+\d+ Kanten?$", title), title
    assert 0 < _tl_visible(page) < total
    page.keyboard.press("Escape")
    # respektiert die Ansicht: Nur Firmen
    page.locator("#firm-btn").click()
    page.wait_for_timeout(300)
    firm_total = _tl_total(page)
    assert firm_total < total
    page.locator("#tl-btn").click()
    page.wait_for_timeout(500)
    assert 0 < _tl_visible(page) <= firm_total
    page.keyboard.press("Escape")
    assert _tl_visible(page) == firm_total
    page.locator("#firm-btn").click()
    page.wait_for_timeout(300)
    # reduzierte Bewegung: trotzdem nacheinander
    page.emulate_media(reduced_motion="reduce")
    try:
        page.locator("#tl-btn").click()
        page.wait_for_selector("#tl-box:not([hidden])")
        page.wait_for_timeout(300)
        assert 0 < _tl_visible(page) < total
        page.keyboard.press("Escape")
        assert _tl_visible(page) == total
    finally:
        page.emulate_media(reduced_motion="no-preference")


def test_46_quote_link(page):
    open_inv(page, 8)

    def ql(u, q):
        return page.evaluate("([u, q]) => window.__quoteLink(u, q)", [u, q])

    u = "https://example.com/a?x=1"
    # kurzes Zitat komplett, Rand-Zeichen und Punkt entfernt
    assert ql(u, "„Siemens liefert an BMW.“") == u + "#:~:text=Siemens%20liefert%20an%20BMW"
    # genau 10 Wörter: noch komplett
    ten = "eins zwei drei vier fünf sechs sieben acht neun zehn"
    assert ql(u, ten) == u + "#:~:text=eins%20zwei%20drei%20vier%20f%C3%BCnf%20sechs%20sieben%20acht%20neun%20zehn"
    # langes Zitat: erste 7 und letzte 4 Wörter
    long_q = ten + " elf zwölf dreizehn vierzehn"
    assert ql(u, long_q) == u + "#:~:text=eins%20zwei%20drei%20vier%20f%C3%BCnf%20sechs%20sieben,elf%20zw%C3%B6lf%20dreizehn%20vierzehn"
    # Komma, Bindestrich, & und Klammern werden kodiert
    r = ql(u, "Müller-Werke, Köln & Co (Ost) liefert an Meyer-Stahl, Essen, und weitere Partner in Europa, Asien-Pazifik")
    start, end = r.split("#:~:text=")[1].split(",")
    assert "%2D" in start and "%2C" in start and "%26" in start and "%28" in start
    assert "-" not in start and "&" not in start and "(" not in start
    assert end.endswith("Asien%2DPazifik") and "-" not in end
    # vorhandenes # wird ersetzt
    r = ql("https://example.com/a#abschnitt-2", "Kurzes Zitat hier")
    assert r == "https://example.com/a#:~:text=Kurzes%20Zitat%20hier" and r.count("#") == 1
    # Auslassung: längstes Stück
    assert ql(u, "Kurz […] dies ist das deutlich längere Stück").endswith("#:~:text=dies%20ist%20das%20deutlich%20l%C3%A4ngere%20St%C3%BCck")
    # leeres Zitat oder keine http-URL bleibt unverändert
    assert ql(u, "  “ … ”  ") == u and ql("javascript:alert(1)", "abc") == "javascript:alert(1)"


def _png_corner(page, path):
    import base64
    b64 = base64.b64encode(Path(path).read_bytes()).decode()
    return page.evaluate("""async (b64) => {
        const img = new Image(); img.src = 'data:image/png;base64,' + b64; await img.decode();
        const c = document.createElement('canvas'); c.width = img.width; c.height = img.height;
        const x = c.getContext('2d'); x.drawImage(img, 0, 0);
        return Array.from(x.getImageData(2, 2, 1, 1).data);
    }""", b64)


def test_47_karte_als_bild_export(page):
    from datetime import date
    open_inv(page, 28)
    page.locator("#export-btn").click()
    items = page.locator("#export-pop .menu-item").all_inner_texts()
    assert any("Karte als Bild (PNG)" in t for t in items) and any("Ganze Karte als Bild" in t for t in items), items
    with page.expect_download() as dl:
        page.locator("#export-png").click()
    assert dl.value.suggested_filename == f"recherchekarte-28-{date.today().isoformat()}.png"
    p = dl.value.path()
    assert Path(p).read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"
    light = _png_corner(page, p)
    assert min(light[:3]) > 200, light
    page.locator("#export-btn").click()
    with page.expect_download() as dl2:
        page.locator("#export-png-full").click()
    assert dl2.value.suggested_filename.endswith(".png") and Path(dl2.value.path()).stat().st_size > 1000
    # Dunkelmodus: dunkler Hintergrund
    page.locator("#theme-btn").click()
    try:
        page.wait_for_timeout(300)
        page.locator("#export-btn").click()
        with page.expect_download() as dl3:
            page.locator("#export-png").click()
        dark = _png_corner(page, dl3.value.path())
        assert max(dark[:3]) < 80, dark
        shot(page, "47_export_dunkel")
    finally:
        page.locator("#theme-btn").click()
        page.wait_for_timeout(200)


def test_48_praesentationsmodus(page):
    open_inv(page, 5)
    page.evaluate("try { localStorage.removeItem('rk_present'); } catch (e) {}")
    first_fs = "parseFloat(window.__cy.nodes('[type]').filter(n => !n.hasClass('hub'))[0].style('font-size'))"
    edge_w = "parseFloat(window.__cy.edges('[status]')[0].style('width'))"
    fs0, w0 = page.evaluate(first_fs), page.evaluate(edge_w)
    assert page.locator("#left").bounding_box()["x"] >= 0
    assert page.locator("#present-btn").get_attribute("title") == "Präsentationsmodus (P)"
    # in einem Eingabefeld schaltet P nicht um
    page.locator("#search").focus()
    page.keyboard.type("p")
    assert not page.evaluate("document.documentElement.classList.contains('present')")
    page.locator("#search").fill("")
    page.evaluate("document.activeElement.blur()")
    page.keyboard.press("p")
    page.wait_for_function("document.documentElement.classList.contains('present')")
    page.wait_for_timeout(400)
    assert page.locator("#present-btn").get_attribute("aria-pressed") == "true"
    box = page.locator("#left").bounding_box()
    assert box is None or box["x"] + box["width"] <= 1, box  # Liste eingeklappt
    assert page.evaluate(first_fs) > fs0 + 4, (fs0, page.evaluate(first_fs))
    assert page.evaluate(edge_w) > w0
    assert page.evaluate("localStorage.getItem('rk_present')") == "1"
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    shot(page, "50_praesentation")
    # Liste per Knopf wieder aufklappbar
    page.locator("#menu-btn").click()
    page.wait_for_timeout(350)
    assert page.locator("#left").bounding_box()["x"] >= 0 and page.locator("#inv-list").is_visible()
    page.keyboard.press("Escape")
    page.wait_for_timeout(350)
    # Zustand bleibt nach Reload
    open_inv(page, 5)
    assert page.evaluate("document.documentElement.classList.contains('present')")
    assert page.evaluate(first_fs) > fs0 + 4
    # Dunkelmodus
    page.locator("#theme-btn").click()
    try:
        page.wait_for_timeout(300)
        assert page.evaluate(first_fs) > fs0 + 4
        shot(page, "50b_praesentation_dunkel")
    finally:
        page.locator("#theme-btn").click()
    # aus per Knopf
    page.locator("#present-btn").click()
    page.wait_for_timeout(400)
    assert not page.evaluate("document.documentElement.classList.contains('present')")
    assert abs(page.evaluate(first_fs) - fs0) < 0.5
    assert page.evaluate("localStorage.getItem('rk_present')") == "0"
    assert page.locator("#left").bounding_box()["x"] >= 0


def _station_state(page):
    return page.evaluate("""() => ({
      active: [...document.querySelectorAll('#progress .station')].findIndex(li => li.classList.contains('active')),
      done: document.querySelectorAll('#progress .station.done').length,
      now: (document.querySelector('#progress .now-text') || {}).textContent })""")


def test_49_stationenleiste_gemockt(page):
    state = {"i": 0}
    seq = [
        ("Suche über SearXNG (10 Treffer gesucht)", 0, "gesucht werden 10 Treffer"),
        ("Suche: tsmc kunden | tsmc konkurrenten", 0, "Suchanfragen"),
        ("10 URLs, lade Seiten", 1, "10 Seiten werden geladen"),
        ("6 von 10 Quellen geladen", 1, "6 von 10 Seiten geladen"),
        ("120 Chunks", 2, "120 Abschnitte"),
        ("80 Chunks nach Vorfilter, starte Extraktion", 3, "80 passende Abschnitte"),
        ("Extraktion 8/16", 3, "8 von 16 Abschnitten gelesen"),
        ("Zitat-Gate: 41 von 52 Zitaten stehen in der Quelle", 4, "41 von 52 Zitaten"),
        ("Namen zusammenführen", 5, "zusammengeführt"),
        ("Kanten prüfen", 6, "Zweite KI-Prüfung"),
        ("Irgendein neuer Text", 6, "Irgendein neuer Text"),  # unbekannt: Station bleibt
    ]

    def post_handler(route):
        if route.request.method == "POST":
            route.fulfill(status=200, content_type="application/json", body='{"id": 9996}')
        else:
            route.fallback()

    def status_handler(route):
        route.fulfill(status=200, content_type="application/json", body=_status_json(seq[state["i"]][0]))
    page.route("**/api/investigations", post_handler)
    page.route("**/api/investigations/9996/status", status_handler)
    try:
        open_inv(page, 5)
        page.locator("#new-btn").click()
        page.fill("#nq", "Wer liefert an wen? (Stationentest)")
        page.locator("#start-btn").click()
        page.wait_for_selector("#progress .station")
        assert page.locator("#progress .station").count() == 8
        names = [_norm(t) for t in page.locator("#progress .st-name").all_inner_texts()]
        assert names == ["Suche", "Seiten laden", "Abschnitte", "Extraktion", "Zitat-Gate", "Namen zusammenführen", "Inhalt prüfen", "Karte"], names
        assert "Steht das Zitat wörtlich in der Quelle?" in page.locator("#progress").inner_text()
        for i, (text, active, now) in enumerate(seq):
            state["i"] = i
            page.wait_for_function(
                "([a, n]) => { const l = [...document.querySelectorAll('#progress .station')]; const k = l.findIndex(x => x.classList.contains('active'));"
                " const t = (document.querySelector('#progress .now-text') || {}).textContent || '';"
                " return k === a && t.includes(n); }", arg=[active, now], timeout=8000)
            st = _station_state(page)
            assert st["active"] == active and st["done"] == active, (text, st)
            if text.startswith("Extraktion") or text.startswith("Zitat-Gate"):
                shot(page, "51_pipeline_" + ("extraktion" if text.startswith("Extraktion") else "gate"))
        assert page.locator("#progress .station.active").get_attribute("aria-current") == "step"
        assert "Zitate belegt" in page.locator("#progress .prog-facts").inner_text()
    finally:
        page.unroute("**/api/investigations", post_handler)
        page.unroute("**/api/investigations/9996/status")
        page.evaluate("document.getElementById('progress').hidden = true")


def test_50_stationenleiste_tiefenrunde(page):
    state = {"step": "Runde 1 von 3: Suche über SearXNG (10 Treffer gesucht)", "round": 1}

    def post_handler(route):
        if route.request.method == "POST":
            route.fulfill(status=200, content_type="application/json", body='{"id": 9995}')
        else:
            route.fallback()
    page.route("**/api/investigations", post_handler)
    page.route("**/api/investigations/9995/status", lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps(
        {"status": "laeuft", "step": state["step"], "error": None, "last_extend_error": None, "depth": 3, "round": state["round"]})))
    try:
        open_inv(page, 5)
        page.locator("#new-btn").click()
        page.locator("#depth-cards .mode-card").nth(1).click()
        page.fill("#nq", "Wer liefert an wen? (Rundentest)")
        page.locator("#start-btn").click()
        page.wait_for_selector("#progress .station")
        assert page.locator("#progress .round-badge").inner_text() == "Runde 1 von 3"
        state.update(step="Runde 2 von 3: Lieferanten, Kunden und Beteiligungen von CATL: Extraktion 4/16", round=2)
        page.wait_for_function("document.querySelector('#progress .round-badge').textContent === 'Runde 2 von 3'", timeout=8000)
        page.wait_for_function("document.querySelector('#progress .station.active .st-name').textContent === 'Extraktion'", timeout=8000)
        assert "4 von 16 Abschnitten gelesen" in page.locator("#progress .now-text").inner_text()
        assert "Beteiligungen von CATL" in page.locator("#progress .round-cur").inner_text()
        # Neue Firma in derselben Runde: Leiste beginnt von vorn
        state.update(step="Runde 2 von 3: Lieferanten, Kunden und Beteiligungen von BYD")
        page.wait_for_function("document.querySelector('#progress .station.active .st-name').textContent === 'Suche'", timeout=8000)
        assert page.locator("#progress .station.done").count() == 0
        # Firmenname mit Schlüsselwort stört die Zuordnung nicht
        state.update(step="Runde 2 von 3: Lieferanten, Kunden und Beteiligungen von Namen Chunks AG: 6 von 8 Quellen geladen")
        page.wait_for_function("document.querySelector('#progress .station.active .st-name').textContent === 'Seiten laden'", timeout=8000)
        state.update(step="Runde 2 von 3: Namen zusammenführen")
        page.wait_for_function("document.querySelector('#progress .station.active .st-name').textContent === 'Namen zusammenführen'", timeout=8000)
    finally:
        page.unroute("**/api/investigations", post_handler)
        page.unroute("**/api/investigations/9995/status")
        page.evaluate("document.getElementById('progress').hidden = true")


def test_99_keine_konsolenfehler(page):
    assert page.errors == []
