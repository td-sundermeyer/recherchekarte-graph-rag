"""Compares the JS path search in the demo with the real API for random entity pairs."""
import json
import os
import random
import sys

REPO, DB = sys.argv[1:3]
os.environ.update({"DB_PATH": DB, "OPENAI_API_KEY": "", "AUTO_RESOLVE": "0", "RELEVANCE_LAZY_EMBED": "0"})
sys.path.insert(0, REPO)
from fastapi.testclient import TestClient  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402
from app.main import app  # noqa: E402

c = TestClient(app)
random.seed(7)
pairs = []
for inv in (35, 36, 8):
    ents = [e["id"] for e in c.get(f"/api/investigations/{inv}").json()["entities"]]
    pairs += [(inv, *random.sample(ents, 2)) for _ in range(40)]

with sync_playwright() as p:
    b = p.chromium.launch(channel="msedge", headless=True)
    pg = b.new_page()
    pg.goto("http://127.0.0.1:8765/index.html")
    pg.wait_for_timeout(1500)
    same = diff = 0
    for inv, a, z in pairs:
        server = c.get(f"/api/investigations/{inv}/path?a={a}&b={z}").json()
        demo = pg.evaluate(f"async () => (await fetch('/api/investigations/{inv}/path?a={a}&b={z}')).json()")
        if json.dumps(server, sort_keys=True) == json.dumps(demo, sort_keys=True):
            same += 1
        else:
            diff += 1
            if diff <= 3:
                print("ABWEICHUNG", inv, a, z, json.dumps(server)[:200], "|", json.dumps(demo)[:200])
    print(f"{same} gleich, {diff} abweichend, davon mit Pfad im Server:",
          sum(1 for inv, a, z in pairs if c.get(f'/api/investigations/{inv}/path?a={a}&b={z}').json()['paths']))
    b.close()
