# Übergabe Recherchekarte

Stand: 2026-10-06 abends | Zuletzt: Claude Code (Opus als Planer, Arbeit über Sonnet- und Haiku-Unteragenten)

## Zustand
- Etappen 0 bis 3 fertig, alle „Kann“-Funktionen fertig (Kanten bestätigen/verwerfen, Filter inkl. „Knoten ohne Kante ausblenden“, Widersprüche, Weiterrecherche vorbefüllen).
- Etappe 4 erledigt: **live unter https://recherche.td-sundermeyer.de** (Basic Auth, Coolify-App `whxa3dhtv8gsjs8eabv6iab1`, Volume `/data`). Drei Demo-Untersuchungen importiert. Jeder Push auf `main` deployt automatisch.
- Etappe 5: Auswertung RAG gegen Graph für alle drei Demo-Themen fertig (`docs/eval_batterie.md`, `eval_tsmc.md`, `eval_kamera.md`, Übersicht und Antwort auf die Leitfrage in `docs/eval_uebersicht.md`). Dorian muss nur noch die Spalte „Dorian“ bewerten.
- Etappe 6 vorbereitet: `README.md`, `docs/architektur.md` (Mermaid), `docs/praesentation.md` (Foliengliederung, Kennzahlen, Demo-Drehbuch, Reflexion, Vergleichsanleitung), Screenshots in `docs/screenshots/`.
- Demo-Kandidaten in `demo/` (Batterie ID 17, TSMC ID 8, Kamera ID 14) als JSON zum Import, Übersicht in `demo/README.md`.
- Tests: 155 Unit-Tests grün, E2E 14 Schritte grün, E2E-Klicktest (Playwright mit Edge, 8 Schritte) grün, alle Tests auch unter Python 3.12.

## Nacht 04./05.10.: was dazukam
- Klicktest der Oberfläche, Darstellung bei dichten Graphen verbessert (Kantenlabels nur bei Hover/Auswahl).
- Code-Review (Sicherheit, Robustheit) mit 13 Funden, alle behoben: SSRF-Schutz beim Abruf, 3-MB-Grenze, Zeitlimits, hängende Untersuchungen nach Neustart, Import nur feste Spalten, nur 1 Recherche gleichzeitig, Kosten sofort protokolliert, Auth-Pflicht im Container, keine stillen Leerergebnisse, keine Key-Fragmente in Fehlertexten. Details `docs/fehler.md`.
- Suche verbessert: SearXNG-Kategorie News zuerst, Shops/Startseiten gefiltert, kurze Suchanfragen (Suchprompt V2), vom Modell ergänzte Namen werden im Code gestrichen (Selection Bias). Kamera 6 → 50 Kanten, Batterie 26 → 43.
- Extraktions-Prompt V3 (Zeitbezug, Richtung gehoert_zu).

## Tag 2 (05.10. früh): was dazukam
- Dockerfile-Fehler gefunden und behoben (wörtliches `\n` im ENV-Block hätte den Build gebrochen), Test dafür.
- Qualitätsprobe mit KI-Richter (`docs/qualitaet.md`): „belegt“ heißt Zitat existiert, inhaltlich getragen 64 %, unscharf 0 von 11. Hinweis dazu jetzt in der Legende der Oberfläche.
- Modellvergleich nano gegen mini, Prompt V4 gemessen und verworfen (schlechter), V3 bleibt aktiv.
- Belastungsproben (`docs/smoke.md`), daraus: doppelt so viele Kandidaten abrufen, erste n ladbare nehmen; msn.com gefiltert (Lidar-Frage 2 → 8 Quellen).
- Deployment-Klickanleitung `docs/deployment.md`.

## 05.10. Vormittag: Deployment und Verbesserungen nach Dorians Live-Test
- A-Record, GitHub-Zugriff, Coolify-App per API angelegt, Geheimnisse und Volume von Dorian, Deploy. `curl` im Image für den Healthcheck.
- Oberfläche komplett neu gestaltet (Modal für neue Recherche, Kennzahl-Kacheln, Filter-Popover, Suche und Zoom auf der Karte, RAG/Graph/Vergleich, Verweis-Chips).
- Antwort-Prompt V3/V3.1 (Kurzantwort, Belege, Nicht belegt), Graph-Kontext gedeckelt, Suchprompt S-V3 (Beziehungswort und Gegenstand), Vergleichstests gefiltert.
- Folgefragen: Hinweis „durchsucht nur geladene Quellen“, Knopf „Dazu neu recherchieren“.

