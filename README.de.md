# Recherchekarte

Recherchekarte beantwortet eine Recherchefrage zu Beziehungen zwischen Organisationen nicht mit einem Fließtext, sondern mit einer prüfbaren Karte. Die App formuliert aus der Frage Suchanfragen, holt öffentliche Webquellen, zerlegt sie in Abschnitte und lässt ein Sprachmodell daraus Beziehungen mit wörtlichem Zitat extrahieren. Ein deterministisches Evidenz-Gate (reine Funktion, kein Modell) prüft für jede Beziehung, ob das Zitat tatsächlich im Quellabschnitt steht und ob beide Entitäten belegt sind. Namensvarianten derselben Organisation werden danach zusammengeführt, damit die Karte zusammenhängt. Das Ergebnis wird als Graph (Karte) mit Belegpanel dargestellt. Darauf aufbauend lassen sich Folgefragen stellen, die wahlweise mit klassischer RAG (Vektorsuche über Abschnitte) oder mit graphgestützter RAG (Kanten-Nachbarschaft, Pfade zwischen den gefragten Firmen und Evidenz-Abschnitte) beantwortet werden. Live: https://recherche.td-sundermeyer.de (Basic Auth, Zugangsdaten nur beim Betreiber).

## Problemstellung und Leitfrage

Sprachmodelle formulieren Beziehungsaussagen ("A beliefert B") überzeugend, auch wenn die Quelle sie nicht hergibt. Wer recherchiert, kann solche Aussagen nur prüfen, wenn jede einzelne an eine Textstelle gebunden ist.

Leitfrage des Projekts: Wie lässt sich aus offenen Webquellen eine zusammenhängende Beziehungskarte bauen, bei der jede Kante auf ein wörtliches Zitat zurückgeht, und liefert eine graphgestützte RAG bei Beziehungsfragen (auch über mehrere Stationen) bessere Antworten als eine einfache RAG über dieselben Abschnitte? Auswertung: `docs/eval_uebersicht.md`, `docs/eval_v2.md` und `docs/eval_v3.md` (finale Demo-Untersuchung 35). Antwort in einem Satz: Die graphgestützte Suche hilft bei Verbindungen über mehrere Stationen und gemeinsamen Lieferanten, bei Einzelfakten und Fehlt-Fällen ist sie gleich gut, aber etwa 1,6 Mal teurer, und sie ist nur so gut wie die extrahierten Kanten. Vortragsmaterial: `docs/praesentation.md`, `docs/spickzettel.md`.

## Funktionen

**Recherche**
- Untersuchung starten: Frage (bis 500 Zeichen), Zahl der Quellen (1 bis 20), optional eigene URLs (bis 20, nur http und https). Nur eine Recherche gleichzeitig.
- Automatische Suche über SearXNG (Nachrichten zuerst), Laden und Textextraktion der Seiten, Vorfilter mit Mindestähnlichkeit `PREFILTER_MIN_SIM`.
- Fortschritt während des Laufs mit Prozent und Restzeit sowie verständliche Fehlermeldungen.
- Entitäten zusammenführen (`app/resolve.py`): nach jeder Recherche, Erweiterung und jedem Import fasst die App Namensvarianten derselben Organisation zusammen. Zuerst Regeln (Rechtsformen, Klammer-Abkürzungen, Alias, Beschreibungswörter wie plant, venture, subsidiary), danach ein kleines Modell für Kürzel und Sprachvarianten (ca. 0,1 Cent je Untersuchung, Prompt R-V3) mit Schutz im Code gegen falsche Gruppen (Geschwisterfirmen, mehrdeutige Kurznamen, Werke). Kanten werden umgehängt, Doppelte mit ihren Belegen zusammengelegt. Von Hand: `app.cli resolve <id>|all`.
- Untersuchung erweitern (`extend`): „Zur Karte hinzufügen“ oder `app.cli extend <id> "Frage"` hängt neue Quellen, Knoten und Kanten an die vorhandene Karte an und löst danach erneut auf. Rechercheschritte erscheinen als Chips über der Karte, ein Klick hebt die neuen Kanten hervor.

