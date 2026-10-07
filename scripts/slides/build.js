// Baut docs/folien/Recherchekarte.pptx (2026-10-07). Designsprache der Landingpage td-sundermeyer.de:
// Papierton, Tinte, Grün als Leitfarbe, Rostorange als Signal; Bricolage Grotesque, Source Serif 4, JetBrains Mono.
// Aufruf (im Ordner scripts/slides): npm run build
// Bilder: docs/folien/bilder (Netz aus render_net.py, Ausschnitte der Screenshots). Schriften: docs/folien/fonts.
const path = require("path");
const fs = require("fs");
const pptxgen = require("pptxgenjs");
const { applyTheme } = require("./apply_theme.js");

const ROOT = path.resolve(__dirname, "..", "..");
const IMG = (f) => path.join(ROOT, "docs", "folien", "bilder", f);
const SHOT = (f) => path.join(ROOT, "docs", "screenshots", f);
const OUT = path.join(ROOT, "docs", "folien", process.env.OUT_NAME || "Recherchekarte_v2.pptx");

// ---------- Marke ----------
const K = {
  ink: "17201C", paper: "EFEEE9", plane: "FCFCFA", deep: "064F38", green: "087A55", mint: "DDEBE4",
  signal: "C8552F", signalBright: "E0673D", rule: "CFCEC6", muted: "5B655F", faint: "8A928D", night: "121915",
  todo: "D96C00",
};
const HEAD = "Bricolage Grotesque", BODY = "Source Serif 4", MONO = "JetBrains Mono";
const THEME = {
  name: "Recherchekarte Sundermeyer", headFontFace: HEAD, bodyFontFace: BODY,
  colors: { dk1: K.ink, lt1: K.plane, dk2: K.deep, lt2: K.paper, accent1: K.green, accent2: K.signal,
            accent3: K.mint, accent4: K.muted, accent5: K.rule, accent6: K.signalBright, hlink: K.green, folHlink: K.deep },
};
const W = 13.333, H = 7.5, MX = 0.7;

function pngSize(file) {
  const b = fs.readFileSync(file);
  return { w: b.readUInt32BE(16), h: b.readUInt32BE(20) };
}
function fit(file, x, y, w, h, align = "center") {
  const s = pngSize(file), r = Math.min(w / s.w, h / s.h);
  const pw = s.w * r, ph = s.h * r;
  const px = align === "left" ? x : align === "right" ? x + w - pw : x + (w - pw) / 2;
  return { path: file, x: px, y: y + (h - ph) / 2, w: pw, h: ph };
}
const shadow = () => ({ type: "outer", blur: 14, offset: 4, angle: 90, color: K.ink, opacity: 0.16 });

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE";
pres.theme = { headFontFace: HEAD, bodyFontFace: BODY };
pres.author = "Timo Dorian Sundermeyer";
pres.title = "Recherchekarte";

// ---------- Layouts ----------
const footer = (color) => [
  { text: { text: "RECHERCHEKARTE  ·  KI-ANALYST", options: { x: MX, y: 7.0, w: 6, h: 0.25, fontFace: MONO, fontSize: 9, color, charSpacing: 1, margin: 0 } } },
];
pres.defineSlideMaster({
  title: "INHALT", background: { color: K.paper },
  objects: [
    ...footer(K.faint),
    { placeholder: { options: { name: "title", type: "title", x: MX, y: 0.9, w: W - 2 * MX, h: 0.95, fontFace: HEAD,
      fontSize: 36, bold: true, color: K.ink, valign: "top", align: "left", margin: 0 }, text: "" } },
  ],
  slideNumber: { x: W - MX - 0.6, y: 7.0, w: 0.6, h: 0.25, fontFace: MONO, fontSize: 9, color: K.faint, align: "right" },
});
pres.defineSlideMaster({ title: "DUNKEL", background: { color: K.deep }, objects: [] });
pres.defineSlideMaster({ title: "NACHT", background: { color: K.night }, objects: [] });

// ---------- Bausteine ----------
function kicker(s, num, label, dark = false) {
  s.addText([
    { text: num + "  ", options: { color: dark ? K.signalBright : K.signal } },
    { text: label.toUpperCase(), options: { color: dark ? K.mint : K.green } },
  ], { x: MX, y: 0.5, w: 8, h: 0.3, fontFace: MONO, fontSize: 11, charSpacing: 1.5, margin: 0, isTextBox: true });
}
function text(s, t, o) {
  s.addText(t, Object.assign({ fontFace: BODY, fontSize: 16, color: K.ink, margin: 0, valign: "top", isTextBox: true,
    paraSpaceAfter: 6, lineSpacingMultiple: 1.1 }, o));
}
function mono(s, t, o) {
  text(s, t, Object.assign({ fontFace: MONO, fontSize: 10, color: K.muted, charSpacing: 1 }, o));
}
function head(s, t, o) {
  text(s, t, Object.assign({ fontFace: HEAD, fontSize: 18, bold: true, lineSpacingMultiple: 1.0 }, o));
}
function hline(s, x, y, w, color = K.rule, width = 1) {
  s.addShape(pres.shapes.LINE, { x, y, w, h: 0, line: { color, width } });
}
function vline(s, x, y, h, color = K.rule) {
  s.addShape(pres.shapes.LINE, { x, y, w: 0, h, line: { color, width: 1 } });
}
const todo = (t) => ({ text: "[Dorian: " + t + "]", options: { color: K.todo, italic: true } });
const content = (title) => { const s = pres.addSlide({ masterName: "INHALT" }); s.addText(title, { placeholder: "title" }); return s; };

