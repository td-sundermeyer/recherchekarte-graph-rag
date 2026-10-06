r"""Baut die Präsentation als PowerPoint-Datei (2026-10-06, für Freitag 09.10.).

Aufruf: .venv\Scripts\python -m scripts.build_slides   (schreibt docs/folien/Recherchekarte.pptx)
Benötigt python-pptx (nur für dieses Skript, nicht Teil der App). Alle Texte sind bearbeitbar,
Screenshots aus docs/screenshots, Sprechernotizen je Folie. Platzhalter für Dorian sind orange markiert."""
from __future__ import annotations

from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Inches, Pt

ROOT = Path(__file__).resolve().parent.parent
SHOTS = ROOT / "docs" / "screenshots"
OUT = ROOT / "docs" / "folien" / "Recherchekarte.pptx"

# Farben wie in der App (app/static/app.css)
ACCENT = RGBColor(0x4F, 0x46, 0xE5)
ACCENT_SOFT = RGBColor(0xEE, 0xF0, 0xFF)
ACCENT_LINE = RGBColor(0xC7, 0xCB, 0xFA)
TEXT = RGBColor(0x14, 0x17, 0x1C)
MUTED = RGBColor(0x55, 0x60, 0x70)
LINE = RGBColor(0xE5, 0xE7, 0xEB)
BG = RGBColor(0xF6, 0xF7, 0xF9)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
OK = RGBColor(0x14, 0x6C, 0x34)
OK_SOFT = RGBColor(0xE7, 0xF6, 0xED)
WARN = RGBColor(0xA1, 0x5C, 0x07)
WARN_SOFT = RGBColor(0xFD, 0xF3, 0xD6)
ERR = RGBColor(0xB4, 0x23, 0x18)
ERR_SOFT = RGBColor(0xFD, 0xEC, 0xEA)
TODO = RGBColor(0xD9, 0x6C, 0x00)
FONT = "Segoe UI"

W, H = Inches(13.333), Inches(7.5)
MX = Inches(0.6)  # Seitenrand


# ---------- Bausteine ----------
def _run(p, text, size=18, bold=False, color=TEXT, italic=False):
    r = p.add_run()
    r.text = text
    f = r.font
    f.name, f.size, f.bold, f.italic = FONT, Pt(size), bold, italic
    f.color.rgb = color
    return r


def textbox(slide, x, y, w, h, paras, size=18, color=TEXT, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP,
            spacing=1.1, space_after=6):
    """paras: Liste von Strings oder Listen von (text, {bold, color, size, italic}) Teilen.
    Ein String, der mit '• ' beginnt, wird als Aufzählung gesetzt. '[[...]]' markiert Platzhalter für Dorian."""
    tb = slide.shapes.add_textbox(x, y, w, h)
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = Inches(0.05)
    tf.margin_top = tf.margin_bottom = Inches(0.03)
    first = True
    for para in paras:
        p = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        p.alignment = align
        p.line_spacing = spacing
        p.space_after = Pt(space_after)
        parts = para if isinstance(para, list) else [(para, {})]
        for text, st in parts:
            for chunk, is_todo in _split_todo(text):
                _run(p, chunk, st.get("size", size), st.get("bold", False),
                     TODO if is_todo else st.get("color", color), st.get("italic", is_todo))
    return tb


def _split_todo(text):
    out, rest = [], text
    while "[[" in rest:
        a, _, b = rest.partition("[[")
        inner, _, rest = b.partition("]]")
        if a:
            out.append((a, False))
        out.append(("[" + inner + "]", True))
    if rest:
        out.append((rest, False))
    return out


def box(slide, x, y, w, h, fill=WHITE, line=LINE, radius=True, shadow=False):
    shp = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE, x, y, w, h)
    if radius:
        shp.adjustments[0] = 0.08
    shp.fill.solid()
    shp.fill.fore_color.rgb = fill
    if line is None:
        shp.line.fill.background()
    else:
        shp.line.color.rgb = line
        shp.line.width = Pt(1)
    if not shadow:
        shp.shadow.inherit = False
    shp.text_frame.text = ""
    return shp


def header(slide, title, kicker=None):
    """Aktionstitel oben links, darüber eine kleine Rubrik in Akzentfarbe."""
    y = Inches(0.45)
    if kicker:
        textbox(slide, MX, y, W - 2 * MX, Inches(0.4), [[(kicker.upper(), {"bold": True, "color": ACCENT, "size": 13})]])
        y += Inches(0.38)
    textbox(slide, MX, y, W - 2 * MX, Inches(1.0), [[(title, {"bold": True, "size": 30})]], spacing=1.0)


def footer(slide, n):
    textbox(slide, MX, H - Inches(0.45), Inches(6), Inches(0.3),
            [[("Recherchekarte · Timo Dorian Sundermeyer · KI-Analyst", {"size": 10, "color": MUTED})]])
    textbox(slide, W - MX - Inches(1), H - Inches(0.45), Inches(1), Inches(0.3),
            [[(str(n), {"size": 10, "color": MUTED})]], align=PP_ALIGN.RIGHT)