**Karte**
- Beziehungskarte (Cytoscape.js) mit Belegpanel: Zitat mit hervorgehobenen Namen, Quelle, Abschnitt, Gate-Status je Kante.
- Kernnetz-Ansicht: größtes zusammenhängendes Netz plus die Firmen aus der Frage, Inseln sind eingeklappt („N Inseln ausgeblendet“, „Alle zeigen“, „Weitere Inseln“). Relevanz je Firma und Kante aus Fragen-Embeddings.
- Bündel: viele Einzelprodukte an einer Firma erscheinen als ein Knoten („+N gebündelt“).
- Feste Legende am Kartenrand (Typen, Status, Richtung A → B, Größe = Verbindungen, Antwort und Pfad, „in der Frage genannt“, neu hinzugefügt), mit dem Hinweis, dass „belegt“ nur heißt: das Zitat steht wörtlich in der Quelle.
- Kante in Klartext: „CATL liefert an BMW“, „Wörtlich belegt in 5 Quellen“, Zeitbezug (aktuell, historisch, unklar).
- Firmen-Kurzübersicht beim Klick auf einen Knoten: „Bezieht von“, „Liefert an“, „Beteiligt an“, „Kooperiert mit“ und weitere Rollen, mit Verweis auf die Kanten.
- Zeitfilter „Alle / Aktuell / Früher / Offen“.
- Kennzahl „Vernetzung“ (Anteil der Firmen im größten Teilnetz) und „Zentrale Akteure“ (Firmen, über die die meisten Wege laufen).
- Filter nach Knotentyp, Beziehungstyp und Status, optional verworfene Kanten und Knoten ohne Kante ausblenden. Suche und Zoom auf der Karte.
- Kanten bestätigen oder verwerfen (verworfene Kanten bleiben blass und fließen nicht in den Graph-Kontext). Mögliche Widersprüche zwischen Kanten werden rot markiert (`app/conflicts.py`).
- „Verbindung finden“: zwei Firmen wählen, die Karte zeigt bis zu 3 Pfade mit Zitaten. Gibt es keinen, bietet die Oberfläche „Zur Karte hinzufügen“ an.
- Reiter „Quellen“: Belege je Quelle, ein Klick hebt die Kanten hervor.

**Fragen**
- Folgefragen im Modus RAG, Graph oder Vergleich (beide untereinander).
- Pfadsuche im Modus Graph (`find_paths`): Nennt die Frage mindestens zwei Firmen, sucht die App kürzeste Wege (ungerichtet, bis 4 Stationen, nur belegte und unscharfe Kanten) und gibt sie dem Antwortmodell als Block „Pfade“.
- Antworten im festen Aufbau Kurzantwort, Belege, Nicht belegt, mit Verweisen auf Kanten `[K<Nr>]` und Abschnitte `[A<Nr>]` (Prompt A-V4.2).
- Antwortkarte: große Kurzantwort, Pfad-Chips mit Beziehungsrichtung, „Auf Karte zeigen“ hebt die zitierten Kanten und Pfade hervor (Fokus-Modus).
- Vorschlagsfragen („Vorschläge zu dieser Karte“): bis zu 6 Folgefragen, deterministisch aus dem Graphen, ohne Modell und ohne Kosten.
- „Weiterrecherchieren“ im Knotenpanel füllt das Formular für eine neue Untersuchung vor.

**Betrieb**
- Liste aller Untersuchungen, Export und Import als JSON, Bericht als Markdown (`/report`), JSON-Kopie jedes Laufs unter `runs/`.
- Kurzhilfe, Leerzustand mit Beispielfragen, Tastenkürzel (/, Esc, N).
- Kostenanzeige nach Zweck und Modell, globale Kostenbremse.
- Kommandozeile (`app.cli`) für Läufe, Fragen, Listen, Kosten, Export, Import, Zusammenführen und Erweitern.

## Endpunkte

Alle in `app/main.py`. Basic Auth gilt für alles außer `/healthz`.

