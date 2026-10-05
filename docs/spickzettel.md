# Spickzettel Recherchekarte (Freitag 09.10.2026)

Zum Ausdrucken, eine Seite. Live: https://recherche.td-sundermeyer.de (Basic Auth, Passwortmanager). Demo-Untersuchung: lokal ID 35, Rückfall `demo/demo_batterie_final.json`. Hintergrund und Quellen aller Zahlen: `docs/praesentation.md`.

**Kernbotschaft:** Aus vielen Quellen eine belegte, zusammenhängende Karte, die indirekte Verbindungen zeigt.
**Leitfrage:** Wann hilft graphgestützte Suche gegenüber gewöhnlicher RAG, und wann ist sie nur Aufwand?
**Antwort:** Sie hilft bei Fragen über mehrere Stationen und bei gemeinsamen Lieferanten (V3: RAG verneinte BMW und Tesla über CATL, der Graph fand den Pfad). Bei Einzelfakten und Fehlt-Fällen ist sie gleich gut, aber etwa 1,6 Mal teurer, und sie ist nur so gut wie die extrahierten Kanten. Ein gut gestützter Hinweis, kein Beweis (6 Fragen je Modus, Selbstbewertung der KI).

## Vorher (Checkliste)
- [ ] Live-Seite öffnen, einloggen, Strg+F5
- [ ] Untersuchung 35 geöffnet (Liste links, Frage „Welche Batteriezellenhersteller beliefern Volkswagen, BMW, Mercedes-Benz und Tesla ...“). Fehlt sie: „JSON importieren“, Datei `demo/demo_batterie_final.json`
- [ ] Rückfall-JSON und lokaler Start auf dem Laptop bereit (Befehle unten)
- [ ] Browser-Zoom 100 %, Fenster 1920x1080, Übersetzungs-Popup aus
- [ ] Die Fragen aus dem Drehbuch einmal vorher gestellt (je ca. 0,5 bis 0,9 Cent), Antworten können abweichen

## Demo-Ablauf (ca. 5 bis 6 Minuten)
| Nr | Klicken | Sagen (1 Satz) | Zeigen |
|---|---|---|---|
| 1 | Folie mit der ChatGPT-Antwort | „Schnell und flüssig, aber ich kann nicht prüfen, welche Verbindung auf welcher Quelle beruht.“ | Antwort ohne Belege |
| 2 | „+ Neue Recherche“, Batterie-Frage, 10 Quellen, starten. Bei Zeitnot stattdessen gleich Demo 35 öffnen | „Während sie läuft: Suche, Seiten laden, Abschnitte, Extraktion mit wörtlichem Zitat, Prüfung. Ca. 30 bis 90 Sekunden, 2 bis 7 Cent.“ | Fortschrittsanzeige. Nicht auf das Ergebnis warten, dann Demo 35 öffnen |
| 3 | Karte von Demo 35, Kachel „Vernetzung“, rechts „Zentrale Akteure“, Legende unten | „Kernnetz mit den wichtigsten Firmen, Inseln sind eingeklappt. Gleiche Firma unter mehreren Namen wird zusammengeführt, sonst zerfällt die Karte.“ | Tesla und Gotion (je 18 Verbindungen), Chips „Start“ und „+ Erweiterung“, „N Inseln ausgeblendet“ |
| 4 | Kante CATL → BMW anklicken | „Wörtliches Zitat, Quelle, Abschnitt. ‚Wörtlich belegt‘ heißt: das Zitat steht in der Quelle, nicht dass die Aussage stimmt. Das ist die Gefahr des Automation Bias.“ | Klartext „CATL liefert an BMW“, Namen im Zitat markiert, „Quelle öffnen“ |
| 5 | Firma Tesla anklicken (BMW hat in 35 nur 3 Kanten) | „Die Kurzübersicht fasst zusammen, wen eine Firma beliefert und von wem sie bezieht.“ | „Bezieht von ...“, „Beteiligt an ...“, Button „Verbindung zu ...“ |
| 6 | Reiter „Fragen“, Modus „Vergleich“, „Wie hängen BMW und Tesla zusammen?“ | „RAG sucht Textstellen, der Graph folgt Kanten und findet den Umweg über einen gemeinsamen Lieferanten.“ | Antwort auf der Karte, Pfad BMW ← CATL → Tesla, große Kurzantwort. Tesla-Seite ist „unscharf“ (ehrlich nennen) |
| 7 | „Verbindung finden“: BMW nach Tesla, danach ein Paar ohne Pfad (Stellantis und Hyundai) | „Pfade gibt es nur, wo die Extraktion Kanten fand. Keine Verbindung in der Karte heißt nicht keine Verbindung.“ | Pfade mit Zitaten im Panel, „Zur Karte hinzufügen“ wird angeboten |
| 8 | Zeitfilter „Früher“ (dann „Alle“) [Funktion nach Einbau prüfen] | „Beziehungen tragen einen Zeitbezug: besteht sie noch oder ist sie historisch.“ | Nur frühere Kanten bleiben sichtbar |
| 9 | Reiter „Quellen“ | „Die Karte bildet ab, was die Suche fand. Das ist Selection Bias: andere Suchbegriffe, andere Karte.“ | Belege je Quelle, 23 von 33 Quellen gelesen, Klick hebt Kanten hervor |
| 10 | Optional: „Zur Karte hinzufügen“ (kostet 1 bis 4 Cent), sonst Chip „+ Erweiterung“ | „Die Karte wächst, statt dass jede Frage bei null beginnt.“ | Neue Kanten hervorgehoben |
| 11 | „Export“, Bericht als Markdown | „Der Bericht nimmt Zitate und Quellen mit.“ | Datei öffnen |