def picture(slide, path, x, y, w, h, border=True, crop=None):
    """Bild einpassen (Seitenverhältnis bleibt), zentriert im Rahmen. crop=(links, oben, rechts, unten) als
    Anteile; der Zuschnitt bleibt in PowerPoint rückgängig machbar (Bildtools, Zuschneiden)."""
    iw, ih = Image.open(path).size
    l, t, r, b = crop or (0, 0, 0, 0)
    cw, ch = iw * (1 - l - r), ih * (1 - t - b)
    scale = min(w / cw, h / ch)
    pw, ph = int(cw * scale), int(ch * scale)
    px, py = x + (w - pw) // 2, y + (h - ph) // 2
    pic = slide.shapes.add_picture(str(path), px, py, pw, ph)
    if crop:
        pic.crop_left, pic.crop_top, pic.crop_right, pic.crop_bottom = l, t, r, b
    if border:
        pic.line.color.rgb = LINE
        pic.line.width = Pt(1)
    return pic


def stat(slide, x, y, w, h, value, label, color=ACCENT, fill=WHITE, vsize=36):
    box(slide, x, y, w, h, fill=fill)
    vh = Inches(vsize / 72 * 1.35)
    textbox(slide, x + Inches(0.2), y + Inches(0.12), w - Inches(0.4), vh,
            [[(value, {"bold": True, "size": vsize, "color": color})]])
    textbox(slide, x + Inches(0.2), y + Inches(0.12) + vh, w - Inches(0.4), h - vh - Inches(0.15), [label],
            size=14, color=MUTED)


def notes(slide, text):
    slide.notes_slide.notes_text_frame.text = text.strip()


def new(prs, bg=WHITE):
    s = prs.slides.add_slide(prs.slide_layouts[6])  # leer
    s.background.fill.solid()
    s.background.fill.fore_color.rgb = bg
    return s


def table(slide, x, y, w, rows, col_w, size=13, head_fill=ACCENT_SOFT, row_h=Inches(0.42)):
    t = slide.shapes.add_table(len(rows), len(rows[0]), x, y, w, row_h * len(rows)).table
    for i, cw in enumerate(col_w):
        t.columns[i].width = cw
    for r, row in enumerate(rows):
        for c, val in enumerate(row):
            cell = t.cell(r, c)
            cell.fill.solid()
            cell.fill.fore_color.rgb = head_fill if r == 0 else WHITE
            cell.margin_left = cell.margin_right = Inches(0.08)
            cell.margin_top = cell.margin_bottom = Inches(0.04)
            tf = cell.text_frame
            tf.word_wrap = True
            p = tf.paragraphs[0]
            for chunk, is_todo in _split_todo(str(val)):
                _run(p, chunk, size, r == 0, TODO if is_todo else (ACCENT if r == 0 else TEXT), is_todo)
    return t


def chip(slide, x, y, text, fill=ACCENT_SOFT, color=ACCENT, size=13, w=None):
    w = w or Inches(0.13 * len(text) + 0.4)
    shp = box(slide, x, y, w, Inches(0.42), fill=fill, line=None)
    shp.adjustments[0] = 0.5
    tf = shp.text_frame
    tf.margin_left = tf.margin_right = Inches(0.08)
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    _run(p, text, size, True, color)
    return w


# ---------- Folien ----------
def s_title(prs):
    s = new(prs)
    picture(s, SHOTS / "23_export_karte.png", Inches(6.3), Inches(0.5), Inches(6.8), Inches(6.5), border=False)
    textbox(s, MX, Inches(1.6), Inches(6), Inches(0.5), [[("ABSCHLUSSPROJEKT KI-ANALYST", {"bold": True, "color": ACCENT, "size": 14})]])
    textbox(s, MX, Inches(2.1), Inches(6.2), Inches(1.4), [[("Recherchekarte", {"bold": True, "size": 54})]])
    textbox(s, MX, Inches(3.3), Inches(5.8), Inches(1.6),
            ["Aus vielen Quellen eine belegte Karte, die versteckte Verbindungen zwischen Unternehmen zeigt."],
            size=22, color=MUTED, spacing=1.15)
    textbox(s, MX, Inches(5.4), Inches(5.8), Inches(0.9),
            [[("Timo Dorian Sundermeyer", {"bold": True, "size": 16})],
             [("Weiterbildung KI im Unternehmenskontext · 09.10.2026", {"size": 14, "color": MUTED})]])
    notes(s, """
Begrüßung. Ein Satz: Ich habe eine Recherche-App gebaut, die aus Webquellen eine Beziehungskarte zwischen Firmen baut, und bei der jede Verbindung an einem wörtlichen Zitat hängt.
Das Bild rechts ist eine echte Karte aus der App: 212 Verbindungen zur Batterie-Lieferkette der Autoindustrie.
""")


def s_problem(prs, n):
    s = new(prs)
    header(s, "KI antwortet schnell. Prüfen kann man es kaum.", "Problem")
    stats = [("33 %", "der Aussagen eines Chat-Modells waren durch die Quellen gedeckt"),
             ("47 %", "waren in den Quellen gar nicht auffindbar"),
             ("3 von 5", "genannten Links führten ins Leere, als ich um Quellen bat")]
    x = MX
    for v, l in stats:
        stat(s, x, Inches(2.0), Inches(3.85), Inches(1.9), v, l, color=ERR)
        x += Inches(4.07)
    box(s, MX, Inches(4.4), W - 2 * MX, Inches(1.25), fill=ACCENT_SOFT, line=ACCENT_LINE)
    textbox(s, MX + Inches(0.3), Inches(4.5), W - 2 * MX - Inches(0.6), Inches(1.1),
            [[("Leitfrage: ", {"bold": True, "color": ACCENT}),
              ("Wann hilft eine graphgestützte Suche gegenüber gewöhnlicher RAG, und wann ist sie nur zusätzlicher Aufwand?", {})]],
            size=20, anchor=MSO_ANCHOR.MIDDLE)
    textbox(s, MX, Inches(5.9), W - 2 * MX, Inches(0.8),
            [[("Roter Faden meiner drei Projekte: ", {"bold": True}),
              ("Bewerbungsassistent (Make) → PROVENANCE (n8n) → Recherchekarte (eigener Code). Immer: keine Aussage ohne Beleg.", {"color": MUTED})]],
            size=16)
    footer(s, n)
    notes(s, """
Messung aus docs/baseline.md: 6 Fragen an gpt-5.4-mini ohne Recherche, Aussagen gegen die belegte Karte geprüft. 10 von 30 Aussagen gedeckt, 14 unprüfbar, 3 widersprachen. Mit der Bitte um Quellen: 3 von 5 zufällig geprüften URLs tot.
Ehrlich dazu: kleine Stichprobe, eine Größenordnung, keine Statistik.
Das Problem ist also nicht, dass die Antwort falsch klingt, sondern dass man nicht sieht, welche Aussage worauf beruht. Und jede Folgefrage beginnt bei null.
Leitfrage vorlesen.
""")


