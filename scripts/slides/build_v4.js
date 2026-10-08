// Baut docs/folien/Recherchekarte_v4.pptx (2026-10-08, nach Dorians Durchsicht: eine Botschaft je Folie, Notizen mit Fluss). Designsprache der Landingpage td-sundermeyer.de:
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
const OUT = path.join(ROOT, "docs", "folien", process.env.OUT_NAME || "Recherchekarte_v4.pptx");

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

// ---------- weitere Bausteine (v4) ----------
const notes = (s, zeit, bis, lines) => s.addNotes(`ZEIT ${zeit}  ·  BIS ${bis}\n` + lines.map((l) => "• " + l).join("\n"));
function badge(s, n, x, y, color = K.signal, d = 0.42) {
  s.addShape(pres.shapes.OVAL, { x, y, w: d, h: d, fill: { color }, line: { color: K.plane, width: 2 } });
  s.addText(String(n), { x, y, w: d, h: d, fontFace: HEAD, bold: true, fontSize: 15, color: K.plane, align: "center",
    valign: "middle", margin: 0, isTextBox: true });
}
function arrow(s, x1, y1, x2, y2, color = K.ink, width = 1.75) {
  s.addShape(pres.shapes.LINE, { x: Math.min(x1, x2), y: Math.min(y1, y2), w: Math.abs(x2 - x1), h: Math.abs(y2 - y1),
    flipH: x2 < x1, flipV: y2 < y1, line: { color, width, endArrowType: "triangle" } });
}
function card(s, x, y, w, h, fill = K.plane) {
  s.addShape(pres.shapes.RECTANGLE, { x, y, w, h, fill: { color: fill }, line: { color: K.rule, width: 0.75 }, shadow: shadow() });
}

// ---------- 1 Titel ----------
{
  const s = pres.addSlide({ masterName: "DUNKEL" });
  s.addImage(Object.assign(fit(IMG("netz_marke_dunkel.png"), 5.55, 0.2, 7.6, 7.1), { altText: "Beziehungsnetz der Batterie-Lieferkette" }));
  mono(s, "ABSCHLUSSPROJEKT  ·  KI-ANALYST", { x: MX, y: 1.55, w: 6, h: 0.3, fontSize: 11, color: K.mint, charSpacing: 1.5 });
  head(s, "Recherchekarte", { x: MX, y: 1.95, w: 7.2, h: 1.2, fontSize: 58, color: K.plane });
  text(s, "Aus vielen Quellen eine belegte Karte, die versteckte Verbindungen zwischen Unternehmen zeigt.",
    { x: MX, y: 3.45, w: 5.2, h: 1.5, fontSize: 21, color: K.paper, lineSpacingMultiple: 1.2 });
  mono(s, "TIMO DORIAN SUNDERMEYER  ·  09.10.2026", { x: MX, y: 6.55, w: 6, h: 0.3, fontSize: 10, color: K.mint });
  notes(s, "0:20", "0:20", [
    "Hallo, ich bin Dorian. Mein Projekt heißt Recherchekarte.",
    "In einem Satz: Die App recherchiert im Web und baut daraus eine Karte, wer mit wem verbunden ist.",
    "Das Besondere: Jede Verbindung hat ein wörtliches Zitat als Beleg.",
    "Das Netz im Hintergrund sind echte Daten: die Batterie-Lieferkette der Autoindustrie."]);
}

// ---------- 2 Problem ----------
{
  const s = content("KI klingt sicher, belegen lässt sich nur ein Drittel");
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
  ["6 Fragen an ein Sprachmodell, ohne Recherche, wie im normalen Chat",
   "30 Aussagen gegen die belegten Quellen meiner Karte geprüft",
   "um Links gebeten: 16 genannt, 5 zufällig aufgerufen"].forEach((t, i) => {
    const x = MX + i * 4.05;
    mono(s, String(i + 1).padStart(2, "0"), { x, y: 5.62, w: 0.5, h: 0.3, color: K.signal, fontSize: 11 });
    text(s, t, { x: x + 0.5, y: 5.57, w: 3.2, h: 0.8, fontSize: 14, color: K.muted });
  });
  notes(s, "1:00", "1:20", [
    "Ich habe zuerst gemessen, wie gut ein Sprachmodell ohne Recherche antwortet.",
    "Sechs Fragen zur Batterie-Lieferkette, die Antworten habe ich in 30 einzelne Aussagen zerlegt.",
    "Jede Aussage habe ich gegen meine belegten Quellen geprüft: Nur ein Drittel ließ sich belegen.",
    "Fast die Hälfte war gar nicht zu finden. Das heißt nicht falsch, aber: nicht prüfbar.",
    "Als ich um Links gebeten habe, führten 3 von 5 geprüften ins Leere.",
    "Das ist das Problem: Die Antwort klingt sicher, aber man sieht nicht, worauf sie beruht.",
    "Falls gefragt: Mit Websuche wird es besser, dazu später der Vergleich."]);
}

// ---------- 3 Leitfrage ----------
{
  const s = content("");
  kicker(s, "02", "Leitfrage");
  text(s, "Wann hilft eine graphgestützte Suche gegenüber gewöhnlicher RAG, und wann ist sie nur zusätzlicher Aufwand?",
    { x: MX, y: 1.45, w: 10.8, h: 2.6, fontSize: 38, italic: true, color: K.ink, lineSpacingMultiple: 1.15 });
  hline(s, MX, 4.55, W - 2 * MX);
  mono(s, "EINFACH GESAGT", { x: MX, y: 4.8, w: 4, h: 0.3, color: K.green, fontSize: 10 });
  text(s, "Lohnt es sich, Firmen und ihre Verbindungen als Netz zu speichern, statt nur passende Textstellen zu suchen?",
    { x: MX, y: 5.2, w: 11.2, h: 1.1, fontSize: 24, color: K.green, lineSpacingMultiple: 1.15 });
  notes(s, "0:30", "1:50", [
    "Daraus ergibt sich meine Leitfrage. (vorlesen)",
    "Einfach gesagt: Lohnt es sich, Firmen und ihre Verbindungen als Netz zu speichern?",
    "Oder reicht es, wie bei normaler RAG, passende Textstellen zu suchen?",
    "RAG heißt: Die KI bekommt passende Textstellen und antwortet nur darauf.",
    "Die Antwort zeige ich nach der Demo."]);
}

