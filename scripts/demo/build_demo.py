"""Static demo of Recherchekarte for GitHub Pages.

Exports finished investigations from a copy of the local database through the real API (FastAPI TestClient,
no model calls), copies the frontend and adds demo-shim.js, which answers the frontend's /api requests
from these files. Anything that would need a server or a language model is switched off.

Usage: python build_demo.py <repo dir> <db copy> <out dir>
"""
import json
import os
import re
import shutil
import sqlite3
import sys

REPO, DB, OUT = sys.argv[1:4]
DEMO_IDS = [36, 35, 29, 8]

os.environ.update({"DB_PATH": DB, "OPENAI_API_KEY": "", "AUTO_RESOLVE": "0", "RELEVANCE_LAZY_EMBED": "0"})
sys.path.insert(0, REPO)
from fastapi.testclient import TestClient  # noqa: E402
from app.main import app  # noqa: E402

c = TestClient(app)
data_dir = os.path.join(OUT, "data")
shutil.rmtree(OUT, ignore_errors=True)
os.makedirs(data_dir)


def dump(name, obj):
    with open(os.path.join(data_dir, name), "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, separators=(",", ":"))


def get(path):
    r = c.get(path)
    r.raise_for_status()
    return r


rows = [r for r in get("/api/investigations").json() if r["id"] in DEMO_IDS]
rows.sort(key=lambda r: DEMO_IDS.index(r["id"]))
dump("investigations.json", rows)
dump("costs.json", get("/api/costs").json())

con = sqlite3.connect(DB)
for i in DEMO_IDS:
    inv = get(f"/api/investigations/{i}").json()
    dump(f"inv-{i}.json", inv)
    dump(f"status-{i}.json", get(f"/api/investigations/{i}/status").json())
    dump(f"suggestions-{i}.json", get(f"/api/investigations/{i}/suggestions").json())
    with open(os.path.join(data_dir, f"report-{i}.md"), "w", encoding="utf-8") as f:
        f.write(get(f"/api/investigations/{i}/report").text)
    chunk_ids = sorted({ev["chunk_id"] for r in inv["relations"] for ev in r.get("evidences", []) if ev.get("chunk_id")})
    dump(f"chunks-{i}.json", {str(cid): get(f"/api/chunks/{cid}").json() for cid in chunk_ids})
    row = con.execute("select json from briefings where investigation_id=? order by created_at desc limit 1", (i,)).fetchone()
    if row:
        dump(f"briefing-{i}.json", json.loads(row[0]))
    print(i, len(inv["relations"]), "Kanten,", len(chunk_ids), "Abschnitte,", "Lagebild" if row else "kein Lagebild")

# Frontend
static = os.path.join(REPO, "app", "static")
shutil.copytree(os.path.join(static, "vendor"), os.path.join(OUT, "vendor"))
shutil.copy(os.path.join(static, "app.css"), OUT)

js = open(os.path.join(static, "app.js"), encoding="utf-8").read()
old = 'href: "/api/investigations/" + S.id + "/export"'
assert old in js, "export link not found"
js = js.replace(old, 'href: "data/inv-" + S.id + ".json"')
open(os.path.join(OUT, "app.js"), "w", encoding="utf-8").write(js)

html = open(os.path.join(static, "index.html"), encoding="utf-8").read()
for a, b in [('href="/static/app.css"', 'href="app.css"'),
             ('src="/static/vendor/cytoscape.min.js"', 'src="vendor/cytoscape.min.js"'),
             ('<script src="/static/app.js"></script>', '<script src="demo-shim.js"></script>\n<script src="app.js"></script>\n<script src="demo-tour.js"></script>')]:
    assert a in html, a
    html = html.replace(a, b)
banner = ('<div id="demo-banner" role="note"><b>Demo</b><br>Fertige Recherchen zum Durchklicken, mit allen Belegen, '
          'Pfaden und dem Lagebild. Neue Recherchen und KI-Fragen brauchen den Server und sind hier abgeschaltet.<br>'
          '<a href="https://github.com/td-sundermeyer/recherchekarte-graph-rag">Code und Doku auf GitHub</a></div>\n'
          '<style>#demo-banner{position:fixed;left:12px;bottom:58px;width:236px;z-index:50;background:#f1f0ff;'
          'color:#2b2950;font:12.5px/1.45 system-ui,sans-serif;padding:10px 12px;border-radius:10px;border:1px solid #d9d6ff}'
          '#demo-banner a{color:#4f46e5}'
          '@media (max-width:900px){#demo-banner{left:auto;right:12px;bottom:12px}}</style>\n')
html = re.sub(r"(<body[^>]*>)", r"\1\n" + banner, html, count=1)
# Link previews (LinkedIn, Slack, messengers) for the published demo.
PAGE = "https://td-sundermeyer.github.io/recherchekarte-graph-rag/"
OG_TITLE = "Recherchekarte: live demo"
OG_DESC = ("Relationship maps from web sources. Every edge backed by a verbatim quote, checked in code. "
           "Click through finished research with a guided tour.")
OG = (f'<meta property="og:type" content="website"><meta property="og:title" content="{OG_TITLE}">'
      f'<meta property="og:description" content="{OG_DESC}"><meta property="og:url" content="{PAGE}">'
      f'<meta property="og:image" content="{PAGE}social-preview.png"><meta property="og:image:width" content="1280">'
      f'<meta property="og:image:height" content="640"><meta name="twitter:card" content="summary_large_image">'
      f'<meta name="description" content="{OG_DESC}">')
html = html.replace("</head>", OG + "\n</head>", 1)
shutil.copy(os.path.join(REPO, "docs", "screenshots", "social-preview.png"), OUT)
open(os.path.join(OUT, "index.html"), "w", encoding="utf-8").write(html)
shutil.copy(os.path.join(os.path.dirname(os.path.abspath(__file__)), "demo-shim.js"), OUT)
shutil.copy(os.path.join(os.path.dirname(os.path.abspath(__file__)), "demo-tour.js"), OUT)
open(os.path.join(OUT, ".nojekyll"), "w").close()
print("Demo gebaut:", OUT)