Vorsicht BMW und Volkswagen: In Demo 35 gibt es nur eine lange Kette über Tesla, LG Energy Solution und „LFP cells“ (6 Kanten, geprüft per `find_paths` auf einer Kopie der DB). Der saubere Pfad BMW ← CATL → Volkswagen stammt aus Untersuchung 28 (Screenshots 03, 04, 11). Wer BMW und Volkswagen zeigen will, vorher in 35 ausprobieren. Nicht live zeigen: „Welche Zulieferer haben Tesla früher beliefert und welche heute?“ (Graph ordnete den Zeitbezug falsch zu, `docs/eval_v3.md` Frage 5).

## Wenn etwas hakt
| Problem | Lösung |
|---|---|
| Recherche dauert zu lange | Demo 35 öffnen („Das Ergebnis liegt schon fertig vor“), Screenshot 06 zeigen |
| Internet oder Live-Seite weg | Lokal starten: `.venv\Scripts\python -m uvicorn app.main:app --port 8000`, dann http://127.0.0.1:8000/#35 oder `.venv\Scripts\python -m app.cli import demo/demo_batterie_final.json`. Karte, Belege, Filter und Pfadsuche laufen ohne API, nur Fragen und neue Recherchen brauchen OpenAI und SearXNG |
| Antwort schwach oder falsch | Im Vergleichsmodus zeigen: „Das ist die Ehrlichkeit des Systems, die Belege daneben lassen mich es prüfen.“ Screenshots 11 und 05 als Ersatz |
| Login vergessen | Passwortmanager |
| Fehlermeldung bei Recherche | Meldung vorlesen, auf Demo 35 wechseln [verständliche Fehlermeldungen nach Einbau prüfen] |

## Zahlen zum Nennen
| Zahl | Wert | Herkunft |
|---|---|---|
| Kosten je Recherche | 4,43 Cent, 62 s (Demo 35, Start plus Erweiterung, 23 Quellen gelesen) | `investigations.stats_json` ID 35 |
| Kosten je Frage | RAG 0,51 Cent, Graph 0,81 Cent | `docs/eval_v3.md` (6 Fragen je Modus) |
| Entwicklung gesamt | 1,35 USD bei 1268 Modellaufrufen (04. bis 05.10.) | `llm_calls`, Summe |
| Vernetzung | Untersuchung 28: 72,7 % (9 Inseln) vor der Zusammenführung, 75,7 % danach. Demo 35: 85,5 % vor, 67,7 % nach der Erweiterung (5 Inseln) | `docs/fehler.md`, `demo/README.md`, stats_json |
| Tests | 185 Unit-Tests grün, dazu E2E-Klicktest mit 25 Schritten | `pytest -q` am 05.10., `HANDOFF.md` |
| Prompt-Versionen | 18 Einträge: Extraktion V1 bis V4 (V4 verworfen), Antwort A-V1 bis A-V4.2, Suche S-V1 bis S-V3, Zusammenführung R-V1 bis R-V3, Lückenprüfung G-V1 | `docs/prompts.md` |
| Qualitätsprobe | „belegt“: 14 von 22 Kanten inhaltlich getragen (64 %), „unscharf“: 0 von 11 | `docs/qualitaet.md` (KI-Richter, Stichprobe) |
| RAG gegen Graph | V3: RAG 2 korrekt, 3 teilweise, 1 falsch. Graph 3, 2, 1. V2: RAG 3, 2, 1, Graph 4, 2, 0 | `docs/eval_v3.md`, `docs/eval_v2.md` |

## Wahrscheinliche Fragen
- **Warum nicht einfach ChatGPT?** ChatGPT liefert Fließtext, ich kann nicht prüfen, welche Aussage auf welcher Stelle beruht, und jede Folgefrage beginnt bei null. Hier hängt jede Kante an einem wörtlichen Zitat, die Karte wächst, und Pfade zeigen Verbindungen über Dritte. Ob das für Nutzer reicht, zeigt mein Vergleich mit NotebookLM, Perplexity und ChatGPT [Dorian ergänzen].
- **Ist das ein Agent?** Nein, eine feste Pipeline: Suche, Laden, Extraktion, Prüfung, Zusammenführung, Karte. Kein Modell wählt Werkzeuge. Das ist günstiger, reproduzierbar und leichter zu prüfen. Claude Code mit Unteragenten habe ich beim Bauen genutzt.
- **Was kostet das?** 2 bis 7 Cent je Recherche, 0,5 bis 0,9 Cent je Frage, 1,35 USD für die gesamte Entwicklung. Kostenbremsen: 0,25 USD je Untersuchung, 0,05 USD je Frage, 5 USD global.
- **Wie sicher sind die Belege?** Das Evidenz-Gate garantiert, dass das Zitat im Quellabschnitt steht und beide Firmen vorkommen, nicht dass es die Beziehung inhaltlich trägt. Der KI-Richter fand bei „belegt“ 64 % getragen. Deshalb gibt es Status „unscharf“, die Legende mit Hinweis und Bestätigen oder Verwerfen durch den Menschen.
- **Datenschutz?** Nur öffentliche Quellen. Server und Datenbank in der EU (Hetzner), aber Fragen und Textabschnitte gehen an die OpenAI-API (USA). Für vertrauliche Daten bräuchte es ein lokales oder EU-Modell, das ist nicht umgesetzt.
- **Was würdest du als Nächstes bauen?** Erstens gezielt Kanten nachziehen, die im Text stehen und der Extraktion fehlen (die Lückenprüfung kostete +62 %, deshalb nur für Paare ohne Pfad). Zweitens Bewertung durch Menschen statt durch eine KI. Drittens Untersuchungen löschen und die Typzuordnung stabilisieren.