def s_pipeline(prs, n):
    s = new(prs)
    header(s, "Eine feste Pipeline: von der Frage zur belegten Karte", "Lösung")
    stations = [("1", "Suche", "KI formuliert Suchanfragen, eigene SearXNG-Suchmaschine"),
                ("2", "Seiten laden", "Haupttext extrahieren, Paywalls fallen weg"),
                ("3", "Abschnitte", "Zerlegen, Embeddings, nur passende Abschnitte weiter"),
                ("4", "Extraktion", "KI notiert Beziehungen mit wörtlichem Zitat (Structured Output)"),
                ("5", "Zitat-Gate", "Code prüft: steht das Zitat wörtlich in der Quelle?"),
                ("6", "Namen vereinen", "VW, Volkswagen, Volkswagen AG werden ein Knoten (Regeln, KI, Schutz im Code)"),
                ("7", "Inhalt prüfen", "Zweite KI prüft: trägt das Zitat die Beziehung?"),
                ("8", "Karte & Fragen", "Netz, Pfade, Antworten per RAG oder Graph, Lagebild")]
    cw, gap = Inches(2.85), Inches(0.24)
    for i, (num, name, desc) in enumerate(stations):
        row, col = divmod(i, 4)
        x = MX + col * (cw + gap)
        y = Inches(2.0) + row * Inches(2.25)
        code = name == "Zitat-Gate"
        b = box(s, x, y, cw, Inches(1.85), fill=OK_SOFT if code else WHITE, line=OK if code else LINE)
        circ = s.shapes.add_shape(MSO_SHAPE.OVAL, x + Inches(0.2), y + Inches(0.2), Inches(0.5), Inches(0.5))
        circ.fill.solid()
        circ.fill.fore_color.rgb = ACCENT
        circ.line.fill.background()
        tf = circ.text_frame
        tf.margin_left = tf.margin_right = 0
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        _run(p, num, 16, True, WHITE)
        textbox(s, x + Inches(0.8), y + Inches(0.22), cw - Inches(0.9), Inches(0.5), [[(name, {"bold": True, "size": 17})]])
        textbox(s, x + Inches(0.2), y + Inches(0.85), cw - Inches(0.4), Inches(0.95), [desc], size=13, color=MUTED)
        if col < 3:
            c = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, x + cw, y + Inches(0.92), x + cw + gap, y + Inches(0.92))
            c.line.color.rgb = ACCENT_LINE
            c.line.width = Pt(2)
    textbox(s, MX, Inches(6.45), W - 2 * MX, Inches(0.4),
            [[("Grün: reiner Code ohne KI, mit Tests. ", {"bold": True, "color": OK}),
              ("Kein Agent: feste Schritte, kein Modell wählt Werkzeuge. Python, FastAPI, SQLite, Cytoscape.", {"color": MUTED})]],
            size=13)
    footer(s, n)
    notes(s, """
Einmal von links nach rechts durch. Wichtig: Grün markiert ist reiner Code. Das Zitat-Gate ist eine Funktion ohne KI, mit Tests. Die KI darf also nichts erfinden, was nicht wörtlich in der Quelle steht.
Kein Agent, sondern Pipeline: günstiger, reproduzierbar, prüfbar.
Kosten: 2 bis 7 Cent je Recherche, eine tiefe Recherche mit drei Runden 14 Cent.
Die gleiche Anzeige sieht das Publikum gleich in der Live-Demo, während die Recherche läuft.
""")


