# Folien für Gamma: Recherchekarte

Stand 05.10.2026. 14 Folien, ca. 20 Minuten, davon Folie 5 Live-Demo (5 bis 6 Minuten). Folien sind durch `---` getrennt. Pro Folie: Titel, Stichpunkte, Bild, Sprechtext. Den Sprechtext in Gamma in die Notizen legen, nicht auf die Folie. Alle Zahlen stammen aus `docs/praesentation.md`, `docs/spickzettel.md`, `docs/eval_v2.md`, `docs/eval_v3.md`, `docs/qualitaet.md`, `docs/prompts.md` und `docs/fehler.md`. Bilder liegen in `docs/screenshots/`. Offene Stellen: „[Dorian ergänzen]“.

---

# Recherchekarte

- Aus vielen Quellen eine belegte, zusammenhängende Karte
- Abschlussprojekt Modul KI-Analyst
- Timo Dorian Sundermeyer, 09.10.2026

Bild: `08_kernnetz_legende.png` (Kernnetz mit Legende als Titelbild)

Sprechtext: Ich zeige heute die Recherchekarte. Sie macht aus vielen Quellen eine Karte, bei der jede Verbindung einen Beleg hat. Am Ende steht die Frage, wann das besser ist als gewöhnliche KI-Suche und wann es nur Aufwand ist.

---

# Problem und Idee

- KI-Antworten sind schnell, aber nicht prüfbar
- Jede Folgefrage beginnt bei null
- Indirekte Verbindungen über Dritte bleiben unsichtbar
- Test ohne Quellen: nur ein Drittel der Aussagen belegbar, 3 von 5 Links tot
- Prinzip: keine Aussage ohne Beleg, wie in Projekt 1 (Make) und 2 (n8n)
- Leitfrage: Wann hilft graphgestützte Suche gegenüber RAG?

Bild: Screenshot der ChatGPT-Antwort zur Batterie-Frage, Fließtext ohne Belege [Dorian ergänzen, Aufnahme selbst machen]

Sprechtext: Ein Chatbot antwortet flüssig, aber ich kann nicht nachprüfen, welche Verbindung auf welcher Quelle beruht. Wer wissen will, wie zwei Firmen über Dritte zusammenhängen, bekommt oft nur „keine direkte Beziehung“. Ich habe das gemessen: Ohne Recherche war nur etwa ein Drittel der Modellaussagen durch meine Quellen gedeckt, zehn Prozent widersprachen ihnen, etwa CATL und BYD als „frühere“ Tesla-Lieferanten, obwohl beide aktuell liefern, und von fünf genannten Links liefen drei ins Leere (`docs/baseline.md`). Mein Bewerbungsassistent in Make und PROVENANCE in n8n folgen schon dem Prinzip „keine Aussage ohne Beleg“. Hier übertrage ich es auf Recherche, als eigenen Code.

---

# So funktioniert es

- Sechs feste Schritte, kein Agent
- Suche, Seiten laden, Abschnitte bilden
- Extraktion mit wörtlichem Zitat
- Prüfung, Zusammenführung, Karte
- Danach Folgefragen und Pfadsuche

Bild: Pipeline-Diagramm aus `docs/architektur.md` (Mermaid rendern, Zuordnung zu Screenshot `01_uebersicht_batterie.png` als Alternative)

Sprechtext: Die App ist eine feste Pipeline. Kein Modell wählt Werkzeuge, das ist günstiger und reproduzierbar. Jede Beziehung entsteht mit einem wörtlichen Zitat aus der Quelle. Danach prüft ein Gate das Zitat, und gleiche Firmen werden zu einem Knoten zusammengeführt.

---

# Live-Demo

- Batterie-Frage: Wer beliefert VW, BMW, Mercedes-Benz, Tesla?
- Karte, Kante mit Zitat, Firmenübersicht
- Vergleich RAG gegen Graph: BMW und Volkswagen
- Verbindung finden, Zeitfilter, Quellen
- Rückfall: Screenshots 06, 11, 05

