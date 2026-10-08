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
const OUT = path.join(ROOT, "docs", "folien", process.env.OUT_NAME || "Recherchekarte_v3.pptx");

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
  s.addNotes(`ZEIT 0:30  ·  BIS 0:30
• Name, Projekt: Recherchekarte
• Ein Satz: aus Webquellen eine Beziehungskarte, jede Verbindung mit Zitat
• Bild = echte Daten: Batterie-Lieferkette`);
}

// ---------- 2 Problem ----------
{
  const s = content("KI antwortet schnell. Prüfen kann man es kaum");
  kicker(s, "01", "Problem");
  const cols = [["33 %", "der 30 Aussagen ließen sich mit Quellen belegen"],
                ["47 %", "waren in den Quellen nicht zu finden"],
                ["3 von 5", "zufällig geprüften Links führten ins Leere"]];
  cols.forEach(([v, l], i) => {
    const x = MX + i * 4.05;
    if (i) vline(s, x - 0.35, 2.3, 2.3);
    head(s, v, { x, y: 2.2, w: 3.6, h: 1.3, fontSize: 72, color: K.signal });
    text(s, l, { x, y: 3.6, w: 3.3, h: 0.9, fontSize: 17, color: K.ink });
  });
  hline(s, MX, 5.0, W - 2 * MX);
  mono(s, "SO GEMESSEN", { x: MX, y: 5.2, w: 3, h: 0.3, color: K.green, fontSize: 10 });
  [["6 Fragen an ein Sprachmodell, ohne Recherche, wie im normalen Chat"],
   ["30 Aussagen gegen die belegten Quellen meiner Karte geprüft"],
   ["um Links gebeten: 16 genannt, 5 zufällig aufgerufen"]].forEach(([t], i) => {
    const x = MX + i * 4.05;
    mono(s, String(i + 1).padStart(2, "0"), { x, y: 5.62, w: 0.5, h: 0.3, color: K.signal, fontSize: 11 });
    text(s, t, { x: x + 0.5, y: 5.57, w: 3.2, h: 0.8, fontSize: 14, color: K.muted });
  });
  s.addNotes(`ZEIT 1:00  ·  BIS 1:30
• Selbst gemessen: 6 Fragen an ein Sprachmodell ohne Recherche
• Antworten in 30 Aussagen zerlegt, gegen meine belegten Quellen geprüft
• Nur 1/3 belegbar, fast die Hälfte nicht zu finden
• Um Links gebeten: 3 von 5 geprüften führten ins Leere
• Kern: Man sieht nicht, worauf eine Aussage beruht
• Falls gefragt: „nicht zu finden“ heißt nicht falsch, sondern nicht prüfbar
• Falls gefragt: mit Websuche wird es besser (siehe Vergleich)`);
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
  s.addNotes(`ZEIT 0:30  ·  BIS 2:00
• Leitfrage vorlesen
• Antwort kommt bei „Ergebnis“
• Roter Faden: Make, n8n, jetzt eigener Code`);
}

// ---------- 3b Die App ----------
{
  const s = content("Frage rein, belegte Karte raus");
  kicker(s, "03", "Die App");
  s.addShape(pres.shapes.RECTANGLE, { x: 0, y: 1.95, w: W, h: H - 1.95, fill: { color: K.mint }, line: { type: "none" } });
  s.addImage(Object.assign(fit(SHOT("25_praesentationsmodus.png"), 1.0, 2.2, W - 2.0, 4.85), { shadow: shadow(), altText: "Die Recherchekarte mit dem Batterie-Netz" }));
  s.addNotes(`ZEIT 0:30  ·  BIS 2:30
• So sieht das Ergebnis aus
• Links Untersuchungen, Mitte Karte, rechts Belege
• Frage: Wer beliefert VW, BMW, Mercedes, Tesla?`);
}

// ---------- 4 Pipeline ----------
{
  const s = content("Eine feste Pipeline statt eines Agenten");
  kicker(s, "04", "Lösung");
  s.addImage(Object.assign(fit(IMG("pipeline_stationen.png"), MX, 1.95, 8.0, 4.8, "left"), { shadow: shadow(), altText: "Pipeline-Anzeige der App während einer Recherche" }));
  const pts = [["8", "feste Schritte von der Frage zur Karte", K.ink], ["1", "Schritt ist reiner Code: das Zitat-Gate", K.signal], ["0", "Werkzeugwahl durch ein Modell", K.green]];
  pts.forEach(([v, t, c], i) => {
    const y = 1.95 + i * 1.6;
    head(s, v, { x: 9.3, y, w: 3.3, h: 0.85, fontSize: 54, color: c });
    text(s, t, { x: 9.3, y: y + 0.85, w: 3.3, h: 0.6, fontSize: 15, color: K.muted });
  });
  s.addNotes(`ZEIT 1:15  ·  BIS 3:45
• 8 feste Schritte, kein Agent
• Schritt 5 Zitat-Gate: reiner Code, mit Tests
• Schritt 6 Namen vereinen: Regeln, KI, Schutz im Code
• Schritt 7: zweite KI prüft den Inhalt
• 2 bis 7 Cent je Recherche`);
}