def s_evidence(prs, n):
    s = new(prs)
    header(s, "Jede Verbindung hängt an einem Zitat, zweimal geprüft", "Belege")
    picture(s, SHOTS / "09_kante_klartext.png", MX, Inches(1.85), Inches(3.7), Inches(4.6), crop=(0.80, 0, 0, 0.42))
    picture(s, SHOTS / "16_gate2_beleg.png", MX + Inches(3.9), Inches(1.85), Inches(3.7), Inches(4.6), crop=(0.80, 0, 0, 0.40))
    x = MX + Inches(7.9)
    w = W - x - MX
    box(s, x, Inches(1.85), w, Inches(2.1), fill=OK_SOFT, line=None)
    textbox(s, x + Inches(0.2), Inches(1.95), w - Inches(0.4), Inches(2.0),
            [[("Gate 1: Zitat-Gate (Code)", {"bold": True, "color": OK})],
             "Steht das Zitat wörtlich im Abschnitt, und kommen beide Firmen darin vor?",
             [("Garantiert: keine erfundenen Zitate.", {"bold": True})]], size=15)
    box(s, x, Inches(4.1), w, Inches(2.35), fill=ACCENT_SOFT, line=None)
    textbox(s, x + Inches(0.2), Inches(4.2), w - Inches(0.4), Inches(2.2),
            [[("Gate 2: Inhalt prüfen (KI)", {"bold": True, "color": ACCENT})],
             "Trägt das Zitat die Beziehung wirklich? Gemessen gegen einen KI-Richter:",
             [("14 von 15 schlechten Kanten erkannt, 0 von 14 guten verworfen.", {"bold": True})],
             [("2 bis 3 Cent je Untersuchung", {"color": MUTED, "size": 13})]], size=15)
    textbox(s, MX, Inches(6.55), W - 2 * MX, Inches(0.4),
            [[("„Wörtlich belegt“ heißt: das Zitat existiert. Nicht: die Aussage stimmt. Am Ende entscheidet der Mensch (Bestätigen, Verwerfen).", {"color": MUTED, "italic": True})]],
            size=13)
    footer(s, n)
    notes(s, """
Beispiel im Bild: Kante CATL liefert an BMW, mit Zitat, Quelle, Abschnitt und der Plakette der zweiten Prüfung.
Wichtiger Lernpunkt: Die erste Qualitätsprobe zeigte, dass „belegt“ nur bei 64 % auch inhaltlich getragen war (Konjunktiv als Tatsache, entwickelt statt produziert, vertauschte Richtung). Deshalb Gate 2.
Fachbegriffe: Zitationshalluzination (Ziel von Gate 1), Automation Bias (deshalb der Hinweis und die Entscheidung durch den Menschen).
In der App: „Quelle öffnen“ springt direkt zur markierten Stelle auf der Originalseite.
""")


def s_network(prs, n):
    s = new(prs)
    header(s, "Erst zusammengeführte Namen machen aus Inseln ein Netz", "Karte")
    picture(s, SHOTS / "22_zeitraffer.png", MX, Inches(1.85), Inches(7.6), Inches(4.6), crop=(0.175, 0.31, 0.267, 0.076))
    x = MX + Inches(7.9)
    w = W - x - MX
    stat(s, x, Inches(1.85), w, Inches(1.5), "212", "Verbindungen nach tiefer Recherche (3 Runden, 14 Cent)", vsize=32)
    stat(s, x, Inches(3.5), w, Inches(1.5), "95 %", "der Firmen hängen in einem Netz", color=OK, vsize=32)
    textbox(s, x, Inches(5.15), w, Inches(1.4),
            ["• „VW“, „Volkswagen“, „Volkswagen-Konzern“ werden ein Knoten: Regeln, KI, Schutz im Code",
             "• Werke und Mutter/Tochter bleiben getrennt"], size=13, color=MUTED)
    textbox(s, MX, Inches(6.55), W - 2 * MX, Inches(0.4),
            [[("Bild: Zeitraffer in der App. Jede Runde recherchiert gezielt bei den wichtigsten Firmen weiter, die Karte wächst.", {"color": MUTED, "italic": True})]],
            size=13)
    footer(s, n)
    notes(s, """
Beim ersten Live-Test zerfiel die Karte in kleine Inseln, weil dieselbe Firma unter mehreren Namen auftauchte. Ohne Zusammenführung gibt es keine Pfade.
Lösung in drei Stufen: deterministische Regeln (Rechtsformen, Abkürzungen in Klammern), dann ein kleines Modell für Kürzel und Sprachvarianten, dann ein Schutz im Code, weil der Prompt allein in 2 von 10 Läufen falsch zusammenführte (LG mit LG Chem, Werk mit Firma).
Tiefe Recherche: nach dem ersten Lauf sucht die App automatisch bei den zentralen Firmen weiter. 212 Kanten, 94,8 % im größten Netz, 13,7 Cent.
Ehrlich: Die Zusammenführung allein bewegte die Vernetzung wenig (72,7 auf 75,7 %), den großen Sprung bringen die Erweiterungsrunden.
""")


def s_demo(prs, n):
    s = new(prs, bg=ACCENT)
    textbox(s, MX, Inches(2.2), W - 2 * MX, Inches(1.2), [[("Live-Demo", {"bold": True, "size": 60, "color": WHITE})]])
    textbox(s, MX, Inches(3.5), Inches(9), Inches(2.5),
            [[("1  Neue Recherche starten und die Pipeline erklären", {"color": WHITE})],
             [("2  Karte, Beleg mit Zitat, Quelle öffnen", {"color": WHITE})],
             [("3  Frage im Vergleich: RAG gegen Graph", {"color": WHITE})],
             [("4  Lagebild: Kernaussagen mit Belegen", {"color": WHITE})]], size=22, spacing=1.2)
    textbox(s, MX, Inches(6.4), W - 2 * MX, Inches(0.5),
            [[("recherche.td-sundermeyer.de", {"color": ACCENT_LINE, "size": 16})]])
    notes(s, """
Drehbuch: docs/spickzettel.md. Vorher: Präsentationsmodus an (Taste P), Demo-Untersuchung geöffnet, Strg+F5.
1. Neue Recherche starten, Batterie-Frage. Während sie läuft, an der Pipeline-Anzeige entlang erzählen. Nicht warten, dann die fertige Demo öffnen.
2. Kante CATL → BMW: Zitat, Quelle öffnen (Zitat wird auf der Originalseite markiert).
3. Fragen, Modus Vergleich: „Wie hängen BMW und Volkswagen zusammen?“ RAG: keine direkte Beziehung. Graph: Pfade über CATL und Samsung SDI.
4. Lagebild öffnen, bei Kernaussage 1 „Belege zeigen“.
Optional: Zeitraffer auf der Tiefen-Demo.
Wenn etwas hakt: Rückfall-Folien im Anhang, oder lokal starten (Spickzettel).
""")