## 05.10. Nachmittag: zusammenhängende Karte (Planänderung durch Dorian)
- Phase A: Entitäten zusammenführen (`app/resolve.py`, Regeln plus LLM R-V2), Untersuchung erweitern (`/extend`, Rechercheschritte, step_id), Pfadsuche im Modus Graph (`find_paths`, `/path`), Antwort-Prompt A-V4/A-V4.1.
- Phase B: Antwort auf der Karte (Fokus-Modus mit Pfaden), Verbindung finden, Zur Karte hinzufügen, Kachel Vernetzung, zentrale Akteure, Hub-Namen immer sichtbar.
- Phase C: `docs/eval_v2.md` (Graph 4 korrekt / 2 teilweise / 0 falsch, RAG 3/2/1; indirekte Verbindung BMW–VW nur im Graph), Präsentationsmaterial und Screenshots `docs/screenshots/01..07`.
- Messung Vernetzung Batterie: vorher 72,7 % im größten Netz (9 Inseln), jetzt 91 % (3 Inseln) bei gleichen Quellen. Vorfilter 5 statt 3 Abschnitte verworfen.
- Politur 05.10. abends: Reiter „Quellen“ (Belege je Quelle, Klick hebt Kanten hervor), Bericht als Markdown (`/report`), Kurzhilfe, Leerzustand mit Beispielfragen, Tastenkürzel (/, Esc, N), 8 Extraktions-Worker (ca. 11 % schneller). Lückenprüfung gemessen (+62 % Kosten, Karte zerstückelter), Standard aus (`GAP_CHECK=0`).
- Tests: 168 Unit-Tests, 19 E2E-Schritte grün. Ein E2E-Lauf hing einmal (vermutlich echter OpenAI-Aufruf in test_05), Wiederholung grün.
- Runde 05.10. spätabends (nach Dorians Kritik „Knäuel, Antworten, Belege, Legende“): Kernnetz-Ansicht (größtes Netz plus Firmen aus der Frage, Inseln einklappbar), Bündel für viele Einzelprodukte an einer Firma, feste Legende am Kartenrand, Kante in Klartext („CATL liefert an BMW“, „Wörtlich belegt in 5 Quellen“, Zitat mit hervorgehobenen Namen), Firmen-Kurzübersicht („Bezieht von …“), Antwortkarte mit großer Kurzantwort und Vorschlagsfragen. Backend: Relevanz je Firma/Kante, `PREFILTER_MIN_SIM=0.35`, `/suggestions`, `summary`. Antwort-Prompt A-V4.2. E2E-Hänger war Test-Artefakt (Playwright serialisierte Cytoscape-Objekt), behoben. Screenshots `docs/screenshots/08..12`.
- Tests: 178 Unit-Tests, 25 E2E-Schritte grün (zwei Läufe).
- Nacht 05./06.10.: Code-Review (11 Funde, alle relevanten behoben), Zeitfilter „Alle/Aktuell/Früher/Offen“, Fortschrittsbalken mit Prozent und Restzeit, verständliche Fehlermeldungen (`friendlyError`), Bedienbarkeit (aria, Fokus, Kontrast), Zusammenführung R-V3 mit Schutzregel (Werke und Mutter/Tochter bleiben getrennt), Vorfilter-Rückfall, schnellere Ladefunktion. Finale Demo 35 und Auswertung V3 (`docs/eval_v3.md`). **Spickzettel `docs/spickzettel.md`** mit Demo-Ablauf auf Untersuchung 28 (Export `demo/demo_batterie_karte.json`, auf der Live-Seite vorher importieren).
- Tests: 185 Unit-Tests, 32 E2E-Schritte grün.
- 06.10. Morgen: **Gate 2** (inhaltliche Prüfung mit nano, `app/verify.py`, `VERIFY=1`): erkennt 14 von 15 schlechten Kanten, verwirft 0 von 14 guten, 2 bis 3 Cent je Untersuchung. **Vergleich ohne Quellen** (`docs/baseline.md`): nur ca. 1/3 der Modellaussagen belegbar, 3 von 5 Links tot. **Wow-Runde:** „Antwort abspielen“ (Story-Modus Station für Station), „Überraschende Verbindungen“, Kantendicke nach unabhängigen Domains, neue Startseite mit Beispielnetz, Gate-2-Plaketten und Filter „Nur inhaltlich tragende“. Folientexte für Gamma `docs/folien_gamma.md`. Screenshots 13 bis 16.
- Tests: 191 Unit-Tests, 38 E2E-Schritte grün.
- Wow-Runde am 06.10. morgens deployt.
- 06.10. abends (nach Dorians Kritik: Kanten „trägt nicht“, Antworten nicht direkt, Modi unklar, kein großes Netz): **Tiefe Recherche** (Tiefe 1 bis 3, automatische Erweiterungsrunden, Demo `demo/demo_tief.json`: 212 Kanten, 94,8 % im größten Netz, 13,7 Cent), **Untersuchungen löschen** (DELETE plus Dialog), **Antwort-Prompt A-V5** (direkte Kurzantwort, Kontext in Klartext), Ansicht **„Verlässlich“** als Standard (blendet von Gate 2 verworfene Kanten aus, Zähler), **Moduskarten** mit Beispiel („Dem Netz folgen / Textstellen suchen / Beides vergleichen“), „× Antwort schließen“ plus Esc, **Dunkelmodus**, Legende 50 % größer.
- Tests: 202 Unit-Tests, 44 E2E-Schritte grün. Commit `7f2e36d`, mit Dorians Freigabe deployt.
- 06.10. spätabends: **Extraktion V5** (nur Eigennamen, keine Wettbewerberlisten; gemessen mit Gate 2 auf gleichen Abschnitten: Küche 14 → 4, Batterie 22 → 7 nicht getragene Kanten, `scripts/extract_compare.py`), **Lagebild** (`app/briefing.py`, Knopf oben, Kernaussagen mit Belegpflicht, ca. 1 Cent, Cache je Kartenstand, auch im Bericht), **„Jetzt prüfen“** (Gate 2 nachträglich für alte Untersuchungen, live haben 1 bis 7 noch keine Prüfung), **„Nur Firmen“**. 215 Unit-Tests, 48 E2E-Schritte grün. Commit `359783b`, deployt. Screenshots 17 bis 21.
- 06.10. Nacht: **Zeitraffer** (Karte wächst Schritt für Schritt), **„Quelle öffnen“ markiert das Zitat** (Text-Fragment-Link), **Karte als PNG** (Export-Menü, für Folien). **Code-Review** mit 12 Funden, relevante behoben: Sperre je Untersuchung gegen Doppelkosten, Schutz gegen Anfragen fremder Seiten (403), genauere Lagebild-Signatur, strengere Belegprüfung, robustes Verify, `MAX_DEEP_COST_USD` 0,60 (Details `docs/fehler.md`). 224 Unit-Tests, 52 E2E-Schritte grün. Screenshots 22, 23.
- 06.10. Nacht, später: **Präsentationsmodus** (Taste P: Liste eingeklappt, größere Schrift und Beschriftungen für den Beamer) und **Pipeline-Anzeige** während der Recherche (8 Stationen mit Erklärzeile, Zahlen, Runde bei Tiefe; neuer Fortschrittstext für das Zitat-Gate). 225 Unit-Tests, 55 E2E-Schritte grün. Screenshots 24, 25.
- **Folien (PowerPoint):** `docs/folien/Recherchekarte.pptx`, 13 Folien plus 4 Backup, 20 Minuten, Design wie die App, Sprechernotizen je Folie, Platzhalter für Dorian orange markiert. Neu bauen mit `.venv\Scripts\python -m scripts.build_slides` (braucht `python-pptx`, nicht in requirements.txt). Achtung: Neu bauen überschreibt Dorians Änderungen in der Datei.
- **Folien v2 (07.10.):** `docs/folien/Recherchekarte_v3.pptx` (aktuell; v2 ohne neue App-Folie), neues Design nach Dorians Landingpage (Papierton, Grün, Rostorange; Bricolage Grotesque, Source Serif 4, JetBrains Mono), 15 Folien plus 4 Reserve. Bau mit pptxgenjs: `cd scripts/slides` dann `npm install` und `npm run build`. Netzbild in Markenfarben: `export_net.py` (Positionen aus der App) und `render_net.py`. Schriften liegen in `docs/folien/fonts` und sind auf Dorians Laptop für seinen Benutzer installiert (statische TTF, Namen korrigiert). Die alte Fassung (`scripts/build_slides.py`, `Recherchekarte.pptx`) ist überholt.