// ---------- 4 Die App ----------
{
  const s = content("Frage rein, belegte Karte raus");
  kicker(s, "03", "Die App");
  s.addShape(pres.shapes.RECTANGLE, { x: 0, y: 1.95, w: W, h: H - 1.95, fill: { color: K.mint }, line: { type: "none" } });
  const img = fit(SHOT("25_praesentationsmodus.png"), MX, 2.3, 8.3, 4.7, "left");
  s.addImage(Object.assign({}, img, { shadow: shadow(), altText: "Die Recherchekarte mit dem Batterie-Netz" }));
  const P = (fx, fy) => [img.x + fx * img.w, img.y + fy * img.h];
  [[1, 0.03, 0.02], [2, 0.42, 0.55], [3, 0.88, 0.25]].forEach(([n, fx, fy]) => { const [x, y] = P(fx, fy); badge(s, n, x - 0.21, y - 0.21); });
  [["Frage stellen", "„Wer beliefert VW, BMW, Mercedes und Tesla mit Batteriezellen?“"],
   ["Karte ansehen", "Punkte sind Firmen, Linien sind Beziehungen wie „liefert an“."],
   ["Belege prüfen", "Zu jeder Linie das Zitat und die Quelle, dazu Fragen und Lagebild."]].forEach(([h, t], i) => {
    const y = 2.4 + i * 1.5;
    badge(s, i + 1, 9.45, y);
    head(s, h, { x: 10.05, y: y + 0.02, w: 2.7, h: 0.4, fontSize: 18 });
    text(s, t, { x: 10.05, y: y + 0.45, w: 2.7, h: 0.9, fontSize: 13, color: K.muted });
  });
  notes(s, "0:30", "2:20", [
    "So sieht das Ergebnis aus.",
    "Eins: Ich stelle eine Frage, zum Beispiel, wer die großen Autohersteller mit Batteriezellen beliefert.",
    "Zwei: Die App baut daraus diese Karte. Punkte sind Firmen, Linien sind Beziehungen wie „liefert an“.",
    "Drei: Rechts sehe ich zu jeder Linie die Belege und kann weitere Fragen stellen."]);
}

// ---------- 5 Pipeline ----------
{
  const s = content("Die KI liest, der Code prüft");
  kicker(s, "04", "Lösung");
  s.addImage(Object.assign(fit(IMG("pipeline_stationen.png"), MX, 1.95, 7.6, 4.8, "left"), { shadow: shadow(), altText: "Pipeline-Anzeige der App" }));
  [["KI", K.green, "liest und notiert", "Sucht Quellen, liest Abschnitte, notiert Beziehungen mit Zitat."],
   ["CODE", K.signal, "prüft Wort für Wort", "Steht das Zitat wirklich so in der Quelle? Sonst kein Beleg."],
   ["ABLAUF", K.ink, "fest, kein Agent", "Immer dieselben 8 Schritte. Wiederholbar und günstig: 2 bis 7 Cent."]].forEach(([l, c, h, t], i) => {
    const y = 2.0 + i * 1.6;
    hline(s, 8.75, y, 3.88, c, 1.25);
    mono(s, l, { x: 8.75, y: y + 0.15, w: 3.8, h: 0.3, color: c, fontSize: 10 });
    head(s, h, { x: 8.75, y: y + 0.45, w: 3.88, h: 0.45, fontSize: 20 });
    text(s, t, { x: 8.75, y: y + 0.92, w: 3.88, h: 0.65, fontSize: 13, color: K.muted });
  });
  notes(s, "1:00", "3:20", [
    "Hinter der Karte steht ein fester Ablauf aus acht Schritten. Diese Anzeige sieht man gleich auch live.",
    "Die KI erledigt das Lesen: Sie formuliert Suchanfragen, liest die Texte und notiert Beziehungen samt Zitat.",
    "Der Code erledigt das Prüfen: Er schaut nach, ob das Zitat wirklich Wort für Wort in der Quelle steht.",
    "Wichtig: Das ist kein Agent. Kein Modell entscheidet selbst, was es als Nächstes tut.",
    "Dadurch ist es wiederholbar, nachvollziehbar und günstig: 2 bis 7 Cent pro Recherche."]);
}

