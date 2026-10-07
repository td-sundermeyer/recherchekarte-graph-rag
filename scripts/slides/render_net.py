r"""Zeichnet das Netz aus netz_alle.json neu, in den Farben der Landingpage (transparenter Hintergrund).
Positionen stammen aus der App (export_net.py), Darstellung ist eigene: feine Linien, kleine Punkte,
die meistvernetzten Firmen in Signalorange mit Namen.
Aufruf: .venv\Scripts\python scripts\slides\render_net.py   (schreibt docs/folien/bilder/netz_marke_*.png)"""
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

Image.MAX_IMAGE_PIXELS = None
ROOT = Path(__file__).resolve().parents[2]
D = ROOT / "docs" / "folien"
FONT_B = str(D / "fonts" / "bricolage-grotesque-700-normal.ttf")
FONT_M = str(D / "fonts" / "jetbrains-mono-400-normal.ttf")
FIRM = {"unternehmen", "marke", "organisation"}

STYLES = {
    "dunkel": dict(edge=(239, 238, 233, 60), node=(239, 238, 233, 235), other=(239, 238, 233, 120),
                   hub=(224, 103, 61, 255), label=(252, 252, 250, 255), small=(239, 238, 233, 150)),
    "hell": dict(edge=(23, 32, 28, 55), node=(8, 122, 85, 255), other=(23, 32, 28, 110),
                 hub=(200, 85, 47, 255), label=(23, 32, 28, 255), small=(23, 32, 28, 150)),
}
SCALE, PAD, N_HUBS, N_SMALL = 4.0, 900, 8, 12


def hub_r(n: dict) -> float:
    return 46 + min(n["deg"], 20) * 3.2


def render(name: str, st: dict) -> None:
    g = json.loads((D / "bilder" / "netz_alle.json").read_text(encoding="utf-8"))
    xs = [n["x"] for n in g["nodes"]]
    ys = [n["y"] for n in g["nodes"]]
    x0, y0 = min(xs), min(ys)
    W = int((max(xs) - x0) * SCALE) + 2 * PAD
    H = int((max(ys) - y0) * SCALE) + 2 * PAD
    pos = {n["id"]: ((n["x"] - x0) * SCALE + PAD, (n["y"] - y0) * SCALE + PAD) for n in g["nodes"]}
    ranked = sorted(g["nodes"], key=lambda n: -n["deg"])
    hubs = [n for n in ranked if n["type"] in FIRM][:N_HUBS]
    hub_ids = {n["id"] for n in hubs}
    smalls = [n for n in ranked if n["type"] in FIRM and n["id"] not in hub_ids
              and (n["label"] or " ")[:1].isupper()][:N_SMALL]

    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for e in g["edges"]:
        d.line([pos[e["s"]], pos[e["t"]]], fill=st["edge"], width=9)
    im = Image.alpha_composite(im, lay)
    d = ImageDraw.Draw(im)
    for n in g["nodes"]:
        x, y = pos[n["id"]]
        if n["id"] in hub_ids:
            r = hub_r(n)
            d.ellipse([x - r, y - r, x + r, y + r], fill=st["hub"])
        elif n["type"] in FIRM:
            d.ellipse([x - 24, y - 24, x + 24, y + 24], fill=st["node"])
        else:
            d.ellipse([x - 17, y - 17, x + 17, y + 17], outline=st["other"], width=7)

    fb = ImageFont.truetype(FONT_B, 250)
    fm = ImageFont.truetype(FONT_M, 100)
    # Knotenpunkte als Hindernisse, damit Beschriftungen keine großen Punkte überdecken
    placed = [(pos[n["id"]][0] - hub_r(n), pos[n["id"]][1] - hub_r(n), pos[n["id"]][0] + hub_r(n),
               pos[n["id"]][1] + hub_r(n)) for n in hubs]

    def free(bb):
        return all(bb[2] < q[0] or bb[0] > q[2] or bb[3] < q[1] or bb[1] > q[3] for q in placed)

    for n in hubs + smalls:
        x, y = pos[n["id"]]
        label = " ".join((n["label"] or "").split())[:30]
        hub = n["id"] in hub_ids
        r = hub_r(n) if hub else 24
        font, fill, gap = (fb, st["label"], 34) if hub else (fm, st["small"], 30)
        own = (x - r, y - r, x + r, y + r)
        if own in placed:
            placed.remove(own)
        options = ((x + r + gap, y, "lm"), (x - r - gap, y, "rm"), (x, y + r + gap, "mt"), (x, y - r - gap, "mb"))
        for ax, ay, anchor in options:
            bb = d.textbbox((ax, ay), label, font=font, anchor=anchor)
            bb = (bb[0] - 24, bb[1] - 16, bb[2] + 24, bb[3] + 16)
            if free(bb) and 0 < bb[0] and bb[2] < W:
                d.text((ax, ay), label, font=font, fill=fill, anchor=anchor)
                placed.append(bb)
                break
        else:
            if hub:  # große Namen immer zeigen
                d.text(options[0][:2], label, font=font, fill=fill, anchor="lm")
        if hub:
            placed.append(own)

    out = D / "bilder" / f"netz_marke_{name}.png"
    im = im.resize((W // 2, H // 2), Image.LANCZOS)
    im.save(out, optimize=True)
    print(out.name, im.size)


for k, v in STYLES.items():
    render(k, v)