## Lokal starten
- `.venv\Scripts\python -m uvicorn app.main:app --port 8000`, dann http://127.0.0.1:8000
- Direktlink: http://127.0.0.1:8000/#17 (Batterie), /#8 (TSMC), /#14 (Kamera)

## Messwerte
- Untersuchung mit 20 angefragten Quellen: 43 bis 104 Kanten, 2 bis 3,6 Cent, 28 bis 45 s.
- Folgefrage: 0,4 bis 0,5 Cent, 2 bis 3 s.
- OpenAI-Kosten Entwicklung gesamt laut `llm_calls`: ca. 1,06 USD (Stand 05.10. nachmittags, plus wenige Cent aus frühen CLI-Läufen ohne DB).

## Prompt-Versionen
Extraktion V5, Antwort A-V5, Lagebild B-V2, Suche S-V3, Zusammenführung R-V3, Gate 2 V-V1. Siehe `docs/prompts.md`.

## Bekannte Schwächen (bewusst, Bauplan: nach dem Kurs)
- Entitätsauflösung einfach (Abkürzungen wie TSMC und Taiwan Semiconductor Manufacturing getrennt).
- Typzuordnung des Modells schwankt.
- SSRF-Schutz ohne IP-Pinning (DNS-Rebinding theoretisch möglich), App ist aber hinter Basic Auth.
- In der Liste stehen Testläufe. Dorian kann sie jetzt selbst über das Papierkorb-Symbol löschen.