| Methode und Pfad | Zweck |
|---|---|
| `GET /healthz` | Lebenszeichen, immer offen |
| `GET /` | Oberfläche (`app/static/index.html`) |
| `POST /api/investigations` | Neue Untersuchung starten (Frage, `n_sources`, `urls`), Antwort `{id}`. 409 bei laufender Recherche, 402 bei Kostenbremse |
| `GET /api/investigations` | Liste (id, Frage, Status, Schritt, Zeit, Kantenzahl, Kosten) |
| `GET /api/investigations/{id}` | Karte mit Entitäten, Kanten, Belegen, Schritten, Relevanz, `in_question`, `summary` |
| `GET /api/investigations/{id}/status` | Status, Schritt, Fehler (für den Fortschritt) |
| `POST /api/investigations/{id}/extend` | Karte erweitern (Frage, `n_sources`, `urls`), Antwort `{id, step_id}` |
| `POST /api/investigations/{id}/ask` | Folgefrage, `mode` ist `rag` oder `graph` (Vergleich sind zwei Aufrufe) |
| `GET /api/investigations/{id}/path?a=&b=` | Bis zu 3 Pfade (bis 6 Stationen) zwischen zwei Entitäten |
| `GET /api/investigations/{id}/suggestions` | Bis zu 6 Vorschlagsfragen ohne Modell |
| `GET /api/investigations/{id}/export` | JSON-Export |
| `GET /api/investigations/{id}/report` | Bericht als Markdown |
| `POST /api/import` | JSON importieren (bis 30 MB), führt danach zusammen |
| `POST /api/relations/{rel_id}/decision` | Kante bestätigen, verwerfen oder zurücksetzen |
| `GET /api/chunks/{chunk_id}` | Quellabschnitt zu einem Beleg |
| `GET /api/costs` | Gesamtkosten und Kosten nach Zweck |

## Architektur

Kurzfassung: FastAPI-Anwendung mit einer linearen Pipeline (keine Agenten), SQLite als einziger Speicher (Embeddings als BLOB, Kosinus-Ähnlichkeit mit numpy), Vanilla-JS-Oberfläche ohne Build. Die beiden Abläufe als Diagramme (Recherche mit Relevanz und Zusammenführung mit Guard, Folgefrage mit Pfadsuche), die Vorschläge-Route, die SQLite-Tabellen und die Komponenten stehen in [docs/architektur.md](docs/architektur.md).

## Evidenz-Gate

Das Gate (`app/gate.py`) ist eine reine Funktion und durch pytest-Tests abgedeckt. Eingaben: Zitat, Abschnittstext, Namen des Subjekts, Namen des Objekts. Text und Namen werden vorher normalisiert (`app/normalize.py`). Mögliche Status: `belegt`, `belegt_unscharf`, `unbelegt`. Ablauf exakt wie implementiert:

1. Zitat leer: `unbelegt`.
2. Zitat steht (normalisiert) wörtlich im Abschnitt: vorläufig `belegt`.
3. Sonst, wenn die Fuzzy-Ähnlichkeit (rapidfuzz `partial_ratio`) von Zitat und Abschnitt mindestens 90 beträgt: vorläufig `belegt_unscharf`.
4. Sonst: `unbelegt`.
5. Entitätsprüfung im Abschnitt: Subjekt und Objekt müssen jeweils mit mindestens einem Namen im Abschnitt vorkommen (als normalisierter Text oder als normalisierter Entitätsschlüssel). Fehlt eine Seite: `unbelegt`.
6. Verschärfung (aus dem ersten Lauf am 04.10.): Kommen Subjekt und Objekt zwar im Abschnitt vor, aber nicht beide im Zitat selbst, ist der Status höchstens `belegt_unscharf`. Das Zitat trägt dann die Beziehung nicht allein.
7. Andernfalls bleibt der vorläufige Status (`belegt` oder `belegt_unscharf`).

Eine Beziehung kann mehrere Belege haben. Ihr Gesamtstatus ist der beste Status ihrer Belege (`belegt` vor `belegt_unscharf` vor `unbelegt`). Die Gate-Quote einer Untersuchung ist der Anteil der Belege, die nicht `unbelegt` sind.