// ---------- 5 Zitat ----------
{
  const s = pres.addSlide({ masterName: "NACHT" });
  kicker(s, "05", "Beleg", true);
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
  s.addNotes(`ZEIT 1:00  ·  BIS 4:45
• Echte Kante: CATL liefert an BMW
• Gate 1: Zitat steht wörtlich da, beide Firmen drin
• Fachbegriff: Zitationshalluzination ausgeschlossen
• In der App: „Quelle öffnen“ markiert die Stelle`);
}

// ---------- 6 Zwei Prüfungen ----------
{
  const s = content("Belegt heißt nicht wahr. Eine zweite KI prüft");
  kicker(s, "06", "Prüfung");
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
  s.addNotes(`ZEIT 1:00  ·  BIS 5:45
• „Belegt“ war nur zu 64 % inhaltlich getragen
• Fehler: Konjunktiv, falsches Verb, falsche Richtung
• Gate 2: 14 von 15 schlechten erkannt, 0 gute verworfen
• Automation Bias: am Ende entscheidet der Mensch`);
}

// ---------- 7 Netz ----------
{
  const s = content("Drei Runden Recherche, ein Netz");
  kicker(s, "07", "Karte");
  s.addImage(Object.assign(fit(IMG("netz_app.png"), MX, 1.95, 7.8, 4.8, "left"), { shadow: shadow(), altText: "Zeitraffer der Karte in der App" }));
  head(s, "212", { x: 9.1, y: 2.0, w: 3.6, h: 1.05, fontSize: 66, color: K.ink });
  text(s, "Verbindungen für 14 Cent", { x: 9.1, y: 3.1, w: 3.6, h: 0.5, fontSize: 16, color: K.muted });
  head(s, "95 %", { x: 9.1, y: 4.0, w: 3.6, h: 1.05, fontSize: 66, color: K.green });
  text(s, "der Firmen in einem Netz", { x: 9.1, y: 5.1, w: 3.6, h: 0.5, fontSize: 16, color: K.muted });
  s.addNotes(`ZEIT 1:00  ·  BIS 6:45
• Erst Inseln: gleiche Firma, viele Namen
• Lösung: Regeln, kleines Modell, Schutz im Code
• Tiefe Recherche: 3 Runden, 212 Kanten, 14 Cent
• Ehrlich: den Sprung bringen die Runden`);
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
  s.addNotes(`ZEIT 4:00  ·  BIS 10:45
• Vorher: Taste P, große Karte offen, Strg+F5
• 0:40 Recherche starten (normale Tiefe), an den Stationen erzählen, wechseln
• 0:30 Große Karte: 94 % der Firmen in einem Netz
• 0:40 Kante CATL → BMW: Zitat, „Quelle öffnen“
• 1:20 Vergleich: „Wie hängen BMW und Volkswagen zusammen?“, dann Abspielen
• 0:50 Lagebild, „Belege zeigen“
• Sprechen: C-A-T-L, Samsung SDI. CATL liefert AN BMW`);
}