// ---------- 6 Zitat ----------
{
  const s = pres.addSlide({ masterName: "NACHT" });
  kicker(s, "05", "Beleg", true);
  head(s, "Jede Verbindung hat ein wörtliches Zitat als Beleg", { x: MX, y: 0.9, w: 11.9, h: 0.7, fontSize: 30, color: K.mint });
  mono(s, "BEHAUPTUNG", { x: MX, y: 1.95, w: 3, h: 0.3, color: K.faint, fontSize: 10 });
  head(s, "CATL liefert an BMW", { x: MX, y: 2.25, w: 8, h: 0.55, fontSize: 24, color: K.plane });
  mono(s, "BELEG, WÖRTLICH AUS DER QUELLE", { x: MX, y: 3.0, w: 6, h: 0.3, color: K.faint, fontSize: 10 });
  const q = { fontFace: BODY, italic: true, color: K.paper };
  const hi = { fontFace: BODY, italic: false, bold: true, color: K.signalBright };
  s.addText([
    { text: "„The newly launched new-generation models of ", options: q }, { text: "BMW", options: hi },
    { text: ", their sixth-generation cells are defined by ", options: q }, { text: "BMW", options: hi },
    { text: ", and ", options: q }, { text: "CATL", options: hi },
    { text: ", EVE Energy and other manufacturers are responsible for supply.“", options: q },
  ], { x: MX, y: 3.3, w: 11.6, h: 1.9, fontSize: 26, margin: 0, valign: "top", lineSpacingMultiple: 1.15, isTextBox: true });
  mono(s, "EU.36KR.COM  ·  ABSCHNITT A551  ·  WÖRTLICH BELEGT IN 5 QUELLEN", { x: MX, y: 5.3, w: 11.5, h: 0.3, fontSize: 10, color: K.faint });
  hline(s, MX, 5.8, W - 2 * MX, "3A4540");
  mono(s, "ZITAT-GATE", { x: MX, y: 6.05, w: 1.6, h: 0.3, color: K.signalBright, fontSize: 10 });
  text(s, "Der Code sucht das Zitat Wort für Wort in der Originalquelle. Findet er es nicht, gilt die Verbindung nicht als belegt.",
    { x: 2.45, y: 6.0, w: 10.2, h: 0.8, fontSize: 16, color: K.paper });
  notes(s, "0:50", "4:10", [
    "Hier ein echtes Beispiel aus der Karte: die Behauptung „CATL liefert an BMW“.",
    "Darunter steht der Beleg: ein wörtliches Zitat aus einem Artikel, mit Quelle und Abschnitt.",
    "Das Zitat-Gate ist reiner Code, keine KI: Es sucht dieses Zitat in der Originalquelle.",
    "Findet es das Zitat nicht, gilt die Verbindung nicht als belegt.",
    "Damit sind erfundene Zitate ausgeschlossen. Der Fachbegriff dafür ist Zitationshalluzination."]);
}

// ---------- 7 Prüfung ----------
{
  const s = content("Ein echtes Zitat ist noch kein Beweis");
  kicker(s, "06", "Prüfung");
  card(s, MX, 1.95, 7.4, 3.95);
  const cx = MX + 0.35, cw = 6.7;
  mono(s, "ZITAT", { x: cx, y: 2.2, w: 3, h: 0.3, color: K.faint, fontSize: 10 });
  text(s, "„… a nearly 10-year partnership between the two companies that has included Mercedes-Benz’s investing in ProLogium …“",
    { x: cx, y: 2.5, w: cw, h: 1.1, fontSize: 17, italic: true, color: K.ink });
  mono(s, "DARAUS GEMACHT", { x: cx, y: 3.75, w: 3, h: 0.3, color: K.faint, fontSize: 10 });
  head(s, "Mercedes-Benz ist beteiligt an ProLogium", { x: cx, y: 4.05, w: cw, h: 0.45, fontSize: 20 });
  mono(s, "ZWEITE KI PRÜFT", { x: cx, y: 4.8, w: 3, h: 0.3, color: K.faint, fontSize: 10 });
  const chip = s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: cx, y: 5.15, w: 2.6, h: 0.45, rectRadius: 0.22, fill: { color: "FDF3D6" }, line: { color: K.signal, width: 1 } });
  text(s, "trägt nur teilweise", { x: cx, y: 5.15, w: 2.6, h: 0.45, fontFace: HEAD, bold: true, fontSize: 14, color: K.signal, align: "center", valign: "middle" });
  text(s, "„investiert“ heißt nicht „beteiligt“", { x: cx + 2.8, y: 5.2, w: 4.0, h: 0.4, fontSize: 15, color: K.muted });
  head(s, "14 von 15", { x: 8.75, y: 2.0, w: 3.9, h: 0.95, fontSize: 54, color: K.signal });
  text(s, "falschen Verbindungen erkannt", { x: 8.75, y: 2.95, w: 3.9, h: 0.5, fontSize: 16 });
  head(s, "0 von 14", { x: 8.75, y: 3.65, w: 3.9, h: 0.95, fontSize: 54, color: K.green });
  text(s, "richtigen fälschlich aussortiert", { x: 8.75, y: 4.6, w: 3.9, h: 0.5, fontSize: 16 });
  hline(s, 8.75, 5.4, 3.88);
  text(s, "Das letzte Wort hat der Mensch: bestätigen oder verwerfen.", { x: 8.75, y: 5.55, w: 3.88, h: 0.8, fontSize: 15, italic: true, color: K.muted });
  notes(s, "1:00", "5:10", [
    "Aber: Ein echtes Zitat heißt noch nicht, dass die Behauptung stimmt.",
    "Beispiel: Im Zitat steht, Mercedes „investiert in“ ProLogium. Die KI hat daraus „ist beteiligt an“ gemacht.",
    "Deshalb prüft eine zweite KI jede Verbindung: Trägt das Zitat wirklich diese Aussage?",
    "Hier sagt sie: nur teilweise. In der App wird so etwas gelb markiert.",
    "Gemessen: Von 15 falschen Verbindungen hat sie 14 erkannt und keine richtige aussortiert.",
    "Am Ende entscheidet trotzdem der Mensch. Fachbegriff: Automation Bias, also zu viel Vertrauen in eine saubere Karte."]);
}