## Modus RAG und Modus Graph

Beide Modi nutzen denselben Antwortprompt (`ANSWER_SYSTEM`, aktuell A-V4.2) und dasselbe Antwortmodell. Sie unterscheiden sich nur im Kontext (`app/retrieval.py`).

**RAG:** Die Frage wird eingebettet. Die 8 Abschnitte der Untersuchung mit der höchsten Kosinus-Ähnlichkeit bilden den Kontext, jeweils mit Verweis `[A<Nr>]` und Quelle.

**Graph:**
1. Startknoten: Entitäten, deren Name oder Alias als Wortfolge in der Frage steht (längere Treffer zuerst). Findet das nichts, wählt das Extraktionsmodell aus höchstens 200 Entitätsnamen bis zu 5 Startknoten.
2. Nachbarschaft: Breitensuche über die Kanten, ungerichtet, bis 2 Stationen und höchstens 30 Kanten. Verworfene Kanten (`user_decision = verworfen`) zählen nicht. Es werden nur `belegt` und `belegt_unscharf` genutzt, `unbelegt` nur dann, wenn sonst nichts gefunden wird. Pro Ebene kommen belegte Kanten vor unscharfen.
3. Pfade: Sind mindestens zwei Startknoten erkannt, kommen kürzeste Wege zwischen ihnen als Block „Pfade zwischen den gefragten Entitäten“ in den Kontext (`find_paths`, je Paar bis zu 2 Pfade, höchstens 6 insgesamt, bis 4 Stationen). Die Kanten der Pfade gehören zum Kontext.
4. Kontext: Abschnitt KANTEN (`[K<Nr>]` mit Subjekt, Prädikat, Objekt, Status, Zeitbezug, bestem Zitat und Quelle), danach ABSCHNITTE: die Evidenz-Abschnitte der Kanten plus die Top-5 der Vektorsuche, ohne Dopplungen. Der Kontext ist gedeckelt (20 Kanten, 8 Evidenz-Abschnitte).
5. Ohne Startknoten bleibt der Kantenteil leer, der Kontext besteht dann aus den Top-5 Abschnitten (`graph_used` ist falsch).

Der Antwortprompt erzwingt: nur Kontext, Verweis hinter jeder Aussage, indirekte Verbindungen als Pfad (die Pfeile der Kette sind nur Leserichtung, die Beziehungsrichtung steht in den Belegen), fester Satz bei Fehlen, "unscharf belegt" kennzeichnen. Pfade ersetzen RAG nicht: Steht eine Beziehung nur im Text und hat die Extraktion keine Kante daraus gemacht, findet RAG sie und der Graph nicht.

## Modelle und Kosten

Modelle laufen nur über Umgebungsvariablen. Standardwerte:

| Zweck | Modell | Preis in USD je 1 Mio. Tokens (Eingabe / gecachte Eingabe / Ausgabe) |
|---|---|---|
| Suchanfragen, Extraktion, Entitätsrückfall, Zusammenführung | gpt-5.4-nano | 0,20 / 0,02 / 1,25 |
| Eskalation, Antworten | gpt-5.4-mini | 0,75 / 0,075 / 4,50 |
| Embeddings | text-embedding-3-small | 0,02 / 0 / 0 |

Preise geprüft am 04.10.2026 (Standard-Tier), hinterlegt in `app/pricing.py`.