def s_lagebild(prs, n):
    s = new(prs)
    header(s, "Vom Netz zum Lagebild: jede Aussage mit Beleg", "Für die Beratung")
    picture(s, SHOTS / "18_lagebild_belege.png", MX, Inches(1.85), Inches(7.6), Inches(4.6), crop=(0.175, 0.31, 0.267, 0.076))
    x = MX + Inches(7.9)
    w = W - x - MX
    textbox(s, x, Inches(1.9), w, Inches(4.5),
            [[("Auf Knopfdruck, ca. 1 Cent:", {"bold": True})],
             "• Überschrift, die die Frage direkt beantwortet",
             "• 3 bis 5 Kernaussagen, Schlüsselakteure",
             "• Versteckte Verbindungen über gemeinsame Partner",
             "• Lücken: was die Quellen nicht hergeben",
             [("Belegpflicht im Code:", {"bold": True, "color": ACCENT})],
             "Eine Aussage zählt nur mit Verweis auf eine geprüfte Kante, deren Firmen im Satz vorkommen. Sonst wird sie verworfen."],
            size=15, space_after=8)
    textbox(s, MX, Inches(6.55), W - 2 * MX, Inches(0.4),
            [[("Bild: „Belege zeigen“ hebt genau die Kanten hervor, auf denen Kernaussage 1 beruht.", {"color": MUTED, "italic": True})]],
            size=13)
    footer(s, n)
    notes(s, """
Das ist der Schritt von der Karte zur Entscheidungsvorlage, wie man sie in einer Beratung braucht.
Prinzip wie beim Gate: Das Modell formuliert, der Code prüft. Aussagen ohne gültigen Verweis werden verworfen, die Fußzeile zeigt, wie viele.
Beispiel Tiefen-Demo: „Tesla hat die breiteste Lieferbasis“, „Samsung SDI verbindet BMW, Mercedes-Benz und Volkswagen“, Lücke: keine Beteiligung von Tesla an einem Zellhersteller in den Quellen gefunden.
""")


def s_result(prs, n):
    s = new(prs)
    header(s, "Der Graph findet Umwege, die RAG übersieht", "Ergebnis zur Leitfrage")
    rows = [["", "RAG (Textstellen)", "Graph (Netz folgen)"],
            ["„Wie hängen BMW und Volkswagen zusammen?“", "„keine direkte Beziehung“", "2 belegte Pfade über CATL und Samsung SDI"],
            ["„Gemeinsamer Zulieferer von BMW und Tesla?“", "verneint, mit falschem Beleg", "CATL, Pfad BMW ← CATL → Tesla"],
            ["Einzelfakten, Fehlt-Fall", "gut", "gleich gut, aber teurer"],
            ["Selbstbewertung V2 (6 Fragen)", "3 korrekt · 2 teilweise · 1 falsch", "4 korrekt · 2 teilweise · 0 falsch"],
            ["Kosten je Frage", "0,51 Cent", "0,81 Cent (ca. 1,6-fach)"]]
    table(s, MX, Inches(2.0), W - 2 * MX, rows, [Inches(4.3), Inches(3.9), Inches(3.93)], size=15, row_h=Inches(0.55))
    box(s, MX, Inches(5.5), W - 2 * MX, Inches(0.95), fill=ACCENT_SOFT, line=ACCENT_LINE)
    textbox(s, MX + Inches(0.3), Inches(5.55), W - 2 * MX - Inches(0.6), Inches(0.85),
            [[("Antwort: ", {"bold": True, "color": ACCENT}),
              ("Graph lohnt sich bei Fragen über mehrere Stationen und gemeinsame Lieferanten. Er ist nur so gut wie die extrahierten Kanten.", {})]],
            size=17, anchor=MSO_ANCHOR.MIDDLE)
    textbox(s, MX, Inches(6.55), W - 2 * MX, Inches(0.4),
            [[("Gut gestützter Hinweis, kein Beweis: 6 Fragen je Modus, Bewertung durch eine KI. Quellen: docs/eval_v2.md, docs/eval_v3.md", {"color": MUTED, "italic": True})]],
            size=12)
    footer(s, n)
    notes(s, """
Das ist die Antwort auf die Leitfrage.
Stärke: Wo RAG „keine direkte Beziehung“ sagt, zeigt der Graph belegte Umwege. In V3 hat RAG bei BMW und Tesla die Verbindung sogar verneint und dabei einen Beleg zitiert, der den Satz nicht enthält.
Schwäche: Bei Einzelfakten gleich gut, aber teurer und mit viermal so viel Kontext. Was die Extraktion nicht als Kante erkennt, findet kein Pfad (Tesla und EVE Energy: RAG fand den Vertrag, der Graph nicht).
V3 (Untersuchung 35): RAG 2/3/1, Graph 3/2/1. Abstand kleiner als in V2, Untersuchungen nicht direkt vergleichbar.
[Dorian: hier ggf. eine Zeile aus deinem Vergleich mit NotebookLM, Perplexity, ChatGPT ergänzen.]
""")