// ---------- 8 Netz ----------
{
  const s = content("Aus vielen Namen wird ein Netz");
  kicker(s, "07", "Karte");
  // Vorher/Nachher: drei Namen verschmelzen zu einem Punkt
  mono(s, "VORHER: DREI PUNKTE", { x: MX, y: 2.0, w: 3, h: 0.3, color: K.faint, fontSize: 9 });
  [["VW", 2.55], ["Volkswagen", 3.35], ["Volkswagen AG", 4.15]].forEach(([n, y]) => {
    s.addShape(pres.shapes.OVAL, { x: MX, y, w: 0.3, h: 0.3, fill: { color: K.faint }, line: { type: "none" } });
    text(s, n, { x: MX + 0.42, y: y - 0.02, w: 1.9, h: 0.35, fontSize: 14, color: K.muted });
    arrow(s, 2.95, y + 0.15, 3.55, 3.5, K.faint, 1.25);
  });
  s.addShape(pres.shapes.OVAL, { x: 3.6, y: 3.15, w: 0.7, h: 0.7, fill: { color: K.green }, line: { type: "none" } });
  head(s, "Volkswagen", { x: 2.95, y: 3.95, w: 2.0, h: 0.4, fontSize: 15, align: "center" });
  mono(s, "NACHHER: EIN PUNKT", { x: 2.85, y: 4.45, w: 2.2, h: 0.3, color: K.green, fontSize: 9, align: "center" });
  [["212", "Verbindungen"], ["95 %", "der Firmen in einem Netz"], ["14 ct", "für drei Rechercherunden"]].forEach(([v, l], i) => {
    const y = 5.0 + i * 0.0, x = MX + i * 1.6;
    head(s, v, { x, y: 5.05, w: 1.5, h: 0.6, fontSize: 28, color: i === 1 ? K.green : K.ink });
    text(s, l, { x, y: 5.7, w: 1.45, h: 0.7, fontSize: 11, color: K.muted });
  });
  s.addImage(Object.assign(fit(IMG("netz_app.png"), 5.6, 1.95, 7.03, 4.75, "right"), { shadow: shadow(), altText: "Zeitraffer der Karte in der App" }));
  notes(s, "0:50", "6:00", [
    "Ein Problem am Anfang: Dieselbe Firma kam unter vielen Namen vor, VW, Volkswagen, Volkswagen AG.",
    "Dann zerfiel die Karte in kleine Inseln, und Verbindungen über Dritte blieben unsichtbar.",
    "Die App führt solche Namen zusammen: mit Regeln, einem kleinen Modell und einer Schutzregel im Code.",
    "Dazu recherchiert sie in mehreren Runden gezielt bei den wichtigsten Firmen weiter. Das Bild zeigt das im Zeitraffer.",
    "Ergebnis: 212 Verbindungen, 95 Prozent der Firmen hängen in einem Netz, für 14 Cent."]);
}

// ---------- 9 Demo ----------
{
  const s = pres.addSlide({ masterName: "DUNKEL" });
  s.addImage(Object.assign(fit(IMG("netz_marke_dunkel.png"), 6.2, 0.2, 7.6, 7.1), { transparency: 55, altText: "Netz im Hintergrund" }));
  head(s, "Live-Demo", { x: MX, y: 1.5, w: 7, h: 1.3, fontSize: 72, color: K.plane });
  ["Recherche starten", "Die große Karte", "Ein Beleg mit Quelle", "Frage: Wie hängen BMW und VW zusammen?", "Lagebild mit Belegen"].forEach((t, i) => {
    s.addText([{ text: String(i + 1).padStart(2, "0") + "   ", options: { fontFace: MONO, color: K.signalBright, fontSize: 14 } },
               { text: t, options: { fontFace: BODY, color: K.paper, fontSize: 21 } }],
      { x: MX, y: 3.2 + i * 0.58, w: 7.5, h: 0.5, margin: 0, valign: "middle", isTextBox: true });
  });
  mono(s, "RECHERCHE.TD-SUNDERMEYER.DE", { x: MX, y: 6.6, w: 6, h: 0.3, fontSize: 10, color: K.mint });
  notes(s, "4:00", "10:00", [
    "Vorher: große Karte offen, Taste P, Strg+F5. Ablauf auch im Spickzettel.",
    "0:40 Neue Recherche starten, normale Tiefe: „Jetzt sucht sie Quellen, liest sie und prüft jedes Zitat.“ Nicht warten.",
    "0:30 Große Karte öffnen: „212 Verbindungen, 94 Prozent der Firmen in einem Netz.“",
    "0:40 Linie CATL → BMW anklicken, Quelle öffnen: „Die Stelle ist auf der Originalseite markiert.“",
    "1:20 Fragen, Modus Vergleich: „Wie hängen BMW und Volkswagen zusammen?“, dann Abspielen.",
    "0:50 Lagebild, bei Kernaussage 1 „Belege zeigen“.",
    "Aussprache: C-A-T-L, Samsung S-D-I. CATL liefert AN BMW."]);
}

