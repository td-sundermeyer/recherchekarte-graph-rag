# Spickzettel Recherchekarte (Freitag 09.10.2026)

> **Überholt seit 08.10.** Aktuell: `docs/folien/Spickzettel.pdf` (Quelle `docs/folien/spickzettel.html`) und die Sprechernotizen in `docs/folien/Recherchekarte_v3.pptx`. Demo läuft auf der großen Karte (live Untersuchung 10, Import von `demo/demo_tief.json`). Dieser Text bleibt als Hintergrund.

Zum Ausdrucken, eine Seite. Live: https://recherche.td-sundermeyer.de (Basic Auth, Passwortmanager). Demo-Untersuchung: ID 28 (Batterie, erweitert), Rückfall `demo/demo_batterie_karte.json`. Alternative: ID 35, `demo/demo_batterie_final.json`. **Wow-Bild:** tiefe Recherche `demo/demo_tief.json` (212 Kanten, 94,8 % in einem Netz, 13,7 Cent). Hintergrund und Quellen aller Zahlen: `docs/praesentation.md`.

**Kernbotschaft:** Aus vielen Quellen eine belegte, zusammenhängende Karte, die indirekte Verbindungen zeigt.
**Leitfrage:** Wann hilft graphgestützte Suche gegenüber gewöhnlicher RAG, und wann ist sie nur Aufwand?
**Antwort:** Sie hilft bei Fragen über mehrere Stationen und bei gemeinsamen Lieferanten (V2: bei BMW und Volkswagen sagte RAG „keine direkte Beziehung“, der Graph fand zwei belegte Pfade über CATL und Samsung SDI; V3: RAG verneinte BMW und Tesla über CATL, der Graph fand den Pfad). Bei Einzelfakten und Fehlt-Fällen ist sie gleich gut, aber etwa 1,6 Mal teurer, und sie ist nur so gut wie die extrahierten Kanten. Ein gut gestützter Hinweis, kein Beweis (6 Fragen je Modus, Selbstbewertung der KI).

## Vorher (Checkliste)
- [ ] Live-Seite öffnen, einloggen, Strg+F5
- [ ] Untersuchung 28 geöffnet (Liste links, Batterie-Frage mit „112 Kanten“, Chip „+ Welche Zellhersteller beliefe…“). Fehlt sie: „JSON importieren“, Datei `demo/demo_batterie_karte.json`
- [ ] Rückfall-JSON und lokaler Start auf dem Laptop bereit (Befehle unten)
- [ ] Browser-Zoom 100 %, Fenster 1920x1080, Übersetzungs-Popup aus
- [ ] Präsentationsmodus an (Taste P oder Bildschirm-Symbol oben rechts): größere Schrift für den Beamer
- [ ] Die Fragen aus dem Drehbuch einmal vorher gestellt (je ca. 0,5 bis 0,9 Cent), Antworten können abweichen