// ---------- 10 Ergebnis ----------
{
  const s = content("Der Graph findet Umwege, einfaches RAG nicht");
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
  mono(s, "EINFACHES RAG (8 TEXTSTELLEN)", { x: 8.3, y: 2.25, w: 4.4, h: 0.3, color: K.muted, fontSize: 10 });
  text(s, "„Keine direkte Beziehung.“", { x: 8.3, y: 2.55, w: 4.4, h: 0.5, fontSize: 20, italic: true, color: K.muted });
  mono(s, "GRAPH", { x: 8.3, y: 3.3, w: 2, h: 0.3, color: K.green, fontSize: 10 });
  text(s, "Zwei belegte Umwege über CATL und Samsung SDI.", { x: 8.3, y: 3.6, w: 4.4, h: 0.8, fontSize: 20 });
  hline(s, 8.3, 4.65, 4.35);
  head(s, "4 · 2 · 0", { x: 8.3, y: 4.8, w: 2.1, h: 0.55, fontSize: 26, color: K.green });
  head(s, "3 · 2 · 1", { x: 10.5, y: 4.8, w: 2.1, h: 0.55, fontSize: 26, color: K.muted });
  mono(s, "GRAPH  ·  RAG: KORREKT, TEILWEISE, FALSCH (6 FRAGEN, KI-BEWERTUNG)", { x: 8.3, y: 5.4, w: 4.4, h: 0.5, fontSize: 8, color: K.faint });
  text(s, "Lohnt sich bei Verbindungen über Dritte. Bei Einzelfakten gleich gut, nur teurer (0,81 statt 0,51 Cent je Frage).",
    { x: MX, y: 6.15, w: 11.9, h: 0.5, fontSize: 16, italic: true, color: K.ink });
  s.addNotes(`ZEIT 1:00  ·  BIS 11:45
• Antwort auf die Leitfrage
• Einfaches RAG mit 8 Textstellen: „keine direkte Beziehung“
• Graph: zwei belegte Umwege über CATL und Samsung SDI
• Einzelfakten: gleich gut, Graph 1,6-mal teurer
• Hinweis, kein Beweis: 6 Fragen, KI-Bewertung`);
}

// ---------- 10b Vergleich ----------
{
  const s = content("Alle finden CATL. Der Unterschied ist der Beleg");
  kicker(s, "09", "Vergleich mit Kurswerkzeugen");
  const hdr = (t, c = K.green) => ({ text: t.toUpperCase(), options: { fontFace: MONO, fontSize: 10, color: c, charSpacing: 1 } });
  const me = (t) => ({ text: t, options: { bold: true, color: K.green } });
  const rows = [
    [hdr(""), hdr("NotebookLM"), hdr("Perplexity"), hdr("ChatGPT"), hdr("Recherchekarte", K.signal)],
    ["Quellen", "16 von 23 Seiten geladen", "eigene Websuche", "Websuche, Primärquellen", me("sucht selbst, 23 gelesen")],
    ["BMW und VW: gemeinsame Lieferanten", "CATL, Samsung SDI", "nur CATL, ein Halbsatz", "CATL, Samsung SDI", me("zwei Pfade auf der Karte")],
    ["Beleg je Aussage", "Verweis auf Quelle", "Link je Absatz", "Link je Zeile", me("wörtliches Zitat, geprüft")],
    ["Stichprobe", "nicht geprüft", "Link trägt Satz nicht (VW und ACC)", "nicht geprüft", me("Gate prüft jede Kante")],
    ["Darstellung", "Mindmap als Baum", "Text und Tabelle", "Text und Tabelle", me("Netz mit Pfaden")],
  ].map((r, i) => r.map((c) => {
    const cell = typeof c === "string" ? { text: c, options: {} } : { text: c.text, options: Object.assign({}, c.options) };
    cell.options.border = [{ type: "none" }, { type: "none" }, { pt: 0.75, color: i === 0 ? K.ink : K.rule }, { type: "none" }];
    return cell;
  }));
  s.addTable(rows, { x: MX, y: 1.95, w: W - 2 * MX, colW: [3.0, 2.25, 2.3, 2.2, 2.18], fontFace: BODY, fontSize: 14,
    color: K.ink, rowH: 0.62, valign: "middle", margin: [0, 0.08, 0, 0] });
  mono(s, "08.10.2026  ·  CHATGPT: GPT-6 HIGH  ·  MODELLE VON NOTEBOOKLM UND PERPLEXITY NICHT ANGEGEBEN  ·  2 FRAGEN, KEINE STATISTIK",
    { x: MX, y: 6.25, w: 11.9, h: 0.3, fontSize: 8, color: K.faint });
  s.addNotes(`ZEIT 1:00  ·  BIS 12:45
• Gleiche 2 Fragen in NotebookLM, Perplexity, ChatGPT
• Ehrlich: alle finden CATL, ChatGPT sehr stark mit Primärquellen
• NotebookLM: 7 von 23 Seiten nicht ladbar
• Perplexity: Link zu „VW an ACC beteiligt“, Seite sagt das nicht
• Unterschied: wörtliches, geprüftes Zitat je Verbindung`);
}