// ---------- 10 Ergebnis ----------
{
  const s = content("Der Graph findet Umwege, einfaches RAG nicht");
  kicker(s, "08", "Ergebnis zur Leitfrage");
  const N = { BMW: [1.9, 4.0], VW: [6.1, 4.0], CATL: [4.0, 2.55], SDI: [4.0, 5.45] };
  const r = 0.2;
  const edge = (a, b) => {
    let [x1, y1] = N[a], [x2, y2] = N[b];
    const L = Math.hypot(x2 - x1, y2 - y1), ux = (x2 - x1) / L, uy = (y2 - y1) / L, cut = r + 0.06;
    arrow(s, x1 + ux * cut, y1 + uy * cut, x2 - ux * cut, y2 - uy * cut);
  };
  [["CATL", "BMW"], ["CATL", "VW"], ["SDI", "BMW"], ["SDI", "VW"]].forEach(([a, b]) => edge(a, b));
  s.addShape(pres.shapes.LINE, { x: N.BMW[0] + 0.32, y: 4.0, w: N.VW[0] - N.BMW[0] - 0.64, h: 0, line: { color: K.faint, width: 1.25, dashType: "dash" } });
  mono(s, "KEINE DIREKTE VERBINDUNG", { x: 2.6, y: 4.1, w: 2.8, h: 0.3, align: "center", fontSize: 9, color: K.faint });
  const node = (k, label, color, lx, ly) => {
    const [x, y] = N[k];
    s.addShape(pres.shapes.OVAL, { x: x - r, y: y - r, w: 2 * r, h: 2 * r, fill: { color }, line: { color: K.paper, width: 2 } });
    head(s, label, { x: lx, y: ly, w: 2.2, h: 0.4, fontSize: 17 });
  };
  node("BMW", "BMW", K.green, MX, 3.8);
  node("VW", "Volkswagen", K.green, 6.4, 3.8);
  node("CATL", "CATL", K.signal, 4.3, 2.35);
  node("SDI", "Samsung SDI", K.signal, 4.3, 5.25);
  mono(s, "EINFACHES RAG (8 TEXTSTELLEN)", { x: 8.3, y: 2.25, w: 4.4, h: 0.3, color: K.muted, fontSize: 10 });
  text(s, "„Keine direkte Beziehung.“", { x: 8.3, y: 2.55, w: 4.4, h: 0.5, fontSize: 20, italic: true, color: K.muted });
  mono(s, "GRAPH", { x: 8.3, y: 3.3, w: 2, h: 0.3, color: K.green, fontSize: 10 });
  text(s, "Zwei belegte Umwege: CATL und Samsung SDI beliefern beide.", { x: 8.3, y: 3.6, w: 4.4, h: 0.8, fontSize: 20 });
  hline(s, 8.3, 4.75, 4.35);
  text(s, "Bei einfachen Faktenfragen sind beide gleich gut, der Graph kostet dann nur mehr (0,81 statt 0,51 Cent).",
    { x: 8.3, y: 4.9, w: 4.4, h: 1.0, fontSize: 14, color: K.muted });
  mono(s, "6 TESTFRAGEN, BEWERTET VON EINER KI: EIN HINWEIS, KEIN BEWEIS", { x: MX, y: 6.35, w: 11.9, h: 0.3, fontSize: 9, color: K.faint });
  notes(s, "1:00", "11:00", [
    "Zurück zur Leitfrage.",
    "Bei der Frage „Wie hängen BMW und Volkswagen zusammen?“ sagt einfaches RAG: keine direkte Beziehung.",
    "Das stimmt sogar, aber es übersieht den Umweg.",
    "Der Graph findet ihn: CATL und Samsung SDI beliefern beide. Das ist die versteckte Verbindung.",
    "Bei einfachen Faktenfragen sind beide gleich gut, dann kostet der Graph nur mehr.",
    "Ehrlich: 6 Testfragen, bewertet von einer KI. Ein klarer Hinweis, aber kein Beweis."]);
}

// ---------- 11 Vergleich ----------
{
  const s = content("Finden können alle. Belegen kann nur die Karte");
  kicker(s, "09", "Vergleich mit Kurswerkzeugen");
  const hdr = (t, c = K.green) => ({ text: t.toUpperCase(), options: { fontFace: MONO, fontSize: 10, color: c, charSpacing: 1 } });
  const me = (t) => ({ text: t, options: { bold: true, color: K.green, fill: { color: K.mint } } });
  const rows = [
    [hdr(""), hdr("NotebookLM"), hdr("Perplexity"), hdr("ChatGPT"), Object.assign(hdr("Recherchekarte", K.signal), {})],
    ["Gemeinsamer Lieferant von BMW und VW (CATL)", "gefunden", "nur am Rand", "gefunden", me("zwei Pfade auf der Karte")],
    ["Quellen", "16 von 23 Seiten geladen", "eigene Websuche", "Websuche, Primärquellen", me("sucht selbst, 23 gelesen")],
    ["Beleg je Aussage", "Verweis auf Quelle", "Link je Absatz", "Link je Zeile", me("wörtliches Zitat, geprüft")],
    ["Stichprobe", "nicht geprüft", "Link trägt Satz nicht (VW und ACC)", "nicht geprüft", me("jedes Zitat wird geprüft")],
    ["Darstellung", "Mindmap als Baum", "Text und Tabelle", "Text und Tabelle", me("Netz mit Pfaden")],
  ].map((r, i) => r.map((c, j) => {
    const cell = typeof c === "string" ? { text: c, options: {} } : { text: c.text, options: Object.assign({}, c.options) };
    if (j === 4 && i > 0) cell.options.fill = { color: K.mint };
    cell.options.border = [{ type: "none" }, { type: "none" }, { pt: 0.75, color: i === 0 ? K.ink : K.rule }, { type: "none" }];
    return cell;
  }));
  s.addTable(rows, { x: MX, y: 1.95, w: W - 2 * MX, colW: [3.0, 2.25, 2.3, 2.2, 2.18], fontFace: BODY, fontSize: 14,
    color: K.ink, rowH: 0.62, valign: "middle", margin: [0, 0.08, 0, 0.08] });
  mono(s, "08.10.2026  ·  CHATGPT: GPT-6 HIGH  ·  MODELLE VON NOTEBOOKLM UND PERPLEXITY NICHT ANGEGEBEN  ·  2 FRAGEN, KEINE STATISTIK",
    { x: MX, y: 6.25, w: 11.9, h: 0.3, fontSize: 8, color: K.faint });
  notes(s, "1:00", "12:00", [
    "Dann wollte ich wissen: Wie schlagen sich die Werkzeuge aus dem Kurs?",
    "Ich habe NotebookLM, Perplexity und ChatGPT dieselben Fragen gestellt.",
    "Ehrlich: Alle finden den gemeinsamen Lieferanten CATL. ChatGPT war sogar sehr stark, mit Primärquellen.",
    "Der Unterschied liegt im Beleg: Perplexity verlinkt für „VW ist an ACC beteiligt“ einen Artikel, der das gar nicht sagt.",
    "NotebookLM konnte 7 von 23 Seiten nicht laden.",
    "Bei meiner Karte hängt an jeder Verbindung ein wörtliches Zitat, und das wird geprüft."]);
}