// ---------- 1 Titel ----------
{
  const s = pres.addSlide({ masterName: "DUNKEL" });
  const img = IMG("netz_marke_dunkel.png");
  s.addImage(Object.assign(fit(img, 5.55, 0.2, 7.6, 7.1), { altText: "Beziehungsnetz der Batterie-Lieferkette" }));
  mono(s, "ABSCHLUSSPROJEKT  ·  KI-ANALYST", { x: MX, y: 1.55, w: 6, h: 0.3, fontSize: 11, color: K.mint, charSpacing: 1.5 });
  head(s, "Recherchekarte", { x: MX, y: 1.95, w: 7.2, h: 1.2, fontSize: 58, color: K.plane });
  text(s, "Aus vielen Quellen eine belegte Karte, die versteckte Verbindungen zwischen Unternehmen zeigt.",
    { x: MX, y: 3.45, w: 5.2, h: 1.5, fontSize: 21, color: K.paper, lineSpacingMultiple: 1.2 });
  mono(s, "TIMO DORIAN SUNDERMEYER  ·  09.10.2026", { x: MX, y: 6.55, w: 6, h: 0.3, fontSize: 10, color: K.mint });
  s.addNotes(`Begrüßung. Ein Satz: Ich habe eine Recherche-App gebaut, die aus Webquellen eine Beziehungskarte zwischen Firmen baut. Jede Verbindung hängt an einem wörtlichen Zitat.
Das Netz rechts sind echte Daten aus der App: das Kernnetz der Batterie-Lieferkette, orange die meistvernetzten Firmen.`);
}

// ---------- 2 Problem ----------
{
  const s = content("KI antwortet schnell. Prüfen kann man es kaum");
  kicker(s, "01", "Problem");
  const cols = [["33 %", "der Aussagen eines Chat-Modells waren durch Quellen gedeckt"],
                ["47 %", "waren in den Quellen gar nicht auffindbar"],
                ["3 von 5", "genannten Links führten ins Leere, als ich um Quellen bat"]];
  cols.forEach(([v, l], i) => {
    const x = MX + i * 4.05;
    if (i) vline(s, x - 0.35, 2.55, 2.5);
    head(s, v, { x, y: 2.45, w: 3.6, h: 1.3, fontSize: 72, color: K.signal });
    text(s, l, { x, y: 3.9, w: 3.3, h: 1.1, fontSize: 17, color: K.ink });
  });
  mono(s, "MESSUNG: 6 FRAGEN AN EIN CHAT-MODELL OHNE RECHERCHE, AUSSAGEN GEGEN BELEGTE QUELLEN GEPRÜFT",
    { x: MX, y: 6.15, w: 11.5, h: 0.3, fontSize: 9, color: K.faint });
  s.addNotes(`Messung aus docs/baseline.md: 6 Fragen an gpt-5.4-mini ohne Recherche. 10 von 30 Aussagen gedeckt, 14 unprüfbar, 3 widersprachen. Mit der Bitte um Quellen: 3 von 5 zufällig geprüften Links tot.
Ehrlich dazu: kleine Stichprobe, eine Größenordnung, keine Statistik.
Das Problem ist nicht, dass die Antwort falsch klingt, sondern dass man nicht sieht, welche Aussage worauf beruht. Und jede Folgefrage beginnt bei null.`);
}

// ---------- 3 Leitfrage ----------
{
  const s = content("");
  kicker(s, "02", "Leitfrage");
  text(s, "Wann hilft eine graphgestützte Suche gegenüber gewöhnlicher RAG, und wann ist sie nur zusätzlicher Aufwand?",
    { x: MX, y: 1.5, w: 10.6, h: 2.6, fontSize: 38, italic: true, color: K.ink, lineSpacingMultiple: 1.15 });
  hline(s, MX, 4.75, W - 2 * MX);
  mono(s, "ROTER FADEN: KEINE AUSSAGE OHNE BELEG", { x: MX, y: 4.95, w: 8, h: 0.3, color: K.green, fontSize: 10 });
  [["PROJEKT 1  ·  MAKE", "Bewerbungsassistent"], ["PROJEKT 2  ·  N8N", "PROVENANCE"], ["PROJEKT 3  ·  PYTHON", "Recherchekarte"]]
    .forEach(([l, n], i) => {
      const x = MX + i * 4.05;
      mono(s, l, { x, y: 5.45, w: 3.6, h: 0.3, color: i === 2 ? K.signal : K.muted });
      head(s, n, { x, y: 5.8, w: 3.6, h: 0.5, fontSize: 22, color: i === 2 ? K.green : K.ink });
    });
  s.addNotes(`Leitfrage vorlesen. Sie ist die Klammer der Präsentation, die Antwort kommt auf der Ergebnisfolie.
Roter Faden: Projekt 1 (Make) und 2 (n8n, PROVENANCE) folgten schon dem Prinzip keine Aussage ohne Beleg. Hier übertrage ich es auf Recherche, diesmal als eigener Code.`);
}