Bild: `06_neue_recherche.png` (Rückfall), `07_erweitert.png`

Sprechtext: Jetzt zeige ich es live, Ablauf nach Spickzettel (`docs/spickzettel.md`), Demo-Untersuchung 28. Ich starte eine Recherche und öffne die fertige Karte. Dann klicke ich eine Kante an, stelle den Vergleich RAG gegen Graph und suche eine Verbindung. Wenn das Netz hakt, zeige ich die Screenshots.

---

# Evidenz-Gate und seine Grenze

- Gate prüft: Zitat steht im Abschnitt, beide Firmen kommen vor
- Reine Funktion ohne Modell, 14 Tests
- Aber: nur 64 % der „belegt“-Kanten inhaltlich getragen
- „Wörtlich belegt“ heißt nicht „wahr“
- Lösung: Gate 2 prüft den Inhalt mit nano, erkennt 14 von 15 schlechten Kanten
- Mensch bestätigt oder verwirft, gegen Automation Bias

Bild: `09_kante_klartext.png`

Sprechtext: Das Gate garantiert, dass das Zitat in der Quelle steht, nicht dass es die Beziehung trägt. Ein KI-Richter fand bei „belegt“ 14 von 22 Kanten inhaltlich getragen, das sind 64 Prozent. Genau das ist die Gefahr des Automation Bias, deshalb gibt es den Status „unscharf“ und die Entscheidung durch den Menschen. Darauf habe ich eine zweite Prüfung gebaut: nano liest jede Kante noch einmal und sagt, ob das Zitat sie trägt. Gegen den Richter erkannte es 14 von 15 schlechten Kanten und verwarf keine gute, für etwa 2 bis 3 Cent je Untersuchung. Im Demo-Pfad trägt der Weg über CATL voll, der über Samsung SDI nur teilweise. Beides sind Stichproben mit KI-Bewertung, kein Beweis.

---

# Eine zusammenhängende Karte

- Eine Firma, viele Namen: „VW“, „Volkswagen“, „Volkswagen-Konzern“
- Erst Regeln, dann kleines Modell, dann Schutz im Code
- Untersuchung 28: Vernetzung 72,7 % auf 75,7 %
- Inseln entstehen auch, weil Quellen nichts voneinander wissen
- Kernnetz zeigt das Wesentliche, Inseln eingeklappt

Bild: `01_uebersicht_batterie.png` (vorher) neben `08_kernnetz_legende.png` (Kernnetz)

Sprechtext: Ohne Entitätsauflösung zerfällt die Karte, weil dieselbe Firma unter mehreren Namen steht. Die Zusammenführung kostet etwa 0,1 Cent je Untersuchung. Ehrlich gesagt bewegt sie die Vernetzung bei meinen Testdaten nur wenig, von 72,7 auf 75,7 Prozent. Ohne sie gäbe es aber gar keine Pfade zwischen den Firmen.

---

# RAG gegen Graph

- Frage: Wie hängen BMW und Volkswagen zusammen?
- RAG: „keine direkte Beziehung“
- Graph: zwei belegte Pfade über CATL und Samsung SDI
- V3: RAG verneinte BMW und Tesla, Graph fand CATL
- Aber etwa 1,6 Mal teurer, bei Einzelfakten gleich gut

Bild: `05_vergleich.png` und `11_antwort_pfade.png`

Sprechtext: RAG sucht Textstellen, der Graph folgt Kanten und findet den Umweg über einen gemeinsamen Lieferanten. Das war bei BMW und Volkswagen so und in der zweiten Auswertung bei BMW und Tesla. Bei Einzelfakten und Fehlt-Fällen sind beide gleich gut, der Graph kostet 0,81 statt 0,51 Cent je Frage. Je 6 Fragen und Selbstbewertung der KI, also ein gut gestützter Hinweis, kein Beweis.

---

# Prompting: Vorher und Nachher