def s_prompting(prs, n):
    s = new(prs)
    header(s, "Prompting: jede Änderung gemessen, nicht geraten", "Prompting")
    rows = [["Prompt", "Problem", "Änderung", "Gemessen danach"],
            ["Extraktion V1 → V2", "Aufzählungen wurden zu Beziehungen", "Gemeinsame Nennung ist keine Beziehung, Zitat nennt beide", "7 Aufzählungskanten → 0"],
            ["Extraktion V4", "Mehr Regeln gegen Spekulation", "verworfen", "schlechter: 30 % statt 64 % getragen"],
            ["Extraktion V5", "„Nobilia nutzt Gabelstapler“", "Nur Eigennamen, keine Wettbewerberlisten", "Fehlkanten 22 → 7 (Batterie)"],
            ["Suche S-V1 → S-V2", "Wörtliche Frage fand Duden-Seiten", "Kurze Anfragen, News zuerst, ergänzte Namen gestrichen", "Kamerasensoren 6 → 50 Kanten"],
            ["Antwort A-V4 → A-V5", "Umwege fehlten, Rohbegriffe im Text", "Pfade als Kette, Kurzantwort zuerst, Klartext-Kontext", "Antwort in 2 Sätzen, Pfade belegt"],
            ["Zusammenführung R-V3", "Prompt in 2 von 10 Läufen falsch", "Prompt plus Schutzregel im Code", "6 von 6 Läufen identisch"]]
    table(s, MX, Inches(1.95), W - 2 * MX, rows, [Inches(2.4), Inches(3.1), Inches(3.6), Inches(3.03)], size=13, row_h=Inches(0.56))
    textbox(s, MX, Inches(6.05), W - 2 * MX, Inches(0.8),
            [[("Lehren: ", {"bold": True}),
              ("Mehr Regeltext macht kleine Modelle nicht besser. Was ein Prompt nicht stabil hält, gehört in den Code. Über 20 Versionen in docs/prompts.md.", {"color": MUTED})]],
            size=15)
    footer(s, n)
    notes(s, """
Fünf Prompt-Familien: Extraktion, Suche, Antwort, Zusammenführung, Prüfung, dazu das Lagebild.
Zwei Beispiele herausgreifen:
1. V4 war gut gemeint, mehr Regeln gegen Spekulation, und wurde messbar schlechter. Lehre: messen statt raten.
2. V5 heute: Gattungsbegriffe und Personen als Knoten. Zwei kurze Sätze ergänzt, gleiche Abschnitte neu extrahiert und von Gate 2 bewerten lassen: Küche 14 → 4, Batterie 22 → 7 nicht tragende Kanten, gleiche Kosten. Das größere Modell mini war nicht besser bei 3- bis 4-fachen Kosten.
Messen vor Einschalten: Lückenprüfung (+62 % Kosten), 5 statt 3 Abschnitte (Karte zerfällt) und V4 wurden gemessen und bewusst nicht eingeschaltet.
""")


def s_tools(prs, n):
    s = new(prs)
    header(s, "Werkzeuge und Fachbegriffe im Projekt", "Kursbezug")
    tools = [("Claude", "Konzept und Bauplan"),
             ("Claude Code", "Bauen mit Unteragenten, Tests"),
             ("ChatGPT", "Vergleich ohne Quellen (Baseline)"),
             ("NotebookLM", "Vergleich: Quellen-RAG und Mindmap"),
             ("Perplexity", "Vergleich: Websuche mit Quellen"),
             ("OpenAI API", "nano und mini, Embeddings")]
    y = Inches(1.95)
    textbox(s, MX, y, Inches(5.6), Inches(0.4), [[("Werkzeuge", {"bold": True, "color": ACCENT})]], size=16)
    for i, (t, d) in enumerate(tools):
        yy = y + Inches(0.5) + i * Inches(0.62)
        box(s, MX, yy, Inches(5.6), Inches(0.52))
        textbox(s, MX + Inches(0.15), yy + Inches(0.06), Inches(1.9), Inches(0.4), [[(t, {"bold": True})]], size=15)
        textbox(s, MX + Inches(2.0), yy + Inches(0.08), Inches(3.5), Inches(0.4), [d], size=13, color=MUTED)
    textbox(s, MX, y + Inches(4.3), Inches(5.6), Inches(0.5), ["[[Dorian: Zuordnung zu den drei Kursbereichen ergänzen]]"], size=13)
    x = MX + Inches(6.1)
    textbox(s, x, y, Inches(6), Inches(0.4), [[("Fachbegriffe, wo sie im Projekt stecken", {"bold": True, "color": ACCENT})]], size=16)
    terms = [("RAG", "Modus „Textstellen suchen“"), ("Graphgestützte RAG", "Modus „Dem Netz folgen“, Pfade"),
             ("Embedding / Vektor", "Vorfilter, Vektorsuche"), ("Structured Output", "Extraktion als JSON-Schema"),
             ("Halluzination", "Zitat-Gate gegen erfundene Zitate"), ("Selection Bias", "Suche bestimmt die Karte"),
             ("Automation Bias", "Gate 2, Mensch bestätigt"), ("Kontextfenster", "Abschnitte, gedeckelter Kontext")]
    for i, (t, d) in enumerate(terms):
        yy = y + Inches(0.5) + i * Inches(0.55)
        chip(s, x, yy, t, w=Inches(2.6))
        textbox(s, x + Inches(2.75), yy + Inches(0.05), Inches(3.4), Inches(0.4), [d], size=13, color=MUTED)
    footer(s, n)
    notes(s, """
Mindestens fünf Kurstools aus drei Bereichen. [Dorian: Kursbereiche einsetzen, z. B. Text/Recherche, Entwicklung/Automatisierung, Präsentation.]
Begriffsdisziplin: „graphgestützte RAG“, nicht Microsoft GraphRAG. Kein eigenes Modell trainiert, nur Prompts, Schemas und Code. Claude Code mit Unteragenten nur beim Bauen, die App selbst ist kein Agent.
Kurz zu Claude Code: Hauptsitzung plant und prüft, Unteragenten schreiben Code und Tests. Jede Aussage eines Unteragenten wurde nachgeprüft (Beispiel: falscher API-Parameter, ein Unteragent beendete alle Python-Prozesse, daraufhin Regel).
""")


