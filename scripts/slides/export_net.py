r"""Exportiert die Karte einer Untersuchung als transparente PNGs (hell und dunkel) für die Folien.
Startet einen eigenen Server auf einer DB-Kopie (Port 8033) und beendet nur diesen Prozess wieder.
Aufruf: .venv\Scripts\python scripts\slides\export_net.py 36 <Zielordner>"""
import base64
import os
import sqlite3
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import httpx
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
PORT = 8033
FIRMS = os.environ.get("FIRMS", "1")  # 1 = Ansicht Nur Firmen
inv, out = sys.argv[1], Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
tmp = Path(tempfile.mkdtemp()) / "copy.db"
src, dst = sqlite3.connect(ROOT / "data" / "recherche.db"), sqlite3.connect(tmp)
src.backup(dst); dst.close(); src.close()
env = dict(os.environ, BASIC_AUTH_USER="", BASIC_AUTH_PASS="", REQUIRE_AUTH="0", AUTO_RESOLVE="0",
           RELEVANCE_LAZY_EMBED="0", DB_PATH=str(tmp))
proc = subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app", "--port", str(PORT)], cwd=ROOT, env=env,
                        stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)
try:
    for _ in range(60):
        try:
            if httpx.get(f"http://127.0.0.1:{PORT}/healthz", timeout=1).status_code == 200:
                break
        except Exception:
            time.sleep(0.5)
    with sync_playwright() as p:
        b = p.chromium.launch(channel="msedge", headless=True)
        for theme in ("light", "dark"):
            pg = b.new_page(viewport={"width": 1600, "height": 1000})
            pg.add_init_script(f"localStorage.setItem('rk_theme','{theme}');localStorage.setItem('rk_present','1');"
                               "localStorage.setItem('rk_firms','{FIRMS}');")
            pg.goto(f"http://127.0.0.1:{PORT}/#{inv}")
            pg.wait_for_function("window.__cy && window.__cy.nodes().length > 10", timeout=30000)
            pg.wait_for_timeout(2500)
            uri = pg.evaluate("window.__cy.png({full: true, scale: 3, output: 'base64uri'})")
            (out / f"netz_{theme}.png").write_bytes(base64.b64decode(uri.split(",", 1)[1]))
            if theme == "light":  # Positionen für die eigene Darstellung in Markenfarben (render_net.py)
                graph = pg.evaluate("""() => {
                  const cy = window.__cy, vis = (e) => e.visible() && !e.hasClass('fhide');
                  const nodes = cy.nodes('[type]').filter(vis).map(n => ({id: n.id(), label: n.data('name') || '',
                    type: n.data('type'), x: n.position('x'), y: n.position('y'), deg: n.degree(false)}));
                  const ids = new Set(nodes.map(n => n.id));
                  const edges = cy.edges('[status]').filter(vis).filter(e => ids.has(e.source().id()) && ids.has(e.target().id()))
                    .map(e => ({s: e.source().id(), t: e.target().id(), status: e.data('status')}));
                  return {nodes, edges};
                }""")
                import json
                (out / os.environ.get("GRAPH_OUT", "netz.json")).write_text(json.dumps(graph, ensure_ascii=False), encoding="utf-8")
                print("graph", len(graph["nodes"]), len(graph["edges"]))
            print("ok", theme)
            pg.close()
        b.close()
finally:
    proc.terminate()
    try:
        proc.wait(10)
    except subprocess.TimeoutExpired:
        proc.kill()