// ---------- 4 Pipeline ----------
{
  const s = content("Eine feste Pipeline statt eines Agenten");
  kicker(s, "03", "Lösung");
  const st = [["Suche", "KI formuliert Anfragen, eigene Suchmaschine"], ["Seiten laden", "Haupttext extrahieren"],
              ["Abschnitte", "nur passende Abschnitte weiter"], ["Extraktion", "Beziehungen mit wörtlichem Zitat"],
              ["Zitat-Gate", "steht das Zitat wörtlich in der Quelle?"], ["Namen vereinen", "VW und Volkswagen werden ein Knoten"],
              ["Inhalt prüfen", "zweite KI: trägt das Zitat?"], ["Karte und Fragen", "Netz, Pfade, Lagebild"]];
  const x0 = 1.15, x1 = 12.2, step = (x1 - x0) / 7, ly = 3.55;
  hline(s, x0, ly, x1 - x0, K.ink, 1);
  st.forEach(([n, d], i) => {
    const cx = x0 + i * step, gate = i === 4, r = gate ? 0.17 : 0.1;
    s.addShape(pres.shapes.OVAL, { x: cx - r, y: ly - r, w: 2 * r, h: 2 * r, fill: { color: gate ? K.signal : K.green }, line: { type: "none" } });
    mono(s, String(i + 1).padStart(2, "0"), { x: cx - 0.7, y: ly - 0.62, w: 1.4, h: 0.3, align: "center", fontSize: 11, color: gate ? K.signal : K.muted });
    head(s, n, { x: cx - 0.78, y: ly + 0.35, w: 1.56, h: 0.6, fontSize: 15, align: "center" });
    text(s, d, { x: cx - 0.74, y: ly + 0.95, w: 1.48, h: 1.0, fontSize: 12, align: "center", color: K.muted });
  });
  mono(s, "REINER CODE, OHNE KI", { x: x0 + 4 * step - 1.2, y: ly - 1.05, w: 2.4, h: 0.3, align: "center", fontSize: 9, color: K.signal });
  text(s, "Kein Modell wählt Werkzeuge. Das macht die Recherche günstiger, wiederholbar und prüfbar.",
    { x: MX, y: 6.05, w: 11, h: 0.5, fontSize: 16, italic: true, color: K.muted });
  s.addNotes(`Einmal von links nach rechts durch. Station 5 in Orange ist reiner Code: Das Zitat-Gate ist eine Funktion ohne KI, mit Tests. Die KI darf also nichts erfinden, was nicht wörtlich in der Quelle steht.
Namen vereinen arbeitet mit Regeln, einem kleinen Modell und einem Schutz im Code. Inhalt prüfen ist Gate 2, eine zweite KI.
Kein Agent, sondern Pipeline. Kosten: 2 bis 7 Cent je Recherche. Dieselben Stationen sieht das Publikum gleich live in der App.`);
}

// ---------- 5 Zitat ----------
{
  const s = pres.addSlide({ masterName: "NACHT" });
  kicker(s, "04", "Beleg", true);
  head(s, "Jede Verbindung hängt an einem wörtlichen Zitat", { x: MX, y: 0.9, w: 11.5, h: 0.7, fontSize: 28, color: K.mint });
  const q = { fontFace: BODY, italic: true, color: K.paper };
  const hi = { fontFace: BODY, italic: false, bold: true, color: K.signalBright };
  s.addText([
    { text: "„The newly launched new-generation models of ", options: q }, { text: "BMW", options: hi },
    { text: ", their sixth-generation cells are defined by ", options: q }, { text: "BMW", options: hi },
    { text: ", and ", options: q }, { text: "CATL", options: hi },
    { text: ", EVE Energy and other manufacturers are responsible for supply.“", options: q },
  ], { x: MX, y: 2.0, w: 11.4, h: 2.9, fontSize: 32, margin: 0, valign: "top", lineSpacingMultiple: 1.2, isTextBox: true });
  mono(s, "EU.36KR.COM  ·  ABSCHNITT A551  ·  KANTE: CATL LIEFERT AN BMW  ·  WÖRTLICH BELEGT IN 5 QUELLEN",
    { x: MX, y: 5.15, w: 11.5, h: 0.3, fontSize: 10, color: K.faint });
  hline(s, MX, 5.75, W - 2 * MX, "3A4540");
  mono(s, "GATE 1", { x: MX, y: 6.0, w: 1.5, h: 0.3, color: K.signalBright, fontSize: 10 });
  text(s, "Der Code prüft ohne KI: Steht das Zitat wörtlich in der Quelle, und kommen beide Firmen darin vor? Sonst gilt die Kante nicht als belegt.",
    { x: 2.2, y: 5.95, w: 10.4, h: 0.8, fontSize: 16, color: K.paper });
  s.addNotes(`Das ist eine echte Kante aus der Demo: CATL liefert an BMW, mit Quelle und Abschnitt. Die Namen sind in der App genauso markiert.
Gate 1 schließt Zitationshalluzination aus: Ein erfundenes Zitat kommt nicht durch.
In der App springt „Quelle öffnen“ direkt zu dieser Stelle auf der Originalseite und markiert sie.`);
}

// ---------- 6 Zwei Prüfungen ----------
{
  const s = content("Belegt heißt nicht wahr. Eine zweite KI prüft");
  kicker(s, "05", "Prüfung");
  s.addShape(pres.shapes.RECTANGLE, { x: 7.25, y: 1.95, w: W - 7.25, h: H - 1.95, fill: { color: K.mint }, line: { type: "none" } });
  const a = fit(IMG("beleg_kante.png"), 7.75, 2.35, 2.45, 4.6), b = fit(IMG("beleg_gate2.png"), 10.4, 2.35, 2.45, 4.6);
  s.addImage(Object.assign(a, { shadow: shadow(), altText: "Beleg CATL liefert an BMW, Inhalt trägt" }));
  s.addImage(Object.assign(b, { shadow: shadow(), altText: "Beleg Mercedes-Benz an ProLogium, trägt teilweise" }));
  head(s, "14 von 15", { x: MX, y: 2.3, w: 6, h: 1.0, fontSize: 60, color: K.signal });
  text(s, "schlechten Kanten erkannt", { x: MX, y: 3.35, w: 6, h: 0.5, fontSize: 18 });
  head(s, "0 von 14", { x: MX, y: 4.1, w: 6, h: 1.0, fontSize: 60, color: K.green });
  text(s, "guten Kanten fälschlich verworfen", { x: MX, y: 5.15, w: 6, h: 0.5, fontSize: 18 });
  mono(s, "GATE 2  ·  GPT-5.4-NANO  ·  GEMESSEN GEGEN EINEN KI-RICHTER\n2 BIS 3 CENT JE UNTERSUCHUNG",
    { x: MX, y: 6.05, w: 6.2, h: 0.6, fontSize: 9, color: K.faint });
  s.addNotes(`Die erste Qualitätsprobe zeigte: „wörtlich belegt“ war nur bei 64 % auch inhaltlich getragen. Typische Fehler: Konjunktiv als Tatsache, „entwickelt“ gelesen als „produziert“, vertauschte Richtung.
Deshalb Gate 2. Links im Bild: CATL liefert an BMW, Inhalt trägt. Rechts: Mercedes-Benz an ProLogium, nur teilweise, mit Grund.
Fachbegriff Automation Bias: Eine saubere Karte wirkt wahrer, als sie ist. Am Ende entscheidet der Mensch (Bestätigen, Verwerfen).`);
}