def s_limits(prs, n):
    s = new(prs)
    header(s, "Die Karte zeigt, was die Quellen hergeben", "Grenzen und Biases")
    cards = [("Selection Bias", "Die Suche bestimmt die Karte. Andere Suchbegriffe, andere Karte. Vom Modell ergänzte Namen werden im Code gestrichen, ein Rest bleibt.", WARN, WARN_SOFT),
             ("Automation Bias", "Eine saubere Karte wirkt wahrer, als sie ist. „Belegt“ heißt Zitat existiert. Deshalb Gate 2, Plaketten und Entscheidung durch den Menschen.", WARN, WARN_SOFT),
             ("Lücken der Extraktion", "Was nicht als Kante erkannt wird, findet kein Pfad. Keine Verbindung in der Karte heißt nicht keine Verbindung.", ERR, ERR_SOFT),
             ("Datenschutz", "Server in der EU (Hetzner), aber Textabschnitte gehen an die OpenAI-API (USA). Deshalb nur öffentliche Quellen.", ERR, ERR_SOFT)]
    cw = (W - 2 * MX - Inches(0.3)) / 2
    for i, (t, d, c, f) in enumerate(cards):
        row, col = divmod(i, 2)
        x = MX + col * (cw + Inches(0.3))
        y = Inches(1.95) + row * Inches(2.25)
        box(s, x, y, cw, Inches(2.0), fill=f, line=None)
        textbox(s, x + Inches(0.25), y + Inches(0.15), cw - Inches(0.5), Inches(1.8),
                [[(t, {"bold": True, "color": c, "size": 19})], d], size=15, spacing=1.15)
    footer(s, n)
    notes(s, """
Konkrete Beispiele: Tesla und EVE Energy, der Vertrag steht im Text, aber nicht als Kante. Tesla und GM: im Text über CATL verbunden, auf der Karte nicht.
Die Bewertung RAG gegen Graph macht eine KI, stichprobenartig gegengeprüft, der Richter widersprach bei Nachprüfung in etwa 18 % der Fälle.
Gate 2 urteilt nicht ganz stabil: dieselbe Kante bekam in zwei Läufen unterschiedliche Urteile.
Für vertrauliche Daten bräuchte es ein lokales oder EU-gehostetes Modell, nicht umgesetzt.
""")


def s_business(prs, n):
    s = new(prs)
    header(s, "Einsatz im Unternehmen: schneller zur prüfbaren Übersicht", "Anwendung und Einordnung")
    uses = [("Lieferantenrisiko", "Wer beliefert wen, wo teilen sich Kunden einen Zulieferer, welche Verbindung hängt an einem einzigen Dritten?"),
            ("Wettbewerbsanalyse", "Konkurrenz, Kooperationen und Technologien eines Unternehmens als Netz statt Fließtext."),
            ("Due Diligence", "Beteiligungen und Konzernstruktur mit Quelle zu jeder Verbindung.")]
    y = Inches(1.95)
    for t, d in uses:
        box(s, MX, y, Inches(6.4), Inches(1.15))
        textbox(s, MX + Inches(0.2), y + Inches(0.1), Inches(6.0), Inches(1.0), [[(t, {"bold": True, "size": 17})], d], size=13, color=MUTED)
        y += Inches(1.3)
    x = MX + Inches(6.8)
    w = W - x - MX
    textbox(s, x, Inches(1.95), w, Inches(0.4), [[("Einordnung", {"bold": True, "color": ACCENT})]], size=16)
    rows = [["Ebene", "Im Projekt"], ["Modell", "gpt-5.4-nano, gpt-5.4-mini, Embeddings"], ["Plattform", "OpenAI Responses API"],
            ["Werkzeug", "Recherchekarte (Pipeline, kein Agent)"], ["Infrastruktur", "Hetzner, Coolify, SearXNG, SQLite"]]
    table(s, x, Inches(2.4), w, rows, [Inches(1.6), w - Inches(1.6)], size=13)
    stat(s, x, Inches(4.75), (w - Inches(0.2)) / 2, Inches(1.6), "2–7 ct", "je Recherche")
    stat(s, x + (w + Inches(0.2)) / 2, Inches(4.75), (w - Inches(0.2)) / 2, Inches(1.6), "≈ 2 $", "Modellkosten der ganzen Entwicklung")
    footer(s, n)
    notes(s, """
Der Wert liegt in der Zeit bis zur ersten prüfbaren Übersicht, nicht darin, dass die Karte vollständig wäre. Voraussetzung: Ein Mensch bestätigt oder verwirft Kanten.
[Dorian: Realitätsnähe der Szenarien bewerten, ggf. eigenes Beispiel aus Beratungssicht.]
KI-Kompass und Datenschutzampel: grün, weil nur öffentliche Quellen, EU-Server gegen US-API offen benannt. [Dorian: Dimensionen des KI-Kompass aus dem Kurs einsetzen.]
Entwicklungskosten: knapp 2 USD für über 1.500 Modellaufrufe, Claude Code nicht eingerechnet. Kostenbremsen: 0,25 USD je Recherche, 0,05 USD je Frage, 5 USD gesamt.
""")