Gemessene Werte (Stand 05.10.2026, `data/recherche.db`):
- Batterie-Frage, 15 Quellen, neue Pipeline (Untersuchung 30): 110 Kanten, 129 Entitäten, 3 Teilnetze, 91 % der Firmen im größten, Gate-Zitatquote 0,977, 4,8 Cent, 48 s. Mit Erweiterung (Untersuchung 28): 112 Kanten, 148 Entitäten, 8 Teilnetze, 78 %, 6,5 Cent, 88 s.
- Bildsensoren (Untersuchung 29): 60 Kanten, 89 Entitäten, 2,6 Cent, 45 s.
- Folgefrage (Auswertung V2): RAG 0,54 Cent, Graph 0,85 Cent, 3 bis 4 s.
- Finale Demo (Untersuchung 35, 15 Quellen plus Erweiterung um Stellantis und Hyundai): 23 Quellen gelesen, 88 Kanten, 124 Entitäten, 5 Teilnetze, 67,7 % im größten, Gate-Zitatquote 0,96, 4,43 Cent, 62 s (`investigations.stats_json`).
- Folgefrage (Auswertung V3, Untersuchung 35): RAG 0,51 Cent, Graph 0,81 Cent im Mittel (`docs/eval_v3.md`).
- OpenAI-Kosten der gesamten Entwicklung laut `llm_calls`: ca. 1,35 USD (1268 Aufrufe, bis 05.10.2026 18:25 UTC).

Kostenbremsen: 0,25 USD je Untersuchung (`MAX_COST_PER_INVESTIGATION_USD`), 0,05 USD je Folgefrage, globales Limit `MAX_TOTAL_COST_USD` (Standard 5,0) über die Tabelle `llm_calls`. Bei Überschreitung bricht die Extraktion kontrolliert ab, übrige Abschnitte werden übersprungen und vermerkt.

## Lokaler Start

Voraussetzung: Umgebungsvariable `OPENAI_API_KEY`. PowerShell im Projektordner:

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
```

```powershell
.venv\Scripts\python -m pytest -q
```

```powershell
.venv\Scripts\python -m uvicorn app.main:app --reload --port 8000
```

Oberfläche unter http://127.0.0.1:8000. Kommandozeile:

```powershell
.venv\Scripts\python -m app.cli run "Frage" --sources 10
```

```powershell
.venv\Scripts\python -m app.cli ask <id> "Frage" --mode rag|graph|both
```

Weitere Befehle: `app.cli list`, `app.cli costs`, `app.cli export <id> datei.json`, `app.cli import datei.json`, `app.cli resolve <id>|all`, `app.cli extend <id> "Frage" --sources 10`. Für `run` sind zusätzlich `--urls` und `--urls-file` möglich. Tests: 185 Unit-Tests (`pytest -q`), dazu ein E2E-Klicktest in Edge mit `E2E=1` (25 Schritte).

## Deployment

Docker-Container (`Dockerfile`, Python 3.12, nicht-root Benutzer, Volume `/data`, Port 8000, Healthcheck auf `/healthz`) hinter Coolify. Seit 05.10.2026 live unter https://recherche.td-sundermeyer.de (Basic Auth). Jeder Push auf `main` deployt automatisch. Die Datenbank liegt produktiv unter `/data/recherche.db`. Anleitung: [docs/deployment.md](docs/deployment.md).

### Umgebungsvariablen

Namen und Standardwerte aus `app/config.py`. Geheimnisse haben keinen Standardwert und gehören nie ins Repository.

| Variable | Standard | Bedeutung |
|---|---|---|
| `OPENAI_API_KEY` | (Geheimnis) | Zugang zur OpenAI-API, unter Windows auch aus der Benutzerumgebung |
| `EXTRACT_MODEL` | `gpt-5.4-nano` | Suchanfragen, Extraktion, Entitätsrückfall, Zusammenführung |
| `ESCALATE_MODEL` | `gpt-5.4-mini` | Eskalation der Extraktion |
| `ANSWER_MODEL` | `gpt-5.4-mini` | Folgefragen |
| `EMBED_MODEL` | `text-embedding-3-small` | Embeddings |
| `EXTRACT_REASONING_EFFORT` | `low` | Denkaufwand der Extraktion |
| `ANSWER_REASONING_EFFORT` | `low` | Denkaufwand der Antworten |
| `SEARXNG_URL` | `https://searxng.td-sundermeyer.de` | Suchdienst |
| `DB_PATH` | `data/recherche.db` | SQLite-Datei (produktiv `/data/recherche.db`) |
| `MAX_COST_PER_INVESTIGATION_USD` | `0.25` | Grenze je Untersuchung |
| `MAX_COST_PER_QUESTION_USD` | `0.05` | Grenze je Folgefrage |
| `MAX_TOTAL_COST_USD` | `5.0` | globale Grenze über `llm_calls` |
| `FETCH_TIMEOUT` | `10.0` | Sekunden je Seitenabruf |
| `CHUNK_TOKENS` | `800` | Länge eines Abschnitts |
| `CHUNK_OVERLAP` | `100` | Überlappung der Abschnitte |
| `MAX_CHUNKS_PER_SOURCE` | `8` | Abschnitte je Quelle |
| `PREFILTER_TOP_N` | `3` | Abschnitte je Quelle für die Extraktion |
| `PREFILTER_MIN_SIM` | `0.35` | Kosinus-Untergrenze, 0 = aus |
| `EXTRACT_WORKERS` | `8` | parallele Extraktionsaufrufe |
| `GAP_CHECK` | `0` | Lückenprüfung (+62 % Kosten gemessen, deshalb aus) |
| `AUTO_RESOLVE` | `1` | beim Start alte Untersuchungen zusammenführen |
| `BASIC_AUTH_USER`, `BASIC_AUTH_PASS` | leer (Geheimnisse) | Basic Auth, nur aktiv wenn beide gesetzt |
| `REQUIRE_AUTH` | `0` (im Dockerfile `1`) | ohne Zugangsdaten 503 außer `/healthz` |
| `RELEVANCE_LAZY_EMBED` | `1` | nur für Tests: `0` schaltet das Nachrechnen der Fragen-Embeddings ab (gelesen in `app/db.py`) |