// ---------- 12 Baum gegen Netz ----------
{
  const s = content("Mindmap ist ein Baum, die Karte ein Netz");
  kicker(s, "10", "Darstellung");
  mono(s, "NOTEBOOKLM  ·  CATL STEHT VIERMAL DA, GETRENNT", { x: MX, y: 2.0, w: 5.9, h: 0.3, fontSize: 10, color: K.muted });
  mono(s, "RECHERCHEKARTE  ·  CATL EINMAL, ALLE HÄNGEN DARAN", { x: 6.95, y: 2.0, w: 5.7, h: 0.3, fontSize: 10, color: K.green });
  s.addImage(Object.assign(fit(IMG("mindmap.png"), MX, 2.45, 5.85, 4.25, "left"), { shadow: shadow(), altText: "Mindmap von NotebookLM" }));
  s.addImage(Object.assign(fit(IMG("karte_netz.png"), 6.95, 2.45, 5.7, 4.25, "left"), { shadow: shadow(), altText: "Netz der Recherchekarte" }));
  notes(s, "0:40", "12:40", [
    "Noch ein Unterschied: die Darstellung.",
    "NotebookLM macht eine Mindmap, das ist ein Baum. CATL steht dort viermal, je einmal unter jedem Hersteller.",
    "In meiner Karte ist CATL ein einziger Punkt, an dem alle Hersteller hängen.",
    "Erst so sieht man den gemeinsamen Lieferanten auf einen Blick. Die Mindmap ist zum Lernen gut, für Analyse braucht man das Netz."]);
}

// ---------- 13 Prompting ----------
{
  const s = content("Messen statt raten: drei Prompt-Änderungen");
  kicker(s, "11", "Prompting");
  const cols = [
    ["VERSION 2", K.green, "Die KI machte aus Aufzählungen Beziehungen.", "Nur ausdrücklich genannte Beziehungen zählen.", "7 auf 0", "falsche Verbindungen"],
    ["VERSION 4", K.signal, "Zu viele Vermutungen als Fakten.", "Mehr Regeln dagegen im Prompt.", "schlechter", "30 % statt 64 % korrekt, verworfen"],
    ["VERSION 5", K.green, "Die KI hielt Begriffe wie „Gabelstapler“ für Firmen.", "Nur echte Namen werden Punkte.", "22 auf 7", "falsche Verbindungen"]];
  const cw = (W - 2 * MX) / 3;
  cols.forEach(([v, c, prob, chg, res, lab], i) => {
    const x = MX + i * cw, w = cw - 0.45;
    hline(s, x, 2.0, w, c, 1.5);
    mono(s, v, { x, y: 2.15, w, h: 0.3, color: c, fontSize: 10 });
    mono(s, "PROBLEM", { x, y: 2.6, w, h: 0.25, color: K.faint, fontSize: 8 });
    text(s, prob, { x, y: 2.85, w, h: 0.75, fontSize: 15 });
    mono(s, "ÄNDERUNG", { x, y: 3.7, w, h: 0.25, color: K.faint, fontSize: 8 });
    text(s, chg, { x, y: 3.95, w, h: 0.75, fontSize: 15 });
    mono(s, "ERGEBNIS", { x, y: 4.8, w, h: 0.25, color: K.faint, fontSize: 8 });
    head(s, res, { x, y: 5.05, w, h: 0.7, fontSize: 36, color: c });
    text(s, lab, { x, y: 5.8, w, h: 0.5, fontSize: 13, color: K.muted });
  });
  notes(s, "0:50", "13:30", [
    "Zum Prompting: Ich habe jede Änderung gemessen, statt nach Gefühl zu entscheiden.",
    "Erstes Beispiel: Die KI machte aus Aufzählungen Beziehungen. Eine klare Regel hat das auf null gebracht.",
    "Zweites Beispiel: Mehr Regeln gegen Vermutungen haben das Ergebnis schlechter gemacht. Diese Version habe ich verworfen.",
    "Drittes Beispiel: Die KI hielt Begriffe wie „Gabelstapler“ für Firmen. Mit der Regel „nur echte Namen“ sanken die falschen Verbindungen von 22 auf 7.",
    "Lehre: Mehr Text im Prompt ist nicht automatisch besser. Messen statt raten."]);
}

// ---------- 14 Werkzeuge ----------
{
  const s = content("Sechs Kurswerkzeuge aus drei Bereichen");
  kicker(s, "12", "Kursbezug");
  mono(s, "WERKZEUGE", { x: MX, y: 2.0, w: 4, h: 0.3, color: K.green });
  const tools = [["Claude", "KI-ASSISTENT", "Bauplan"], ["ChatGPT", "KI-ASSISTENT", "Vergleich"],
                 ["OpenAI-API", "AUTOMATISIERUNG", "Kern der App"], ["NotebookLM", "QUELLENRECHERCHE", "Vergleich"],
                 ["Perplexity", "RECHERCHE", "Vergleich"], ["Claude Code", "ENTWICKLUNG", "App gebaut"]];
  tools.forEach(([n, a, d], i) => {
    const y = 2.45 + i * 0.6;
    hline(s, MX, y, 5.5);
    head(s, n, { x: MX, y: y + 0.14, w: 2.0, h: 0.4, fontSize: 17 });
    mono(s, a, { x: 2.75, y: y + 0.2, w: 1.75, h: 0.3, fontSize: 9, color: K.green, charSpacing: 0.5 });
    text(s, d, { x: 4.5, y: y + 0.15, w: 1.7, h: 0.4, fontSize: 14, color: K.muted });
  });
  hline(s, MX, 2.45 + 6 * 0.6, 5.5);
  mono(s, "FACHBEGRIFFE IM PROJEKT", { x: 7.0, y: 2.0, w: 5.6, h: 0.3, color: K.green });
  const terms = [["RAG", "passende Texte suchen"], ["Graphgestützte RAG", "zusätzlich dem Netz folgen"],
                 ["Structured Output", "KI antwortet in festem Format"], ["Halluzination", "Zitat-Gate dagegen"],
                 ["Selection Bias", "Suche bestimmt die Karte"], ["Automation Bias", "zu viel Vertrauen in die Karte"]];
  terms.forEach(([n, d], i) => {
    const y = 2.45 + i * 0.6;
    hline(s, 7.0, y, 5.63);
    head(s, n, { x: 7.0, y: y + 0.14, w: 2.6, h: 0.4, fontSize: 16 });
    text(s, d, { x: 9.65, y: y + 0.16, w: 3.0, h: 0.4, fontSize: 13, color: K.muted });
  });
  hline(s, 7.0, 2.45 + 6 * 0.6, 5.63);
  notes(s, "0:30", "14:00", [
    "Aus dem Kurs habe ich sechs Werkzeuge aus drei Bereichen genutzt: KI-Assistenten, Automatisierung und Recherche.",
    "Gebaut habe ich mit Claude Code: Die KI schreibt den Code, ich plane, entscheide und prüfe.",
    "In der App selbst arbeitet die OpenAI-API.",
    "Die Fachbegriffe stecken direkt im Projekt, rechts jeweils in einem Satz."]);
}