// ---------- 10c Baum gegen Netz ----------
{
  const s = content("Mindmap ist ein Baum, die Karte ein Netz");
  kicker(s, "10", "Darstellung");
  mono(s, "NOTEBOOKLM  ·  CATL STEHT VIERMAL DA, GETRENNT", { x: MX, y: 2.0, w: 5.9, h: 0.3, fontSize: 10, color: K.muted });
  mono(s, "RECHERCHEKARTE  ·  CATL EINMAL, ALLE HÄNGEN DARAN", { x: 6.95, y: 2.0, w: 5.7, h: 0.3, fontSize: 10, color: K.green });
  s.addImage(Object.assign(fit(IMG("mindmap.png"), MX, 2.45, 5.85, 4.25, "left"), { shadow: shadow(), altText: "Mindmap von NotebookLM" }));
  s.addImage(Object.assign(fit(IMG("karte_netz.png"), 6.95, 2.45, 5.7, 4.25, "left"), { shadow: shadow(), altText: "Netz der Recherchekarte" }));
  s.addNotes(`ZEIT 0:45  ·  BIS 13:30
• Mindmap ist zum Lernen gemacht, nicht schlecht
• Aber: CATL steht viermal da, getrennt
• Karte: CATL einmal, alle Hersteller hängen daran
• Erst im Netz wird der gemeinsame Lieferant sichtbar`);
}

// ---------- 11 Prompting ----------
{
  const s = content("Jede Prompt-Änderung gemessen, nicht geraten");
  kicker(s, "11", "Prompting");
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
  text(s, [{ text: "Lehre: ", options: { bold: true } },
           { text: "Mehr Regeln machen kleine Modelle nicht besser. Messen statt raten." }],
    { x: MX, y: 5.85, w: 11.9, h: 0.8, fontSize: 16, color: K.ink });
  s.addNotes(`ZEIT 0:45  ·  BIS 14:15
• Beispiel Extraktion
• V4: mehr Regeln, messbar schlechter, verworfen
• V5: zwei Sätze, Fehlkanten 22 auf 7
• Lehre: messen statt raten`);
}

// ---------- 12 Werkzeuge und Begriffe ----------
{
  const s = content("Werkzeuge und Fachbegriffe");
  kicker(s, "12", "Kursbezug");
  mono(s, "WERKZEUGE", { x: MX, y: 2.0, w: 4, h: 0.3, color: K.green });
  const tools = [["Claude", "KI-ASSISTENT", "Bauplan"], ["ChatGPT", "KI-ASSISTENT", "Vergleich"],
                 ["OpenAI-API", "AUTOMATISIERUNG", "Kern der App"], ["NotebookLM", "QUELLENRECHERCHE", "Vergleich"],
                 ["Perplexity", "RECHERCHE", "Vergleich"], ["Claude Code", "ENTWICKLUNG", "App gebaut"]];
  tools.forEach(([n, a, d], i) => {
    const y = 2.45 + i * 0.58;
    hline(s, MX, y, 5.5);
    head(s, n, { x: MX, y: y + 0.13, w: 2.0, h: 0.4, fontSize: 17 });
    mono(s, a, { x: 2.75, y: y + 0.19, w: 1.75, h: 0.3, fontSize: 9, color: K.green, charSpacing: 0.5 });
    text(s, d, { x: 4.5, y: y + 0.14, w: 1.7, h: 0.4, fontSize: 14, color: K.muted });
  });
  hline(s, MX, 2.45 + 6 * 0.58, 5.5);
  text(s, "Dazu in Projekt 1 und 2: Make und n8n", { x: MX, y: 6.15, w: 5.5, h: 0.4, fontSize: 13, italic: true, color: K.muted });
  mono(s, "FACHBEGRIFFE", { x: 7.0, y: 2.0, w: 5.6, h: 0.3, color: K.green });
  const terms = [["RAG", "Textstellen suchen"], ["Graphgestützte RAG", "dem Netz folgen"], ["Structured Output", "Extraktion als Schema"],
                 ["Halluzination", "Zitat-Gate dagegen"], ["Bias", "Selection und Automation"]];
  terms.forEach(([n, d], i) => {
    const y = 2.45 + i * 0.66;
    hline(s, 7.0, y, 5.63);
    head(s, n, { x: 7.0, y: y + 0.15, w: 2.9, h: 0.4, fontSize: 18 });
    text(s, d, { x: 9.95, y: y + 0.17, w: 2.7, h: 0.4, fontSize: 15, color: K.muted });
  });
  hline(s, 7.0, 2.45 + 5 * 0.66, 5.63);
  s.addNotes(`ZEIT 0:30  ·  BIS 14:45
• Drei Bereiche: KI-Assistenten, Automatisierung, Recherche
• Claude Code: Unteragenten bauen, ich prüfe
• Graphgestützte RAG, nicht GraphRAG. App ist kein Agent`);
}