- Extraktion V1 auf V2: 7 Aufzählungskanten auf 0
- Suche S-V1 auf S-V2: TSMC 0 auf 45 Kanten, Kamerasensoren 6 auf 50
- Antwort A-V4: Graph findet Pfade, die RAG verneint
- Extraktion V4 mit mehr Regeln: nur noch 30 % statt 64 % getragen
- Lehre: mehr Regeln machten es schlechter

Bild: Ausschnitt Prompt-Versionslog aus `docs/prompts.md` (18 Einträge in 5 Familien) [Dorian ergänzen, Ausschnitt erstellen]

Sprechtext: Ich habe 18 Prompt-Versionen in fünf Familien geführt, zu jeder Änderung steht Problem und Zahl danach. Der überraschendste Fall war Extraktion V4: Mehr Regeltext gegen Spekulation machte die Qualität schlechter, 30 statt 64 Prozent getragen. Bei kleinen Modellen ist mehr Regeltext nicht automatisch besser, deshalb habe ich V4 verworfen.

---

# Messen vor Einschalten

- Lückenprüfung: +11 Kanten, aber +62 % Kosten
- Dazu zerfiel die Karte stärker, deshalb aus
- Mehr Abschnitte je Quelle: gemessen, verworfen
- Vorfilter an: 0 Hauptkanten verloren
- Was ein Prompt allein nicht hält, gehört in den Code

Bild: Tabelle „eingeschaltet / bleibt aus“ als einfache Grafik (Quelle: `docs/praesentation.md`, Abschnitt Messen vor Einschalten)

Sprechtext: Mehrere Ideen sahen gut aus und wurden erst nach einer Messung bewertet. Die Lückenprüfung fand elf Kanten mehr, kostete aber 62 Prozent mehr und machte die Karte zerstückelter, also bleibt sie aus. Eingeschaltet habe ich nur, was die Messung trug. Die Zusammenführung wurde erst stabil, als zum Prompt ein Schutz im Code kam.

---

# Tools und Fachbegriffe

- Claude (Konzept), Claude Code mit Unteragenten (Bauen)
- NotebookLM, Perplexity, ChatGPT (Vergleich), Gamma (Folien)
- Make und n8n aus Projekt 1 und 2
- RAG, Embedding, Structured Output, Halluzination
- Entitätsauflösung, Evidenz-Gate, Selection und Automation Bias

Bild: Tabelle Tool, Kursbereich, Einsatz [Dorian ergänzen, Zuordnung zu den 3 Kursbereichen aus der Kursliste einsetzen]

Sprechtext: Für das Projekt habe ich mehr als fünf Werkzeuge genutzt, zugeordnet zu den Kursbereichen [Dorian ergänzen]. Wichtig ist mir die Abgrenzung: Claude Code mit Unteragenten habe ich zum Bauen genutzt, die App selbst ist eine Pipeline und kein Agent. Die Fachbegriffe habe ich am Projekt angewendet, zum Beispiel Halluzination mit dem Gate als Gegenmittel.

---

# Kosten und Betrieb

- 2 bis 7 Cent je Recherche, 0,5 bis 0,9 Cent je Frage
- Gesamte Entwicklung: 1,35 USD bei 1268 Modellaufrufen
- Kostenbremse: 0,25 USD je Untersuchung, 5 USD global
- Server und Datenbank in der EU (Hetzner)
- Fragen und Textabschnitte gehen an die US-API

Bild: Schema Server (EU) und OpenAI-API (USA) mit Datenfluss [Dorian ergänzen, einfache Skizze]

Sprechtext: Die Kosten sind klein, die gesamte Entwicklung lag bei 1,35 Dollar. Offen sage ich, dass der Server zwar in der EU steht, Fragen und Abschnitte aber an die OpenAI-API in den USA gehen. Deshalb nutze ich nur öffentliche Quellen. Für vertrauliche Daten bräuchte es ein lokales oder EU-Modell, das ist nicht umgesetzt.

---

# Reflexion: Chancen und Grenzen