## Wofür Claude Dorian braucht
1. bis 5. (DNS, GitHub, Coolify, Geheimnisse, Deploy): erledigt am 05.10.
6. Demo-Thema wählen (nach Abstimmung mit dem Trainerteam). Auswertung liegt für alle drei Themen schon vor, nur Spalte „Dorian“ in `docs/eval_uebersicht.md` bewerten.
7. Einmal selbst durchklicken.
8. Vergleiche in NotebookLM, Perplexity, ChatGPT (Anleitung in `docs/praesentation.md`), Gamma-Folien.

## Später (nicht in Version 1)
- Abkürzungen als Aliase zusammenführen.

## 08.10. Präsentationsvorbereitung (Stand abends)
- **Folien:** `docs/folien/Recherchekarte_v3.pptx`, 17 Hauptfolien plus 4 Reserve (R1 Sicherheit, R2 bis R4 Screenshots). Sprechernotizen als Stichpunkte mit Zeitplan (17 Minuten, dann ca. 3 Minuten Fragen). Bau: `cd scripts/slides`, `npm run build`. Offen nur Dorians Lernentwicklung (Fazit-Folie, Vorschläge im Spickzettel).
- **Vergleich mit Kurswerkzeugen** (08.10., Belege in `docs/folien/vergleich/`): NotebookLM (16 von 23 Quellen ladbar, findet CATL und Samsung SDI, Mindmap als Baum), Perplexity (verlinkter Artikel trägt „VW an ACC beteiligt“ nicht), ChatGPT GPT-6 high (stärkste Antwort, Primärquellen). Folge: Ergebnisfolie präzisiert auf „einfaches RAG“; Mehrwert ist Beleg je Verbindung und Netzdarstellung.
- **Spickzettel:** `docs/folien/Spickzettel.pdf` (2 Seiten: Ablauf, Demo, Notfall, Fragen, Zahlen).
- **Live:** große Karte importiert (Untersuchung 10, 212 Kanten). Dorian hat am 08.10. eine gründliche Recherche gestartet (nicht abbrechbar, Deckel 0,60 USD).
- **Tool-Anforderung:** Claude, ChatGPT, OpenAI-API, NotebookLM, Perplexity, Claude Code (Bereiche KI-Assistenten, Automatisierung, Recherche), dazu Make und n8n aus Projekt 1 und 2.
- **Folien v4 (08.10. spätabends, nach Dorians Durchsicht):** `docs/folien/Recherchekarte_v4.pptx` (Bau: `cd scripts/slides`, `node build_v4.js`). 19 Hauptfolien plus 3 Reserve, eine Botschaft je Folie im Titel, Notizen als Sprechfluss mit Erklärungen, Sicherheit als Hauptfolie, eigene Schlussfolie, Vorher/Nachher-Grafik zur Namenszusammenführung, Projekte 1 und 2 entfernt, „Kante“ durch „Verbindung“ ersetzt. Pfeilrichtung in Diagrammen korrigiert (war in v3 bei aufwärts laufenden Linien falsch). Spickzettel und PDFs auf v4. v3 bleibt als Vergleich.
- **Folien v5 (08.10. Nacht):** wie v4, Notizen als Stichworte mit Pfeilen und KLICK-Markern, Animationen (Folie 2, 7, 8, 10) und Überblenden über `scripts/slides/animate.ps1` (PowerPoint-COM, nach `OUT_NAME=Recherchekarte_v5.pptx node build_v4.js`).

## 09.10.2026: Präsentation gehalten
- Abschlusspräsentation mit `docs/folien/Recherchekarte_v5.pptx` (plus neue Folie 13 aus `Folie13_neu.pptx`) gehalten, ca. 18 Minuten. Laut Dorian gut gelaufen. Projekt damit abgeschlossen; Ideen für später siehe Abschnitt „Später“.