Basic Auth ist nur aktiv, wenn `BASIC_AUTH_USER` und `BASIC_AUTH_PASS` gesetzt sind. `/healthz` bleibt immer offen. Werte gehören nicht ins Repository.

## Grenzen und bewusste Entscheidungen

- Pipeline statt Agenten: feste Schritte, keine Werkzeugauswahl durch ein Modell. Das ist günstiger, reproduzierbar und leichter zu prüfen.
- Graphgestützte RAG ist hier eine einfache Variante (Kanten-Nachbarschaft plus Abschnitte), keine Umsetzung von Microsoft GraphRAG (keine Community-Zusammenfassungen).
- Entitätsauflösung ist ein Kompromiss: Regeln plus ein kleines Modell führen Namensvarianten zusammen, aber nicht deterministisch. Je Lauf bleiben ein bis zwei Varianten getrennt, und beim Testen fasste das Modell zeitweise Verschiedenes zusammen (SEAT und SEAT/CUPRA), was der Prompt jetzt verbietet. Die Typzuordnung des Modells schwankt.
- Pfade gibt es nur zwischen Kanten, die die Extraktion gefunden hat. Steht eine Verbindung nur im Text, zeigt die Karte sie nicht (Beispiel Tesla und EVE Energy), und „keine Verbindung in der Karte“ heißt nicht „keine Verbindung“.
- Selection Bias der Suche: Die Quellenauswahl hängt von Suchmaschine und Suchanfragen ab. Der Prompt verbietet dem Modell, Namen zu ergänzen, die nicht in der Frage stehen. Ein Rest bleibt, die Karte bildet die gefundenen Quellen ab, nicht die Wirklichkeit.
- Das Gate prüft, ob das Zitat im Abschnitt steht, nicht, ob die Quelle recht hat. Ein "belegt" ist kein Wahrheitsbeweis.
- US-API gegen EU-Server: Suche, Datenhaltung und Anwendung laufen auf dem Hetzner-Server in der EU, Abschnittstexte und Fragen gehen aber an die OpenAI-API (USA). Deshalb nur öffentliche Quellen und keine vertraulichen Daten.
- Nur öffentliche Quellen. Seiten hinter Login oder PDF werden nicht verarbeitet (PDF-Links werden in der Suche übersprungen).
- Kein Anspruch auf Vollständigkeit: je Quelle höchstens 8 Abschnitte, davon die 3 ähnlichsten zur Frage (Vorfilter, Mindestähnlichkeit 0,35) an die Extraktion.