// ---------- 7 Netz ----------
{
  const s = content("Aus Inseln wird ein Netz");
  kicker(s, "06", "Karte");
  s.addImage(Object.assign(fit(IMG("netz_marke_hell.png"), 5.3, 1.25, 7.9, 6.1), { altText: "Kernnetz der Tiefen-Recherche" }));
  head(s, "212", { x: MX, y: 2.15, w: 4.5, h: 1.2, fontSize: 80, color: K.ink });
  text(s, "Verbindungen nach drei Rechercherunden, 14 Cent", { x: MX, y: 3.45, w: 4.2, h: 0.8, fontSize: 17 });
  head(s, "95 %", { x: MX, y: 4.3, w: 4.5, h: 1.2, fontSize: 80, color: K.green });
  text(s, "der Firmen hängen in einem einzigen Netz", { x: MX, y: 5.6, w: 4.2, h: 0.8, fontSize: 17 });
  s.addNotes(`Beim ersten Live-Test zerfiel die Karte in kleine Inseln, weil dieselbe Firma unter mehreren Namen auftauchte (VW, Volkswagen, Volkswagen-Konzern). Ohne Zusammenführung gibt es keine Pfade.
Lösung: Regeln, dann ein kleines Modell, dann ein Schutz im Code, weil der Prompt allein in 2 von 10 Läufen falsch zusammenführte.
Tiefe Recherche: Nach dem ersten Lauf sucht die App automatisch bei den zentralen Firmen weiter. 212 Kanten, 94,8 % im größten Netz, 13,7 Cent.
Ehrlich: Die Zusammenführung allein bewegte die Vernetzung wenig (72,7 auf 75,7 %), den Sprung bringen die Erweiterungsrunden.`);
}

// ---------- 8 Demo ----------
{
  const s = pres.addSlide({ masterName: "DUNKEL" });
  s.addImage(Object.assign(fit(IMG("netz_marke_dunkel.png"), 6.2, 0.2, 7.6, 7.1), { transparency: 55, altText: "Netz im Hintergrund" }));
  head(s, "Live-Demo", { x: MX, y: 1.7, w: 7, h: 1.3, fontSize: 72, color: K.plane });
  const steps = ["Recherche starten, Pipeline erklären", "Beleg mit Zitat, Quelle öffnen", "Frage im Vergleich: RAG gegen Graph", "Lagebild mit Belegen"];
  steps.forEach((t, i) => {
    s.addText([{ text: String(i + 1).padStart(2, "0") + "   ", options: { fontFace: MONO, color: K.signalBright, fontSize: 14 } },
               { text: t, options: { fontFace: BODY, color: K.paper, fontSize: 21 } }],
      { x: MX, y: 3.4 + i * 0.62, w: 7.5, h: 0.5, margin: 0, valign: "middle", isTextBox: true });
  });
  mono(s, "RECHERCHE.TD-SUNDERMEYER.DE", { x: MX, y: 6.6, w: 6, h: 0.3, fontSize: 10, color: K.mint });
  s.addNotes(`Drehbuch: docs/spickzettel.md. Vorher: Präsentationsmodus an (Taste P), Demo geöffnet, Strg+F5.
1. Neue Recherche mit der Batterie-Frage starten. Während sie läuft, an der Pipeline-Anzeige entlang erzählen. Nicht warten, dann die fertige Demo öffnen.
2. Kante CATL → BMW: Zitat, Quelle öffnen (Stelle wird auf der Originalseite markiert).
3. Fragen, Modus Vergleich: „Wie hängen BMW und Volkswagen zusammen?“ RAG: keine direkte Beziehung. Graph: Pfade über CATL und Samsung SDI.
4. Lagebild öffnen, bei Kernaussage 1 „Belege zeigen“. Optional: Zeitraffer.
Wenn etwas hakt: Reservefolien am Ende oder lokal starten (Spickzettel).`);
}

