"""Clicks through the guided tour of the static demo in headless Edge (German and English).

For every step it presses "Show me" where there is one, saves a screenshot and checks for script errors.
Usage: python scripts/demo/check_tour.py <screenshot folder>   (demo served on http://127.0.0.1:8765)
"""
import sys
from playwright.sync_api import sync_playwright

OUT = sys.argv[1]
with sync_playwright() as p:
    b = p.chromium.launch(channel="msedge", headless=True)
    for locale in ("de-DE", "en-US"):
        ctx = b.new_context(viewport={"width": 1600, "height": 900}, locale=locale)
        pg = ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto("http://127.0.0.1:8765/index.html#36")
        pg.wait_for_selector("#demo-tour:not([hidden])", timeout=20000)
        steps = int(pg.locator(".dt-head").inner_text().split("/")[-1].strip().split()[0])
        for n in range(steps):
            show = pg.locator(".dt-show")
            if show.count():
                show.click()
                pg.wait_for_timeout(2200)
            pg.screenshot(path=f"{OUT}/tour_{locale}_{n + 1}.png")
            title = pg.locator("#demo-tour b").inner_text()
            print(locale, n + 1, "/", steps, "|", title)
            pg.locator(".dt-next").click()
            pg.wait_for_timeout(400)
        print(locale, "tour closed:", pg.locator("#demo-tour").is_hidden(), "| errors:", errs[:3])
        # Second visit: the tour must not start again by itself.
        pg.reload()
        pg.wait_for_timeout(4000)
        print(locale, "auto start on second visit:", pg.locator("#demo-tour").count() > 0 and pg.locator("#demo-tour").is_visible())
        ctx.close()
    b.close()