// ---------- 13 Grenzen ----------
{
  const s = content("Die Karte zeigt, was die Quellen hergeben");
  kicker(s, "13", "Grenzen und Biases");
  const g = [["Selection Bias", "Andere Suche, andere Karte."],
             ["Automation Bias", "Eine saubere Karte wirkt wahrer, als sie ist."],
             ["Lücken der Extraktion", "Keine Kante heißt nicht keine Verbindung."],
             ["Datenschutz", "Textabschnitte gehen an eine US-API."]];
  g.forEach(([h, t], i) => {
    const x = MX + (i % 2) * 6.25, y = 2.1 + Math.floor(i / 2) * 2.1;
    hline(s, x, y, 5.65, K.ink, 1);
    mono(s, String(i + 1).padStart(2, "0"), { x, y: y + 0.3, w: 0.6, h: 0.3, color: K.signal, fontSize: 11 });
    head(s, h, { x: x + 0.65, y: y + 0.22, w: 4.9, h: 0.5, fontSize: 22 });
    text(s, t, { x: x + 0.65, y: y + 0.85, w: 4.9, h: 0.6, fontSize: 18, color: K.muted });
  });
  s.addNotes(`ZEIT 0:45  ·  BIS 15:30
• Selection Bias: die Suche bestimmt die Karte
• Automation Bias: saubere Karte wirkt wahrer
• Lücke: Vertrag Tesla und EVE Energy fehlt als Kante
• Datenschutz: EU-Server, US-API, nur öffentliche Quellen
• Betrieb abgesichert: Login, Kostenbremsen, sicherer Abruf (Details: Folie 18)`);
}

// ---------- 14 Anwendung ----------
{
  const s = content("Schneller zur prüfbaren Übersicht");
  kicker(s, "14", "Anwendung und Einordnung");
  const u = [["Lieferantenrisiko", "Wer hängt an wem?"], ["Wettbewerb", "Wer arbeitet mit wem?"], ["Due Diligence", "Wem gehört was?"]];
  const cw = (W - 2 * MX) / 3;
  u.forEach(([h, t], i) => {
    const x = MX + i * cw;
    hline(s, x, 2.05, cw - 0.4, K.ink, 1);
    mono(s, String(i + 1).padStart(2, "0"), { x, y: 2.3, w: 0.6, h: 0.3, color: K.signal, fontSize: 11 });
    head(s, h, { x, y: 2.7, w: cw - 0.5, h: 0.5, fontSize: 24 });
    text(s, t, { x, y: 3.3, w: cw - 0.6, h: 0.6, fontSize: 18, italic: true, color: K.muted });
  });
  s.addShape(pres.shapes.RECTANGLE, { x: 0, y: 4.6, w: W, h: 2.1, fill: { color: K.mint }, line: { type: "none" } });
  const st = [["2 bis 7 Cent", "je Recherche"], ["≈ 2 $", "Modellkosten der Entwicklung"], ["Pipeline", "kein Agent"]];
  st.forEach(([v, l], i) => {
    const x = MX + i * cw;
    head(s, v, { x, y: 4.95, w: cw - 0.4, h: 0.8, fontSize: 40, color: K.deep });
    text(s, l, { x, y: 5.8, w: cw - 0.6, h: 0.5, fontSize: 16, color: K.ink });
  });
  s.addNotes(`ZEIT 0:30  ·  BIS 16:00
• Einkauf, Strategie, Due Diligence
• Wert: schneller zur prüfbaren Übersicht
• Ein Mensch bestätigt die Kanten`);
}