// ---------- 15 Grenzen ----------
{
  const s = content("Was die Karte nicht kann");
  kicker(s, "13", "Grenzen und Biases");
  mono(s, "GRENZE", { x: MX, y: 1.95, w: 3, h: 0.3, color: K.green });
  mono(s, "BEISPIEL", { x: 4.0, y: 1.95, w: 4, h: 0.3, color: K.green });
  mono(s, "GEGENMITTEL", { x: 8.6, y: 1.95, w: 4, h: 0.3, color: K.green });
  [["Selection Bias", "Die Karte zeigt nur, was die Suche findet. Andere Suchbegriffe, andere Karte.", "Quellen offen zeigen, weitere Runde starten"],
   ["Automation Bias", "Eine saubere Karte wirkt wahrer, als sie ist.", "KI-Prüfung, gelbe Warnung, Mensch entscheidet"],
   ["Lücken", "Der Vertrag Tesla und EVE Energy stand im Text, fehlt aber auf der Karte.", "„Keine Verbindung“ heißt nur: nicht gefunden"],
   ["Datenschutz", "Textabschnitte gehen an eine US-API.", "Nur öffentliche Quellen, lokales Modell als nächster Schritt"]].forEach(([g, b, m], i) => {
    const y = 2.35 + i * 1.0;
    hline(s, MX, y, W - 2 * MX, i === 0 ? K.ink : K.rule);
    head(s, g, { x: MX, y: y + 0.2, w: 3.1, h: 0.45, fontSize: 19 });
    text(s, b, { x: 4.0, y: y + 0.18, w: 4.3, h: 0.8, fontSize: 14 });
    text(s, m, { x: 8.6, y: y + 0.18, w: 4.0, h: 0.8, fontSize: 14, color: K.green });
  });
  hline(s, MX, 6.35, W - 2 * MX);
  notes(s, "0:50", "14:50", [
    "Die Karte hat Grenzen, und die sage ich offen.",
    "Sie zeigt nur, was die Suche findet. Andere Suchbegriffe, andere Karte. Das ist Selection Bias.",
    "Eine saubere Karte wirkt wahrer, als sie ist. Dagegen helfen die KI-Prüfung und die Entscheidung durch den Menschen.",
    "Manches übersieht die KI: Ein Vertrag zwischen Tesla und EVE Energy stand im Text, fehlt aber auf der Karte.",
    "Und Datenschutz: Textabschnitte gehen an eine US-API. Deshalb nur öffentliche Quellen."]);
}

// ---------- 16 Sicherheit ----------
{
  const s = content("Sicher im Inhalt und im Betrieb");
  kicker(s, "14", "Sicherheit");
  const col = (x, label, items) => {
    mono(s, label, { x, y: 2.0, w: 5.5, h: 0.3, color: K.green });
    items.forEach(([h, t], i) => {
      const y = 2.5 + i * 1.3;
      badge(s, i + 1, x, y + 0.05, label.startsWith("INHALT") ? K.signal : K.green, 0.5);
      head(s, h, { x: x + 0.7, y, w: 4.8, h: 0.45, fontSize: 21 });
      text(s, t, { x: x + 0.7, y: y + 0.48, w: 4.8, h: 0.7, fontSize: 14, color: K.muted });
    });
  };
  col(MX, "INHALT: GEGEN FEHLINFORMATION", [["Zitat-Gate", "Zitat muss wörtlich in der Quelle stehen."],
    ["KI-Prüfung", "Trägt das Zitat die Aussage? Sonst gelbe Warnung."], ["Mensch entscheidet", "Bestätigen oder verwerfen, je Verbindung."]]);
  col(7.0, "BETRIEB", [["Login", "Zugang nur mit Passwort."],
    ["Kostenbremsen", "0,25 $ je Recherche, 5 $ insgesamt."], ["Geprüfter Code", "Zwei Code-Reviews, über 220 Tests."]]);
  notes(s, "0:40", "15:30", [
    "Zur Sicherheit zwei Ebenen.",
    "Inhaltlich: Das Zitat-Gate prüft, ob das Zitat existiert. Die KI-Prüfung, ob es die Aussage trägt. Und am Ende entscheidet der Mensch.",
    "Im Betrieb: Die App ist passwortgeschützt, und Kostenbremsen verhindern teure Ausreißer.",
    "Beim Laden von Webseiten sind interne Adressen gesperrt, damit niemand den Server missbrauchen kann.",
    "Der Code wurde zweimal geprüft und hat über 220 automatische Tests."]);
}