// ---------- 9 Lagebild ----------
{
  const s = content("Vom Netz zum Lagebild");
  kicker(s, "07", "Für die Beratung");
  s.addImage(Object.assign(fit(IMG("lagebild.png"), MX, 1.95, 7.5, 4.75, "left"), { shadow: shadow(), altText: "Lagebild mit hervorgehobenen Belegen" }));
  const pts = [["Antwort zuerst", "Die Überschrift beantwortet die Frage direkt."],
               ["Belege per Klick", "Jede Kernaussage hebt ihre Kanten auf der Karte hervor."],
               ["Belegpflicht im Code", "Aussagen ohne passende geprüfte Kante werden verworfen."]];
  pts.forEach(([h, t], i) => {
    const y = 2.05 + i * 1.45;
    mono(s, String(i + 1).padStart(2, "0"), { x: 8.75, y, w: 0.6, h: 0.3, color: K.signal, fontSize: 11 });
    head(s, h, { x: 9.35, y: y - 0.05, w: 3.3, h: 0.45, fontSize: 18 });
    text(s, t, { x: 9.35, y: y + 0.42, w: 3.3, h: 0.9, fontSize: 14, color: K.muted });
  });
  mono(s, "CA. 1 CENT JE LAGEBILD", { x: 9.35, y: 6.35, w: 3.3, h: 0.3, fontSize: 9, color: K.faint });
  s.addNotes(`Der Schritt von der Karte zur Entscheidungsvorlage, wie man sie in einer Beratung braucht.
Prinzip wie beim Gate: Das Modell formuliert, der Code prüft. Eine Aussage zählt nur mit Verweis auf eine geprüfte Kante, deren Firmen im Satz vorkommen.
Beispiel Tiefen-Demo: Tesla hat die breiteste Lieferbasis, Samsung SDI verbindet BMW, Mercedes-Benz und Volkswagen. Lücke: keine Beteiligung von Tesla an einem Zellhersteller in den Quellen gefunden.`);
}

// ---------- 10 Ergebnis ----------
{
  const s = content("Der Graph findet Umwege, die RAG übersieht");
  kicker(s, "08", "Ergebnis zur Leitfrage");
  const N = { BMW: [1.9, 4.0], VW: [6.1, 4.0], CATL: [4.0, 2.55], SDI: [4.0, 5.45] };
  const r = 0.2;
  const edge = (a, b, color = K.ink) => {
    let [x1, y1] = N[a], [x2, y2] = N[b];
    const L = Math.hypot(x2 - x1, y2 - y1), ux = (x2 - x1) / L, uy = (y2 - y1) / L, cut = r + 0.06;
    x1 += ux * cut; y1 += uy * cut; x2 -= ux * cut; y2 -= uy * cut;
    s.addShape(pres.shapes.LINE, { x: Math.min(x1, x2), y: Math.min(y1, y2), w: Math.abs(x2 - x1), h: Math.abs(y2 - y1),
      flipH: (x2 < x1) !== (y2 < y1), line: { color, width: 1.75, endArrowType: "triangle" } });
  };
  // Pfeile vom Lieferanten zum Kunden (liefert an)
  [["CATL", "BMW"], ["CATL", "VW"], ["SDI", "BMW"], ["SDI", "VW"]].forEach(([a, b]) => edge(a, b));
  s.addShape(pres.shapes.LINE, { x: N.BMW[0] + 0.32, y: 4.0, w: N.VW[0] - N.BMW[0] - 0.64, h: 0, line: { color: K.faint, width: 1.25, dashType: "dash" } });
  mono(s, "KEINE DIREKTE KANTE", { x: 2.75, y: 4.1, w: 2.5, h: 0.3, align: "center", fontSize: 9, color: K.faint });
  const node = (k, label, color, lx, ly, align = "left") => {
    const [x, y] = N[k];
    s.addShape(pres.shapes.OVAL, { x: x - r, y: y - r, w: 2 * r, h: 2 * r, fill: { color }, line: { color: K.paper, width: 2 } });
    head(s, label, { x: lx, y: ly, w: 2.2, h: 0.4, fontSize: 17, align });
  };
  node("BMW", "BMW", K.green, MX, 3.8, "left");
  node("VW", "Volkswagen", K.green, 6.4, 3.8, "left");
  node("CATL", "CATL", K.signal, 4.3, 2.35);
  node("SDI", "Samsung SDI", K.signal, 4.3, 5.25);
  mono(s, "RAG", { x: 8.3, y: 2.25, w: 2, h: 0.3, color: K.muted, fontSize: 10 });
  text(s, "„Keine direkte Beziehung.“", { x: 8.3, y: 2.55, w: 4.4, h: 0.5, fontSize: 20, italic: true, color: K.muted });
  mono(s, "GRAPH", { x: 8.3, y: 3.3, w: 2, h: 0.3, color: K.green, fontSize: 10 });
  text(s, "Zwei belegte Umwege über CATL und Samsung SDI.", { x: 8.3, y: 3.6, w: 4.4, h: 0.8, fontSize: 20 });
  hline(s, 8.3, 4.65, 4.35);
  head(s, "4 · 2 · 0", { x: 8.3, y: 4.8, w: 2.1, h: 0.55, fontSize: 26, color: K.green });
  head(s, "3 · 2 · 1", { x: 10.5, y: 4.8, w: 2.1, h: 0.55, fontSize: 26, color: K.muted });
  mono(s, "GRAPH  ·  RAG: KORREKT, TEILWEISE, FALSCH (6 FRAGEN, KI-BEWERTUNG)", { x: 8.3, y: 5.4, w: 4.4, h: 0.5, fontSize: 8, color: K.faint });
  text(s, "Lohnt sich bei Verbindungen über Dritte. Bei Einzelfakten gleich gut, nur teurer (0,81 statt 0,51 Cent je Frage).",
    { x: MX, y: 6.15, w: 11.9, h: 0.5, fontSize: 16, italic: true, color: K.ink });
  s.addNotes(`Das ist die Antwort auf die Leitfrage.
Stärke: Wo RAG „keine direkte Beziehung“ sagt, zeigt der Graph belegte Umwege. In der zweiten Auswertung hat RAG bei BMW und Tesla die Verbindung sogar verneint und einen Beleg zitiert, der den Satz nicht enthält.
Schwäche: Bei Einzelfakten gleich gut, aber teurer und mit viermal so viel Kontext. Was die Extraktion nicht als Kante erkennt, findet kein Pfad (Tesla und EVE Energy).
Zahlen: V2 (6 Fragen) Graph 4/2/0, RAG 3/2/1. V3: Graph 3/2/1, RAG 2/3/1. Gut gestützter Hinweis, kein Beweis.
[Dorian: ggf. eine Zeile aus deinem Vergleich mit NotebookLM, Perplexity, ChatGPT.]`);
}

