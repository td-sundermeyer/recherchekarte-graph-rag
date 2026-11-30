"""Clicks through the static demo in headless Edge and saves screenshots."""
import json
import sys

from playwright.sync_api import sync_playwright

URL = "http://127.0.0.1:8765/index.html"
OUT = sys.argv[1]

with sync_playwright() as p:
    browser = p.chromium.launch(channel="msedge", headless=True)
    ctx = browser.new_context(viewport={"width": 1600, "height": 900})
    pg = ctx.new_page()
    errors = []
    pg.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: errors.append("PAGEERROR " + str(e)))

    pg.goto(URL + "#35")
    pg.wait_for_timeout(4000)
    pg.screenshot(path=f"{OUT}/demo_35.png")

    res = pg.evaluate("""async () => {
      const inv = await (await fetch('/api/investigations/35')).json();
      const byName = n => inv.entities.find(e => e.name === n);
      const a = byName('BMW'), b = byName('Volkswagen');
      const path = a && b ? await (await fetch('/api/investigations/35/path?a=' + a.id + '&b=' + b.id)).json() : null;
      const ev = inv.relations.find(r => r.evidences && r.evidences.length).evidences[0];
      const chunk = await fetch('/api/chunks/' + ev.chunk_id);
      const post = await fetch('/api/investigations', {method: 'POST', body: '{}'});
      return {ents: inv.entities.length, questions: inv.questions.length, qkeys: inv.questions[0] ? Object.keys(inv.questions[0]) : [],
              a: !!a, b: !!b, paths: path && path.paths.length, firstPath: path && path.paths[0],
              chunk: chunk.status, post: post.status, postMsg: (await post.json()).detail};
    }""")
    print(json.dumps(res, ensure_ascii=False)[:1500])

    pg.goto(URL + "#36")
    pg.wait_for_timeout(4000)
    btn = pg.locator("#brief-btn")
    if btn.is_visible():
        btn.click()
        pg.wait_for_timeout(2500)
    pg.screenshot(path=f"{OUT}/demo_36_lagebild.png")

    pg.goto(URL)
    pg.wait_for_timeout(2500)
    pg.screenshot(path=f"{OUT}/demo_start.png")
    print("Fehler in der Konsole:", errors[:10])
    browser.close()