// ---------- 17 Anwendung ----------
{
  const s = content("Schneller zur prüfbaren Übersicht");
  kicker(s, "15", "Anwendung im Unternehmen");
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
  [["2 bis 7 Cent", "je Recherche"], ["≈ 2 $", "Modellkosten der Entwicklung"], ["Pipeline", "kein Agent, wiederholbar"]].forEach(([v, l], i) => {
    const x = MX + i * cw;
    head(s, v, { x, y: 4.95, w: cw - 0.4, h: 0.8, fontSize: 40, color: K.deep });
    text(s, l, { x, y: 5.8, w: cw - 0.6, h: 0.5, fontSize: 16, color: K.ink });
  });
  notes(s, "0:30", "16:00", [
    "Wo hilft das im Unternehmen?",
    "Im Einkauf: Wer hängt an wem, welcher Lieferant ist ein Risiko?",
    "In Strategie und bei Übernahmen: Wer arbeitet mit wem, wem gehört was?",
    "Der Wert: schneller zu einer Übersicht, die man prüfen kann. Und das für ein paar Cent."]);
}

// ---------- 18 Fazit ----------
{
  const s = pres.addSlide({ masterName: "NACHT" });
  kicker(s, "16", "Fazit", true);
  mono(s, "ANTWORT AUF DIE LEITFRAGE", { x: MX, y: 1.2, w: 6, h: 0.3, color: K.faint });
  head(s, "Der Graph schlägt einfaches RAG, wenn Verbindungen über Dritte laufen.", { x: MX, y: 1.6, w: 11.6, h: 1.4, fontSize: 38, color: K.plane, lineSpacingMultiple: 1.05 });
  text(s, "Finden können starke Werkzeuge viel. Prüfbar macht es erst der Beleg je Verbindung.", { x: MX, y: 3.15, w: 11.6, h: 0.6, fontSize: 21, color: K.signalBright, italic: true });
  hline(s, MX, 4.2, W - 2 * MX, "3A4540");
  mono(s, "WAS ICH GELERNT HABE", { x: MX, y: 4.45, w: 6, h: 0.3, color: K.mint });
  text(s, "Beim Vibe-Coding war meine wichtigste Aufgabe nicht das Bauen, sondern klar zu sagen, was nicht passt, und jedes Ergebnis zu testen.",
    { x: MX, y: 4.85, w: 6.4, h: 1.6, fontSize: 17, color: K.paper, lineSpacingMultiple: 1.15 });
  mono(s, "ALS NÄCHSTES", { x: 8.0, y: 4.45, w: 4.6, h: 0.3, color: K.mint });
  ["Bewertung durch Menschen", "Fehlende Verbindungen nachziehen", "Lokales Modell für vertrauliche Daten"].forEach((t, i) => {
    mono(s, String(i + 1).padStart(2, "0"), { x: 8.0, y: 4.9 + i * 0.55, w: 0.5, h: 0.3, color: K.signalBright, fontSize: 11 });
    text(s, t, { x: 8.5, y: 4.85 + i * 0.55, w: 4.2, h: 0.45, fontSize: 16, color: K.paper });
  });
  notes(s, "0:50", "16:50", [
    "Meine Antwort auf die Leitfrage: Der Graph schlägt einfaches RAG, wenn Verbindungen über Dritte laufen.",
    "Finden können starke Werkzeuge heute viel. Prüfbar wird es erst mit einem Beleg je Verbindung.",
    "Gelernt habe ich: Beim Vibe-Coding war meine Aufgabe, klar zu sagen, was nicht passt, und alles zu testen.",
    "Als Nächstes: Bewertung durch Menschen, fehlende Verbindungen nachziehen, ein lokales Modell für vertrauliche Daten."]);
}

// ---------- 19 Schluss ----------
{
  const s = pres.addSlide({ masterName: "DUNKEL" });
  s.addImage(Object.assign(fit(IMG("netz_marke_dunkel.png"), 4.6, -0.2, 9.2, 7.9), { altText: "Netz im Hintergrund" }));
  head(s, "Danke.", { x: MX, y: 2.0, w: 6, h: 1.3, fontSize: 80, color: K.plane });
  head(s, "Fragen?", { x: MX, y: 3.35, w: 6, h: 0.9, fontSize: 44, color: K.mint });
  mono(s, "RECHERCHE.TD-SUNDERMEYER.DE", { x: MX, y: 5.4, w: 6, h: 0.3, fontSize: 11, color: K.mint });
  mono(s, "TIMO DORIAN SUNDERMEYER", { x: MX, y: 5.8, w: 6, h: 0.3, fontSize: 11, color: K.faint });
  notes(s, "0:10", "17:00", [
    "Danke. Ich freue mich auf eure Fragen.",
    "Reserve: 20 Pipeline, 21 Antwort mit Pfaden, 22 Lagebild. Sicherheit ist Folie 16."]);
}

// ---------- Reserve ----------
[["pipeline.png", "Pipeline-Anzeige während einer Recherche", "Rückfall, falls die Live-Recherche hakt."],
 [SHOT("11_antwort_pfade.png"), "Antwort mit Pfaden auf der Karte", "Rückfall für die Frage in der Demo."],
 [SHOT("17_lagebild.png"), "Lagebild der Tiefen-Recherche", "Rückfall für das Lagebild in der Demo."]].forEach(([f, t, n], i) => {
  const s = content(t);
  kicker(s, "R" + (i + 1), "Reserve");
  s.addImage(Object.assign(fit(f.includes(path.sep) ? f : IMG(f), MX, 2.0, W - 2 * MX, 4.7), { shadow: shadow(), altText: t }));
  s.addNotes(n);
});

(async () => {
  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  console.log("geschrieben:", OUT);
})();