// ---------- 15 Fazit ----------
{
  const s = pres.addSlide({ masterName: "DUNKEL" });
  kicker(s, "15", "Fazit", true);
  head(s, "Was ich mitnehme", { x: MX, y: 0.9, w: 11, h: 0.9, fontSize: 40, color: K.plane });
  mono(s, "ANTWORT AUF DIE LEITFRAGE", { x: MX, y: 2.2, w: 6, h: 0.3, color: K.mint });
  text(s, "Der Graph schlägt einfaches RAG, wenn Verbindungen über Dritte laufen. Finden können starke Werkzeuge viel, prüfbar macht es erst der Beleg je Verbindung.",
    { x: MX, y: 2.6, w: 6.6, h: 1.6, fontSize: 18, color: K.paper, lineSpacingMultiple: 1.2 });
  mono(s, "WAS ICH GELERNT HABE", { x: MX, y: 4.4, w: 6, h: 0.3, color: K.mint });
  text(s, "Starke KI-Werkzeuge finden heute erstaunlich viel. Den Unterschied macht, ob man prüfen kann, worauf eine Aussage beruht. Beim Vibe-Coding war meine wichtigste Aufgabe, klar zu sagen, was nicht passt, und jedes Ergebnis zu testen.",
    { x: MX, y: 4.8, w: 6.9, h: 1.3, fontSize: 15, color: K.paper, lineSpacingMultiple: 1.15 });
  mono(s, "NÄCHSTE SCHRITTE", { x: 8.3, y: 2.2, w: 4.3, h: 0.3, color: K.mint });
  ["Bewertung durch Menschen", "Fehlende Kanten nachziehen", "Lokales Modell für vertrauliche Daten"]
    .forEach((t, i) => {
      mono(s, String(i + 1).padStart(2, "0"), { x: 8.3, y: 2.68 + i * 0.85, w: 0.5, h: 0.3, color: K.signalBright, fontSize: 11 });
      text(s, t, { x: 8.85, y: 2.62 + i * 0.85, w: 3.8, h: 0.75, fontSize: 16, color: K.paper });
    });
  head(s, "Danke. Fragen?", { x: MX, y: 6.45, w: 8, h: 0.7, fontSize: 30, color: K.plane });
  s.addNotes(`ZEIT 1:00  ·  BIS 17:00
• Antwort auf die Leitfrage in einem Satz
• Lernen: Finden können alle, prüfen ist der Unterschied
• Vibe-Coding: schnell gebaut, meine Rolle ist das Bewerten
• Danke, Fragen (ca. 3 Minuten)`);
}

// ---------- Reserve ----------
{
  const s = content("Sicherheit: Inhalt und Betrieb");
  kicker(s, "R1", "Reserve");
  mono(s, "GEGEN FEHLINFORMATION", { x: MX, y: 2.0, w: 5.6, h: 0.3, color: K.green });
  [["Zitat-Gate", "Code prüft: Zitat steht wörtlich in der Quelle"],
   ["KI-Prüfung", "zweite KI: trägt das Zitat die Beziehung?"],
   ["Warnung", "teilweise belegt wird gelb markiert"],
   ["Verlässlich-Ansicht", "fragliche Kanten standardmäßig ausgeblendet"],
   ["Mensch entscheidet", "Bestätigen oder Verwerfen je Kante"]].forEach(([h, t], i) => {
    const y = 2.45 + i * 0.75;
    hline(s, MX, y, 5.7);
    mono(s, String(i + 1).padStart(2, "0"), { x: MX, y: y + 0.2, w: 0.5, h: 0.3, color: K.signal, fontSize: 11 });
    head(s, h, { x: MX + 0.55, y: y + 0.13, w: 5.1, h: 0.4, fontSize: 17 });
    text(s, t, { x: MX + 0.55, y: y + 0.45, w: 5.1, h: 0.3, fontSize: 13, color: K.muted });
  });
  mono(s, "IM BETRIEB", { x: 7.0, y: 2.0, w: 5.6, h: 0.3, color: K.green });
  [["Login", "Zugang nur mit Passwort"],
   ["Kostenbremsen", "0,25 $ je Recherche, 0,05 $ je Frage, 5 $ gesamt"],
   ["Abruf abgesichert", "keine internen Adressen, Größen- und Zeitlimit"],
   ["Nur öffentliche Quellen", "EU-Server, Modellaufrufe an US-API"],
   ["Zwei Code-Reviews", "Funde behoben, über 220 automatische Tests"]].forEach(([h, t], i) => {
    const y = 2.45 + i * 0.75;
    hline(s, 7.0, y, 5.63);
    head(s, h, { x: 7.0, y: y + 0.13, w: 5.6, h: 0.4, fontSize: 17 });
    text(s, t, { x: 7.0, y: y + 0.45, w: 5.6, h: 0.3, fontSize: 13, color: K.muted });
  });
  s.addNotes(`NUR BEI NACHFRAGE
• Links: wie die App Fehlinformation verhindert und kennzeichnet
• „Belegt“ heißt: Zitat existiert. Gate 2 prüft den Inhalt, der Mensch entscheidet
• Rechts: Betrieb. Login, Kostenbremsen, sicherer Abruf, Reviews
• Grenze: vertrauliche Daten bräuchten ein lokales Modell`);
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