// ---------- 11 Prompting ----------
{
  const s = content("Jede Prompt-Änderung gemessen, nicht geraten");
  kicker(s, "09", "Prompting");
  const ms = [["V2", "Aufzählungen sind keine Beziehung", "7 auf 0", "Aufzählungskanten", K.green],
              ["V3", "Zeitbezug heißt: besteht noch", "2 von 2", "Testfälle korrekt", K.green],
              ["V4", "Mehr Regeln gegen Spekulation", "30 %", "statt 64 % getragen. Verworfen", K.signal],
              ["V5", "Nur Eigennamen als Knoten", "22 auf 7", "nicht tragende Kanten", K.green]];
  const x0 = MX, cw = (W - 2 * MX) / 4;
  hline(s, x0, 2.55, W - 2 * MX, K.ink, 1);
  ms.forEach(([v, h, m, l, c], i) => {
    const x = x0 + i * cw;
    s.addShape(pres.shapes.OVAL, { x: x - 0.07, y: 2.48, w: 0.14, h: 0.14, fill: { color: c }, line: { type: "none" } });
    mono(s, "EXTRAKTION " + v, { x, y: 2.05, w: cw - 0.3, h: 0.3, fontSize: 10, color: c });
    head(s, h, { x, y: 2.85, w: cw - 0.35, h: 0.8, fontSize: 17 });
    head(s, m, { x, y: 3.75, w: cw - 0.3, h: 0.8, fontSize: 40, color: c });
    text(s, l, { x, y: 4.6, w: cw - 0.35, h: 0.7, fontSize: 14, color: K.muted });
  });
  text(s, [{ text: "Über 20 Versionen in fünf Prompt-Familien. ", options: { bold: true } },
           { text: "Mehr Regeltext macht kleine Modelle nicht besser. Was ein Prompt nicht stabil hält, gehört in den Code." }],
    { x: MX, y: 5.85, w: 11.9, h: 0.8, fontSize: 16, color: K.ink });
  s.addNotes(`Familien: Extraktion, Suche, Antwort, Zusammenführung, Prüfung, dazu das Lagebild. Hier nur die Extraktion als Beispiel.
V4 war gut gemeint, mehr Regeln gegen Spekulation, und wurde messbar schlechter. Lehre: messen statt raten.
V5 diese Woche: Gattungsbegriffe und Personen als Knoten („Nobilia nutzt Gabelstapler“). Zwei kurze Sätze ergänzt, gleiche Abschnitte neu extrahiert, von Gate 2 bewerten lassen: Batterie 22 auf 7, Küche 14 auf 4 nicht tragende Kanten, gleiche Kosten. Das größere Modell war nicht besser bei drei- bis vierfachen Kosten.
Weitere Beispiele: Suche S-V1 auf S-V2 (Kamerasensoren 6 auf 50 Kanten), Antwort A-V4 bis A-V5 (Pfade als Kette, Kurzantwort zuerst). Alles in docs/prompts.md.`);
}

// ---------- 12 Werkzeuge und Begriffe ----------
{
  const s = content("Werkzeuge und Fachbegriffe");
  kicker(s, "10", "Kursbezug");
  mono(s, "WERKZEUGE", { x: MX, y: 2.0, w: 4, h: 0.3, color: K.green });
  const tools = [["Claude", "Konzept und Bauplan"], ["Claude Code", "Bauen mit Unteragenten, Tests"], ["ChatGPT", "Vergleich ohne Quellen"],
                 ["NotebookLM", "Vergleich: Quellen-RAG, Mindmap"], ["Perplexity", "Vergleich: Websuche mit Quellen"], ["OpenAI API", "nano, mini, Embeddings"]];
  tools.forEach(([n, d], i) => {
    const y = 2.4 + i * 0.55;
    hline(s, MX, y, 5.5);
    head(s, n, { x: MX, y: y + 0.11, w: 2.1, h: 0.4, fontSize: 15 });
    text(s, d, { x: 2.85, y: y + 0.12, w: 3.35, h: 0.4, fontSize: 13, color: K.muted });
  });
  hline(s, MX, 2.4 + 6 * 0.55, 5.5);
  text(s, [todo("Zuordnung zu den drei Kursbereichen")], { x: MX, y: 5.95, w: 5.5, h: 0.4, fontSize: 13 });
  mono(s, "FACHBEGRIFFE, WO SIE IM PROJEKT STECKEN", { x: 7.0, y: 2.0, w: 5.6, h: 0.3, color: K.green });
  const terms = [["RAG", "Modus „Textstellen suchen“"], ["Graphgestützte RAG", "Modus „Dem Netz folgen“, Pfade"],
                 ["Embedding", "Vorfilter, Vektorsuche"], ["Structured Output", "Extraktion als JSON-Schema"],
                 ["Halluzination", "Zitat-Gate gegen erfundene Zitate"], ["Selection Bias", "die Suche bestimmt die Karte"],
                 ["Automation Bias", "Gate 2, Mensch bestätigt"]];
  terms.forEach(([n, d], i) => {
    const y = 2.4 + i * 0.5;
    hline(s, 7.0, y, 5.63);
    mono(s, n.toUpperCase(), { x: 7.0, y: y + 0.13, w: 2.55, h: 0.3, fontSize: 10, color: K.ink, charSpacing: 1 });
    text(s, d, { x: 9.6, y: y + 0.1, w: 3.05, h: 0.38, fontSize: 13, color: K.muted });
  });
  hline(s, 7.0, 2.4 + 7 * 0.5, 5.63);
  s.addNotes(`Mindestens fünf Kurstools aus drei Bereichen. [Dorian: Kursbereiche einsetzen.]
Begriffsdisziplin: „graphgestützte RAG“, nicht Microsoft GraphRAG. Kein eigenes Modell trainiert, nur Prompts, Schemas und Code. Claude Code mit Unteragenten nur beim Bauen, die App selbst ist kein Agent.
Zu Claude Code: Hauptsitzung plant und prüft, Unteragenten schreiben Code und Tests. Jede Aussage eines Unteragenten wurde nachgeprüft (Beispiel: falscher API-Parameter; ein Unteragent beendete alle Python-Prozesse, daraufhin Regel).`);
}