## Demo-Ablauf (ca. 5 bis 6 Minuten)
| Nr | Klicken | Sagen (1 Satz) | Zeigen |
|---|---|---|---|
| 1 | Folie mit der ChatGPT-Antwort | „Schnell und flüssig, aber ich kann nicht prüfen, welche Verbindung auf welcher Quelle beruht.“ | Antwort ohne Belege |
| 2 | „+ Neue Recherche“, Batterie-Frage, 10 Quellen, starten. Bei Zeitnot stattdessen gleich Demo 28 öffnen | „Während sie läuft: Suche, Seiten laden, Abschnitte, Extraktion mit wörtlichem Zitat, Prüfung. Ca. 30 bis 90 Sekunden, 2 bis 7 Cent.“ | Pipeline-Anzeige mit 8 Stationen und Erklärzeile, an ihr entlang erzählen. Nicht auf das Ergebnis warten, dann Demo 28 öffnen |
| 3 | Karte von Demo 28, Kachel „Vernetzung“, rechts „Zentrale Akteure“, Legende unten | „Kernnetz mit den wichtigsten Firmen, Inseln sind eingeklappt. Gleiche Firma unter mehreren Namen wird zusammengeführt, sonst zerfällt die Karte.“ | CATL (18 Verbindungen) und Tesla (13), Chips „Start“ und „+ Erweiterung“, „Kernnetz · 69 Firmen · 6 Inseln ausgeblendet“ |
| 4 | Kante CATL → BMW anklicken | „Wörtliches Zitat, Quelle, Abschnitt. ‚Quelle öffnen‘ springt auf der Originalseite direkt zur gelb markierten Stelle. ‚Wörtlich belegt‘ heißt: das Zitat steht in der Quelle, nicht dass die Aussage stimmt. Das ist die Gefahr des Automation Bias, deshalb prüft Gate 2 zusätzlich den Inhalt.“ | Klartext „CATL liefert an BMW“, Plakette „Inhalt trägt“, Namen im Zitat markiert, „Quelle öffnen“. Zum Vergleich Samsung SDI → BMW: „trägt teilweise“ |
| 5 | Firma BMW anklicken | „Die Kurzübersicht fasst zusammen, wen eine Firma beliefert und von wem sie bezieht.“ | „Bezieht von: CATL, EVE Energy, Samsung SDI, SVOLT“, „Beteiligt an: IONCHI“, Button „Verbindung zu …“ |
| 6 | Reiter „Fragen“, Modus „Vergleich“, „Wie hängen BMW und Volkswagen zusammen?“ | „RAG sucht Textstellen, der Graph folgt Kanten und findet den Umweg über einen gemeinsamen Lieferanten.“ | RAG: „keine direkte Beziehung“. Graph: Pfade BMW ← CATL → Volkswagen und BMW ← Samsung SDI → Volkswagen, leuchten auf der Karte auf, große Kurzantwort |
| 7 | „Verbindung finden“: BMW nach Volkswagen, danach ein Paar ohne Pfad (GM und BMW) | „Pfade gibt es nur, wo die Extraktion Kanten fand. Keine Verbindung in der Karte heißt nicht keine Verbindung.“ | Pfade mit Zitaten im Panel, „Zur Karte hinzufügen“ wird angeboten |
| 8 | Zeitfilter „Früher“ (dann „Alle“) | „Beziehungen tragen einen Zeitbezug: besteht sie noch oder ist sie historisch.“ | „Früher 14“: nur beendete Beziehungen bleiben sichtbar (z. B. frühere Lieferungen an Stellantis, GM) |
| 9 | Reiter „Quellen“ | „Die Karte bildet ab, was die Suche fand. Das ist Selection Bias: andere Suchbegriffe, andere Karte.“ | Belege je Quelle, 23 von 33 Quellen gelesen, Klick hebt Kanten hervor |
| 10 | Optional: „Zur Karte hinzufügen“ (kostet 1 bis 4 Cent), sonst Chip „+ Erweiterung“ | „Die Karte wächst, statt dass jede Frage bei null beginnt.“ | Neue Kanten hervorgehoben |
| 10a | Optional auf der Tiefen-Demo: Knopf „Zeitraffer“ | „So ist das Netz gewachsen: jede Runde recherchiert gezielt bei den wichtigsten Firmen weiter.“ | Karte baut sich in ca. 10 s auf, Zähler Firmen und Kanten |
| 10b | Knopf „Lagebild“ (oben, lila), bei Kernaussage 1 „Belege zeigen“ | „Auf Knopfdruck ein Lagebild wie für eine Beratung: Kernaussagen, Schlüsselakteure, Lücken. Jede Aussage hängt an geprüften Kanten, Aussagen ohne Beleg verwirft der Code.“ | Kernaussagen, „Belege zeigen“ fokussiert die Kanten, Fußzeile „N von M Kanten belastbar“, ca. 1 Cent |
| 11 | „Export“, Bericht als Markdown | „Der Bericht nimmt Zitate und Quellen mit.“ | Datei öffnen |

Getestet in Demo 28: die Pfade BMW–Volkswagen (Screenshots 03, 04, 11) und kein Pfad zwischen GM und BMW. Nicht live zeigen: „Welche Zulieferer haben Tesla früher beliefert und welche heute?“ (Graph ordnete den Zeitbezug in Demo 35 falsch zu, `docs/eval_v3.md` Frage 5).

## Wenn etwas hakt
| Problem | Lösung |
|---|---|
| Recherche dauert zu lange | Demo 28 öffnen („Das Ergebnis liegt schon fertig vor“), Screenshot 06 zeigen |
| Internet oder Live-Seite weg | Lokal starten: `.venv\Scripts\python -m uvicorn app.main:app --port 8000`, dann http://127.0.0.1:8000/#28 oder `.venv\Scripts\python -m app.cli import demo/demo_batterie_karte.json`. Karte, Belege, Filter und Pfadsuche laufen ohne API, nur Fragen und neue Recherchen brauchen OpenAI und SearXNG |
| Antwort schwach oder falsch | Im Vergleichsmodus zeigen: „Das ist die Ehrlichkeit des Systems, die Belege daneben lassen mich es prüfen.“ Screenshots 11 und 05 als Ersatz |
| Login vergessen | Passwortmanager |
| Fehlermeldung bei Recherche | Die Meldung ist auf Deutsch und nennt den nächsten Schritt. Vorlesen, auf Demo 28 wechseln |