- Chance: jede Kante mit Zitat, Quelle und Abschnitt prüfbar
- Chance: indirekte Verbindungen, Karte wächst mit
- Grenze: Extraktion übersieht Kanten, „keine Verbindung“ ist nicht „keine“
- Grenze: Quellen nur öffentlich und nach Suche ausgewählt
- Anwendung: Lieferantenrisiko, Wettbewerbsanalyse, Due Diligence

Bild: `12_vorschlagsfragen.png` oder `10_firma_uebersicht.png`

Sprechtext: Die Chance ist Prüfbarkeit statt Vertrauen. Die Grenzen sind konkret: Die Extraktion übersieht Kanten, und die Suche bildet nur ab, was Nachrichten schreiben, das ist Selection Bias. Im Betrieb sehe ich Lieferantenrisiko im Einkauf, Wettbewerbsanalyse und Due Diligence [Dorian bewertet Realitätsnähe]. Voraussetzung ist immer, dass ein Mensch Kanten bestätigt oder verwirft.

---

# Weiterentwicklung und Lernentwicklung

- Fehlende Kanten gezielt nachziehen, nur für Paare ohne Pfad
- Bewertung durch Menschen statt durch eine KI
- Untersuchungen löschen, Typzuordnung stabilisieren
- Lernen: [Dorian ergänzen]
- Leitfragen: Was konnte ich vor Make nicht? Make, n8n, eigener Code: Unterschied?

Bild: Zeitleiste Projekt 1 (Make), 2 (n8n), 3 (eigener Code) [Dorian ergänzen]

Sprechtext: Als Nächstes würde ich Kanten nachziehen, die im Text stehen und der Extraktion fehlen, aber nur für Paare ohne Pfad, weil die Lückenprüfung für alles 62 Prozent mehr kostete. Außerdem sollte ein Mensch statt einer KI bewerten. Zu meiner Lernentwicklung sage ich: [Dorian ergänzen: welcher Fehler mich am meisten überrascht hat, was ich beim nächsten Mal zuerst prüfe, was ich vor Projekt 1 nicht konnte].

---

# Einordnung ins KI-Umfeld

- Modell, Plattform, Werkzeug, Infrastruktur: fünf Ebenen benannt
- Graphgestützte RAG, einfache Variante, nicht Microsoft GraphRAG
- Kein Modell trainiert, nur Prompts, Schemas und Code
- Datenschutzampel grün: nur öffentliche Quellen
- Vergleich NotebookLM, Perplexity, ChatGPT: [Dorian ergänzen]

Bild: Ebenen-Grafik (gpt-5.4-nano und mini, OpenAI API, Recherchekarte, Hetzner) [Dorian ergänzen, einfache Skizze]

Sprechtext: Ich ordne das Werkzeug in fünf Ebenen ein, Modell, Plattform, Werkzeug und Infrastruktur, und nenne klar, dass es kein Agent und keine Umsetzung von Microsoft GraphRAG ist. Der eigene Mehrwert gegenüber NotebookLM, Perplexity und ChatGPT ist die Zitatprüfung, die Entscheidung durch den Menschen und die zusammenhängende Karte mit Pfaden. Was der Vergleich konkret ergab: [Dorian ergänzen].

---

# Fazit

- Graph hilft bei Verbindungen über mehrere Stationen
- Bei Einzelfakten gleich gut, aber teurer
- Gut gestützter Hinweis, kein Beweis
- Kernsatz: keine Aussage ohne Beleg, und der Mensch prüft
- Fragen?

Bild: `03_antwort_auf_karte.png` (Pfade BMW und Volkswagen auf der Karte)

Sprechtext: Zur Leitfrage: Graphgestützte Suche hilft, wenn eine Frage über mehrere Stationen oder einen gemeinsamen Lieferanten läuft, bei Einzelfakten bringt sie nicht mehr und kostet etwa das 1,6-Fache. Sie ist nur so gut wie die extrahierten Kanten. Mein Kernsatz bleibt: keine Aussage ohne Beleg, und der Mensch prüft den Beleg. Danke, ich freue mich auf Ihre Fragen.