// ---------- 13 Grenzen ----------
{
  const s = content("Die Karte zeigt, was die Quellen hergeben");
  kicker(s, "11", "Grenzen und Biases");
  const g = [["Selection Bias", "Die Suche bestimmt die Karte. Andere Suchbegriffe, andere Karte."],
             ["Automation Bias", "Eine saubere Karte wirkt wahrer, als sie ist. Deshalb Gate 2 und Entscheidung durch den Menschen."],
             ["Lücken der Extraktion", "Was nicht als Kante erkannt wird, findet kein Pfad. Keine Verbindung auf der Karte heißt nicht keine Verbindung."],
             ["Datenschutz", "Server in der EU, aber Textabschnitte gehen an die OpenAI-API in den USA. Deshalb nur öffentliche Quellen."]];
  g.forEach(([h, t], i) => {
    const x = MX + (i % 2) * 6.25, y = 2.05 + Math.floor(i / 2) * 2.2;
    hline(s, x, y, 5.65, K.ink, 1);
    mono(s, String(i + 1).padStart(2, "0"), { x, y: y + 0.25, w: 0.6, h: 0.3, color: K.signal, fontSize: 11 });
    head(s, h, { x: x + 0.65, y: y + 0.2, w: 4.9, h: 0.45, fontSize: 20 });
    text(s, t, { x: x + 0.65, y: y + 0.75, w: 4.9, h: 1.2, fontSize: 15, color: K.muted });
  });
  s.addNotes(`Konkrete Beispiele: Tesla und EVE Energy, der Vertrag steht im Text, aber nicht als Kante. Tesla und GM: im Text über CATL verbunden, auf der Karte nicht.
Die Bewertung RAG gegen Graph macht eine KI, stichprobenartig gegengeprüft (der Richter widersprach bei Nachprüfung in etwa 18 % der Fälle).
Gate 2 urteilt nicht ganz stabil: dieselbe Kante bekam in zwei Läufen unterschiedliche Urteile.
Für vertrauliche Daten bräuchte es ein lokales oder EU-gehostetes Modell, nicht umgesetzt.`);
}

// ---------- 14 Anwendung ----------
{
  const s = content("Schneller zur prüfbaren Übersicht");
  kicker(s, "12", "Anwendung und Einordnung");
  const u = [["Lieferantenrisiko", "Wer beliefert wen, welche Verbindung hängt an einem einzigen Dritten?"],
             ["Wettbewerbsanalyse", "Konkurrenz, Kooperationen und Technologien als Netz statt Fließtext."],
             ["Due Diligence", "Beteiligungen und Konzernstruktur mit Quelle zu jeder Verbindung."]];
  const cw = (W - 2 * MX) / 3;
  u.forEach(([h, t], i) => {
    const x = MX + i * cw;
    hline(s, x, 2.05, cw - 0.4, K.ink, 1);
    mono(s, String(i + 1).padStart(2, "0"), { x, y: 2.3, w: 0.6, h: 0.3, color: K.signal, fontSize: 11 });
    head(s, h, { x, y: 2.7, w: cw - 0.5, h: 0.45, fontSize: 20 });
    text(s, t, { x, y: 3.25, w: cw - 0.6, h: 1.1, fontSize: 15, color: K.muted });
  });
  s.addShape(pres.shapes.RECTANGLE, { x: 0, y: 4.75, w: W, h: 1.95, fill: { color: K.mint }, line: { type: "none" } });
  const st = [["2 bis 7 Cent", "je Recherche"], ["≈ 2 $", "Modellkosten der ganzen Entwicklung"], ["Pipeline", "Modell, Plattform, Werkzeug, Infrastruktur, kein Agent"]];
  st.forEach(([v, l], i) => {
    const x = MX + i * cw;
    head(s, v, { x, y: 5.0, w: cw - 0.4, h: 0.75, fontSize: 36, color: K.deep });
    text(s, l, { x, y: 5.8, w: cw - 0.6, h: 0.7, fontSize: 14, color: K.ink });
  });
  s.addNotes(`Der Wert liegt in der Zeit bis zur ersten prüfbaren Übersicht, nicht darin, dass die Karte vollständig wäre. Voraussetzung: Ein Mensch bestätigt oder verwirft Kanten.
[Dorian: Realitätsnähe der Szenarien bewerten, ggf. eigenes Beispiel aus Beratungssicht.]
Fünf Ebenen: Modell (gpt-5.4-nano, -mini, Embeddings), Plattform (OpenAI Responses API), Werkzeug (Recherchekarte), Infrastruktur (Hetzner, Coolify, SearXNG, SQLite). Ausdrücklich kein Agent.
Datenschutzampel grün, weil nur öffentliche Quellen. [Dorian: KI-Kompass aus dem Kurs einsetzen.]
Kosten: knapp 2 USD für über 1.500 Modellaufrufe, Claude Code nicht eingerechnet. Bremsen: 0,25 USD je Recherche, 0,05 USD je Frage, 5 USD gesamt.`);
}