## Zahlen zum Nennen
| Zahl | Wert | Herkunft |
|---|---|---|
| Kosten je Recherche | 6,5 Cent, 88 s für Demo 28 (Start mit 15 Quellen plus Erweiterung, 112 Kanten); eine einzelne Recherche mit 15 Quellen 3 bis 5 Cent | `investigations` ID 28 und 35 |
| Kosten je Frage | RAG 0,51 Cent, Graph 0,81 Cent | `docs/eval_v3.md` (6 Fragen je Modus) |
| Entwicklung gesamt | 1,35 USD bei 1268 Modellaufrufen (04. bis 05.10.) | `llm_calls`, Summe |
| Tiefe Recherche | 3 Runden, 212 Kanten, 94,8 % im größten Netz, 13,7 Cent | `demo/demo_tief.json` |
| Vernetzung | Untersuchung 28: 72,7 % (9 Inseln) vor der Zusammenführung, 75,7 % danach. Demo 35: 85,5 % vor, 67,7 % nach der Erweiterung (5 Inseln) | `docs/fehler.md`, `demo/README.md`, stats_json |
| Tests | 215 Unit-Tests grün, dazu E2E-Klicktest mit 48 Schritten | `pytest -q` am 06.10. abends, `HANDOFF.md` |
| Prompt-Versionen | über 20 Einträge: Extraktion V1 bis V5 (V4 verworfen, V5 aktiv), Antwort A-V1 bis A-V5, Suche S-V1 bis S-V3, Zusammenführung R-V1 bis R-V3, Lückenprüfung G-V1 | `docs/prompts.md` |
| Qualitätsprobe | „belegt“: 14 von 22 Kanten inhaltlich getragen (64 %), „unscharf“: 0 von 11 | `docs/qualitaet.md` (KI-Richter, Stichprobe) |
| Extraktion V5 | nicht getragene Kanten Küche 14 → 4, Batterie 22 → 7 bei gleichen Kosten | `docs/prompts.md`, `scripts/extract_compare.py` |
| Gate 2 | erkennt 14 von 15 schlechten Kanten, verwirft 0 von 14 guten, 2 bis 3 Cent je Untersuchung | `docs/qualitaet.md`, Abschnitt Gate 2 |
| Ohne Quellen | nur ca. 1/3 der Modellaussagen belegbar, 10 % widersprechen, 3 von 5 genannten Links tot | `docs/baseline.md` |
| RAG gegen Graph | V3: RAG 2 korrekt, 3 teilweise, 1 falsch. Graph 3, 2, 1. V2: RAG 3, 2, 1, Graph 4, 2, 0 | `docs/eval_v3.md`, `docs/eval_v2.md` |

## Wahrscheinliche Fragen
- **Warum nicht einfach ChatGPT?** ChatGPT liefert Fließtext, ich kann nicht prüfen, welche Aussage auf welcher Stelle beruht, und jede Folgefrage beginnt bei null. Hier hängt jede Kante an einem wörtlichen Zitat, die Karte wächst, und Pfade zeigen Verbindungen über Dritte. Gemessen: Ohne Recherche war nur etwa ein Drittel der Modellaussagen durch die Quellen gedeckt, 10 % widersprachen ihnen, und 3 von 5 genannten Links waren tot (`docs/baseline.md`). Ergänzend mein Vergleich mit NotebookLM, Perplexity und ChatGPT [Dorian ergänzen].
- **Ist das ein Agent?** Nein, eine feste Pipeline: Suche, Laden, Extraktion, Prüfung, Zusammenführung, Karte. Kein Modell wählt Werkzeuge. Das ist günstiger, reproduzierbar und leichter zu prüfen. Claude Code mit Unteragenten habe ich beim Bauen genutzt.
- **Was kostet das?** 2 bis 7 Cent je Recherche, 0,5 bis 0,9 Cent je Frage, 1,35 USD für die gesamte Entwicklung. Kostenbremsen: 0,25 USD je Untersuchung, 0,05 USD je Frage, 5 USD global.
- **Wie sicher sind die Belege?** Das Evidenz-Gate garantiert, dass das Zitat im Quellabschnitt steht und beide Firmen vorkommen, nicht dass es die Beziehung inhaltlich trägt. Der KI-Richter fand bei „belegt“ 64 % getragen. Deshalb gibt es Gate 2: nano prüft jede Kante inhaltlich und erkannte 14 von 15 schlechten Kanten, ohne gute zu verwerfen. Das bleibt ein KI-Urteil, deshalb entscheidet am Ende der Mensch (Bestätigen oder Verwerfen).
- **Datenschutz?** Nur öffentliche Quellen. Server und Datenbank in der EU (Hetzner), aber Fragen und Textabschnitte gehen an die OpenAI-API (USA). Für vertrauliche Daten bräuchte es ein lokales oder EU-Modell, das ist nicht umgesetzt.
- **Was würdest du als Nächstes bauen?** Erstens gezielt Kanten nachziehen, die im Text stehen und der Extraktion fehlen (die Lückenprüfung kostete +62 %, deshalb nur für Paare ohne Pfad). Zweitens Bewertung durch Menschen statt durch eine KI. Drittens die Typzuordnung stabilisieren.