def s_end(prs, n):
    s = new(prs)
    header(s, "Was ich mitnehme", "Fazit")
    textbox(s, MX, Inches(1.95), Inches(6.2), Inches(4.4),
            [[("Antwort auf die Leitfrage", {"bold": True, "color": ACCENT})],
             "Graphgestützte Suche lohnt sich bei Verbindungen über Dritte und gemeinsame Lieferanten. Bei Einzelfakten ist sie nur Aufwand. Sie ist nur so gut wie die Extraktion.",
             [("Was ich gelernt habe", {"bold": True, "color": ACCENT})],
             "[[Dorian: 2 bis 3 Sätze zur eigenen Lernentwicklung. Leitfragen in den Notizen.]]"],
            size=17, space_after=10)
    box(s, MX + Inches(6.8), Inches(1.95), W - 2 * MX - Inches(6.8), Inches(3.0), fill=ACCENT_SOFT, line=None)
    textbox(s, MX + Inches(7.1), Inches(2.2), W - 2 * MX - Inches(7.4), Inches(4.0),
            [[("Nächste Schritte", {"bold": True, "color": ACCENT})],
             "• Bewertung durch Menschen statt durch eine KI",
             "• Fehlende Kanten gezielt nachziehen",
             "• Lokales Modell für vertrauliche Daten",
             "• Typzuordnung stabilisieren"], size=16, space_after=10)
    textbox(s, MX, Inches(6.45), W - 2 * MX, Inches(0.5), [[("Danke. Fragen?", {"bold": True, "size": 22})]])
    footer(s, n)
    notes(s, """
Leitfragen für die Lernentwicklung (aus docs/praesentation.md):
- Was konnte ich vor Projekt 1 (Make) nicht, was kann ich jetzt?
- Unterschied Make, n8n, eigener Code: wo war Claude Code schneller, wo musste ich eingreifen?
- Welcher Fehler hat mich am meisten überrascht?
- Was prüfe ich beim nächsten Mal zuerst, bevor ich einem Modell vertraue?
Wahrscheinliche Fragen: siehe docs/spickzettel.md (Warum nicht ChatGPT, Ist das ein Agent, Was kostet das, Wie sicher sind die Belege, Datenschutz).
""")


def s_backup(prs, n):
    s = new(prs)
    header(s, "Anhang: Vergleich mit anderen Werkzeugen", "Backup")
    rows = [["Kriterium", "NotebookLM", "Perplexity", "ChatGPT", "Recherchekarte"],
            ["Quelle direkt hinter jeder Aussage", "[[?]]", "[[?]]", "[[?]]", "ja, wörtliches Zitat"],
            ["Stichprobe 5 Aussagen wörtlich gefunden", "[[?]]", "[[?]]", "[[?]]", "Gate prüft jede Kante"],
            ["Fehlt-Fall ehrlich „nicht belegt“", "[[?]]", "[[?]]", "[[?]]", "ja, fester Satz"],
            ["Indirekte Verbindung mit Belegen", "[[?]]", "[[?]]", "[[?]]", "Pfade über Dritte"],
            ["Folgefrage baut auf Bestand auf", "[[?]]", "[[?]]", "[[?]]", "ja, Karte wächst"],
            ["Visualisierung", "Mindmap", "[[?]]", "[[?]]", "Beziehungskarte"]]
    table(s, MX, Inches(1.95), W - 2 * MX, rows, [Inches(3.5), Inches(2.1), Inches(2.1), Inches(2.1), Inches(2.33)], size=14, row_h=Inches(0.55))
    textbox(s, MX, Inches(6.0), W - 2 * MX, Inches(0.6),
            ["[[Dorian: Vergleich nach Anleitung in docs/praesentation.md Abschnitt 7 durchführen und eintragen]]"], size=14)
    footer(s, n)
    notes(s, "Nur zeigen, wenn danach gefragt wird oder Zeit bleibt.")


def s_backup_shots(prs, n):
    for i, (img, title, note) in enumerate([
            ("24_pipeline.png", "Anhang: Pipeline-Anzeige während einer Recherche", "Rückfall, falls die Live-Recherche hakt."),
            ("11_antwort_pfade.png", "Anhang: Antwort mit Pfaden auf der Karte", "Rückfall für Demo-Schritt 3."),
            ("17_lagebild.png", "Anhang: Lagebild der Tiefen-Recherche", "Rückfall für Demo-Schritt 4.")]):
        s = new(prs)
        header(s, title, "Backup")
        picture(s, SHOTS / img, MX, Inches(1.85), W - 2 * MX, Inches(4.9))
        footer(s, n + i)
        notes(s, note)


def main() -> None:
    prs = Presentation()
    prs.slide_width, prs.slide_height = W, H
    s_title(prs)
    builders = [s_problem, s_pipeline, s_evidence, s_network, s_demo, s_lagebild, s_result, s_prompting,
                s_tools, s_limits, s_business, s_end, s_backup]
    for i, b in enumerate(builders, start=2):
        b(prs, i)
    s_backup_shots(prs, len(builders) + 2)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    prs.save(OUT)
    print("geschrieben:", OUT, len(prs.slides), "Folien")


if __name__ == "__main__":
    main()