// ---------- 15 Fazit ----------
{
  const s = pres.addSlide({ masterName: "DUNKEL" });
  kicker(s, "13", "Fazit", true);
  head(s, "Was ich mitnehme", { x: MX, y: 0.9, w: 11, h: 0.9, fontSize: 40, color: K.plane });
  mono(s, "ANTWORT AUF DIE LEITFRAGE", { x: MX, y: 2.2, w: 6, h: 0.3, color: K.mint });
  text(s, "Graphgestützte Suche lohnt sich bei Verbindungen über Dritte und gemeinsame Lieferanten. Bei Einzelfakten ist sie nur Aufwand. Sie ist nur so gut wie die Extraktion.",
    { x: MX, y: 2.6, w: 6.6, h: 1.6, fontSize: 18, color: K.paper, lineSpacingMultiple: 1.2 });
  mono(s, "WAS ICH GELERNT HABE", { x: MX, y: 4.4, w: 6, h: 0.3, color: K.mint });
  text(s, [{ text: "[Dorian: 2 bis 3 Sätze zur eigenen Lernentwicklung, Leitfragen in den Notizen]", options: { color: K.signalBright, italic: true } }],
    { x: MX, y: 4.8, w: 6.6, h: 1.0, fontSize: 18 });
  mono(s, "NÄCHSTE SCHRITTE", { x: 8.3, y: 2.2, w: 4.3, h: 0.3, color: K.mint });
  ["Bewertung durch Menschen statt durch eine KI", "Fehlende Kanten gezielt nachziehen", "Lokales Modell für vertrauliche Daten"]
    .forEach((t, i) => {
      mono(s, String(i + 1).padStart(2, "0"), { x: 8.3, y: 2.68 + i * 0.85, w: 0.5, h: 0.3, color: K.signalBright, fontSize: 11 });
      text(s, t, { x: 8.85, y: 2.62 + i * 0.85, w: 3.8, h: 0.75, fontSize: 16, color: K.paper });
    });
  head(s, "Danke. Fragen?", { x: MX, y: 6.15, w: 8, h: 0.7, fontSize: 30, color: K.plane });
  s.addNotes(`Leitfragen für die Lernentwicklung:
- Was konnte ich vor Projekt 1 (Make) nicht, was kann ich jetzt?
- Unterschied Make, n8n, eigener Code: wo war Claude Code schneller, wo musste ich eingreifen?
- Welcher Fehler hat mich am meisten überrascht?
- Was prüfe ich beim nächsten Mal zuerst, bevor ich einem Modell vertraue?
Wahrscheinliche Fragen: siehe docs/spickzettel.md.`);
}

// ---------- Reserve ----------
{
  const s = content("Vergleich mit anderen Werkzeugen");
  kicker(s, "R1", "Reserve");
  const q = { text: "[?]", options: { color: K.todo, italic: true } };
  const hdr = (t) => ({ text: t.toUpperCase(), options: { fontFace: MONO, fontSize: 10, color: K.green, charSpacing: 2, bold: false } });
  const rows = [
    ["Kriterium", "NotebookLM", "Perplexity", "ChatGPT", "Recherchekarte"].map(hdr),
    ["Quelle direkt hinter jeder Aussage", q, q, q, "ja, wörtliches Zitat"],
    ["Stichprobe: Aussage wörtlich gefunden", q, q, q, "Gate prüft jede Kante"],
    ["Fehlt-Fall ehrlich „nicht belegt“", q, q, q, "ja"],
    ["Indirekte Verbindung mit Belegen", q, q, q, "Pfade über Dritte"],
    ["Folgefrage baut auf Bestand auf", q, q, q, "ja, Karte wächst"],
  ].map((r, i) => r.map((c) => {
    const cell = typeof c === "string" ? { text: c, options: {} } : { text: c.text, options: Object.assign({}, c.options) };
    cell.options.border = [{ type: "none" }, { type: "none" }, { pt: 0.75, color: i === 0 ? K.ink : K.rule }, { type: "none" }];
    return cell;
  }));
  s.addTable(rows, { x: MX, y: 2.0, w: W - 2 * MX, colW: [3.9, 2.0, 2.0, 2.0, 2.03], fontFace: BODY, fontSize: 14,
    color: K.ink, rowH: 0.55, valign: "middle", margin: [0, 0.1, 0, 0] });
  text(s, [todo("Vergleich nach Anleitung in docs/praesentation.md, Abschnitt 7, durchführen und eintragen")],
    { x: MX, y: 5.8, w: 11, h: 0.4, fontSize: 14 });
  s.addNotes("Nur zeigen, wenn danach gefragt wird oder Zeit bleibt.");
}
[["pipeline.png", "Pipeline-Anzeige während einer Recherche", "Rückfall, falls die Live-Recherche hakt."],
 [SHOT("11_antwort_pfade.png"), "Antwort mit Pfaden auf der Karte", "Rückfall für Demo-Schritt 3."],
 [SHOT("17_lagebild.png"), "Lagebild der Tiefen-Recherche", "Rückfall für Demo-Schritt 4."]].forEach(([f, t, n], i) => {
  const s = content(t);
  kicker(s, "R" + (i + 2), "Reserve");
  s.addImage(Object.assign(fit(f.includes(path.sep) ? f : IMG(f), MX, 2.0, W - 2 * MX, 4.7), { shadow: shadow(), altText: t }));
  s.addNotes(n);
});

(async () => {
  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  console.log("geschrieben:", OUT);
})();
