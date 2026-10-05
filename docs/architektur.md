# Architektur

Zwei Abläufe: die Recherche-Pipeline (einmal je Untersuchung, bei „Zur Karte hinzufügen“ erneut auf die vorhandene Karte) und die Folgefrage (beliebig oft je Untersuchung). Beide sind feste Pipelines, keine Agenten. Live unter https://recherche.td-sundermeyer.de (Basic Auth, Coolify, Volume `/data`).

## Recherche-Pipeline

```mermaid
flowchart TD
    A["Frage"] --> B["nano: 4 kurze Suchanfragen mit Beziehungswort"]
    B --> C["SearXNG: Treffer, höchstens 3 je Domain"]
    U["Eigene URLs, zuerst"] --> D
    C --> D["httpx + trafilatura: Seiten laden und Text extrahieren"]
    D --> E["Abschnitte: 800 Token, 100 Überlappung, höchstens 8 je Quelle"]
    E --> F["Embeddings: text-embedding-3-small"]
    F --> G["Vorfilter: Top 3 je Quelle nach Kosinus zur Frage, Untergrenze 0,35"]
    G --> H["Extraktion nano, 8 parallele Worker: Structured Output, Beziehungen mit Zitat"]
    H --> I{"JSON gültig und Gate-Quote mindestens 50 Prozent?"}
    I -- "ja" --> K
    I -- "nein" --> J["Eskalation mini: gleicher Abschnitt, besseres Ergebnis zählt"]
    J --> K["Evidenz-Gate je Beziehung: belegt, belegt_unscharf, unbelegt"]
    K --> L["Normalisierung: Entitäten über Schlüssel, Beziehungen über Subjekt, Prädikat, Objekt"]
    L --> R["Entitäten zusammenführen: Regeln, dann nano für Kürzel und Sprachvarianten"]
    R --> RG["Guard im Code: Geschwisterfirmen, mehrdeutige Kurznamen und Werke bleiben getrennt"]
    RG --> M[("SQLite")]
    M --> REL["Relevanz je Firma und Kante: Fragen-Embeddings je Schritt, beim ersten Laden nachgerechnet"]

    Z["Kostenbremse: 0,25 USD je Untersuchung, globales Limit in llm_calls"] -.-> B
    Z -.-> F
    Z -.-> H
    Z -.-> J
    Z -.-> R
```

Hinweise zum Code:
- Fallback für Suchanfragen: Schlagen die Suchanfragen fehl, wird die Frage von Füllwörtern befreit und als einzelne Anfrage genutzt.
- Eskalation (`app/extract.py`): bei ungültigem JSON oder wenn Beziehungen vorhanden sind und weniger als 50 Prozent nicht `unbelegt` sind. Das Mini-Ergebnis wird genommen, wenn es mindestens so viele nicht unbelegte Beziehungen hat wie das Nano-Ergebnis.
- Das Gate läuft bereits in der Extraktion (Quote für die Eskalation) und bestimmt den Status, der in SQLite landet.
- Bei Erreichen der Kostenbremse werden restliche Abschnitte übersprungen, der Lauf endet mit Vermerk.
- Extraktion läuft parallel mit `EXTRACT_WORKERS` Workern (Standard 8, vorher fest 4). Die Kostenbremse kann dabei um höchstens 8 Aufrufe überschritten werden (je unter 0,2 Cent).
- Vorfilter: je Quelle die 3 ähnlichsten Abschnitte, aber nur ab Kosinus 0,35 (`PREFILTER_MIN_SIM`). Bleiben weniger als 3 übrig, nimmt die Pipeline die besten Abschnitte und vermerkt das in `stats.notes`. Quellen ganz ohne Bezug zur Frage werden übersprungen.
- Lückenprüfung (`app/gap.py`, Prompt G-V1) ist standardmäßig aus (`GAP_CHECK=0`): Messung +11 Kanten bei +62 % Kosten und stärker zerfallener Karte, siehe `docs/fehler.md`.
- Guard der Zusammenführung (`guard_llm_group`): Der Prompt allein hielt Geschwisterfirmen (LG, LG Chem, LG Energy Solution) und Werke (PowerCo Salzgitter) nicht zuverlässig getrennt (2 von 10 Läufen), deshalb verwirft der Code solche Gruppen. Dazu die deterministische Regel für Namen aus Kurzname plus Beschreibungswörtern (plant, venture, subsidiary, ...).
- Relevanz (`app/graphinfo.py`, `app/db.py`): Die Fragen jedes Schritts werden eingebettet (`research_steps.question_embedding`), daraus entstehen Relevanz je Firma und Kante, `in_question` und `summary` (Nachbarn nach Rolle). Das Nachrechnen beim Öffnen hat 8 s Grenze und ohne Key den Wert `null`, es blockiert nie das Laden.
- Entitäten zusammenführen (`app/resolve.py`): zuerst deterministisch (Schlüssel, Alias, Klammer-Abkürzung wie „X (BMW)“), danach ein Aufruf an nano, der Namen derselben Organisation gruppiert (nicht Mutter und Tochter, nicht Produkte). Kanten werden umgehängt, Selbstschleifen gelöscht, doppelte Kanten mit ihren Belegen zusammengelegt, alles in einer Transaktion. Das Ergebnis läuft nach Recherche, Erweiterung und Import und beim Serverstart für ältere Untersuchungen (`AUTO_RESOLVE=0` schaltet den Start ab). Kosten ca. 0,1 Cent je Untersuchung.
- Erweitern (`extend`, `POST /api/investigations/{id}/extend`): dieselbe Pipeline mit neuer Frage, Quellen, Knoten und Kanten werden an die Karte angehängt (Tabelle `research_steps`, Schritt-Chips in der Oberfläche), danach läuft die Zusammenführung erneut. Bei Fehlern bleibt der bisherige Stand erhalten.

## Folgefrage

```mermaid
flowchart TD
    Q["Folgefrage"] --> QE["Embedding der Frage"]
    QE --> M{"Modus"}

    M -- "RAG" --> R1["Vektorsuche: Top 8 Abschnitte der Untersuchung"]
    R1 --> R2["Kontext: Abschnitte mit Verweis A"]

    M -- "Graph" --> G1["Startknoten: Entitäten aus der Frage per Namens- und Aliasabgleich"]
    G1 --> G2{"Treffer?"}
    G2 -- "nein" --> G3["Rückfall nano: bis zu 5 Entitäten aus Liste wählen"]
    G2 -- "ja" --> G4
    G3 --> G4["Kanten-Nachbarschaft: bis 2 Stationen, höchstens 20 Kanten im Kontext, verworfene ausgeschlossen"]
    G4 --> GP{"Mindestens zwei Startknoten?"}
    GP -- "ja" --> G7["Pfadsuche: kürzeste Wege zwischen den Firmen, bis 4 Stationen, höchstens 6 Pfade"]
    GP -- "nein" --> G5
    G7 --> G5["Evidenz-Abschnitte der Kanten, gedeckelt"]
    G5 --> G6["Kontext: Pfade, Kanten mit Verweis K, Abschnitte mit Verweis A, plus Top 5 der Vektorsuche"]

    R2 --> P["Antwortmodell mini mit gleichem Antwortprompt A-V4.2"]
    G6 --> P
    P --> GR["Guardrails im Prompt: nur Kontext, Verweis hinter jeder Aussage, Pfade als indirekte Verbindung, fester Fehlt-Satz, unscharf belegt kennzeichnen"]
    GR --> S[("SQLite: questions und llm_calls")]
    GR --> ANT["Antwort mit Verweisen und Pfadketten, auf der Karte hervorhebbar"]

    Z["Kostenbremse: 0,05 USD je Frage, globales Limit"] -.-> QE
    Z -.-> P
```

Zur Oberfläche: `GET /api/investigations/{id}/path?a=<entity_id>&b=<entity_id>` liefert bis zu 3 Pfade (bis 6 Stationen) für „Verbindung finden“. Die Pfeile der Antwortkette zeigen seit A-V4.2 in Beziehungsrichtung („BMW ← CATL → Volkswagen“), die Pfad-Chips zeigen die Richtung zusätzlich.

## Karten-Daten und Vorschläge (ohne Modellaufruf)

```mermaid
flowchart TD
    L["Öffnen einer Untersuchung: GET /api/investigations/id"] --> LD["load_investigation: Entitäten, Kanten, Belege, Schritte"]
    LD --> RV["Relevanz je Firma und Kante aus Fragen-Embeddings, in_question, summary je Firma"]
    RV --> UI["Oberfläche: Kernnetz = größtes Netz plus Firmen aus der Frage, Inseln eingeklappt, Bündel, Klartext-Kante, Firmen-Kurzübersicht"]
    SG["GET /api/investigations/id/suggestions"] --> SGF["suggestions: bis zu 6 Fragen aus Graph und Pfaden, deterministisch"]
    SGF --> UI
    PT["GET /api/investigations/id/path"] --> UI
    ST["GET /api/investigations/id/status"] --> UI2["Fortschrittsanzeige (Prozent und Restzeit, Fehlermeldungen)"]
    UI --> TF["Zeitfilter Alle, Aktuell, Früher, Offen"]
```

Alles in diesem Ablauf ist kostenlos, die einzigen Modellaufrufe der Oberfläche sind Recherche, Erweiterung, Zusammenführung und Folgefrage.

## SQLite-Tabellen

| Tabelle | Zweck |
|---|---|
| `investigations` | Eine Untersuchung: Frage, Status, Fortschritt, Kosten, Laufzeit, Prompt-Version, Statistik (`stats_json`) |
| `research_steps` | Schritte einer Untersuchung (Start und Erweiterungen) mit Frage, Zählung und Fragen-Embedding, Grundlage der Schritt-Chips und der Relevanz |
| `sources` | Geladene Quellen mit URL, Titel, Ladefehler und Volltext |
| `chunks` | Abschnitte je Quelle mit Embedding (BLOB) und Markierung, ob extrahiert |
| `entities` | Normalisierte Entitäten mit Schlüssel, Name und Typ, eindeutig je Untersuchung |
| `aliases` | Abweichende Schreibweisen einer Entität |
| `relations` | Beziehungen Subjekt, Prädikat, Objekt mit Zeitbezug, Gate-Status und Nutzerentscheidung |
| `evidence` | Zitate je Beziehung mit Verweis auf den Abschnitt und Gate-Status |
| `questions` | Folgefragen mit Modus, Antwort, Kontext-IDs, Modell, Tokens, Kosten, Latenz |
| `llm_calls` | Jeder Modellaufruf mit Zweck, Modell, Tokens, Kosten, Fehler; Grundlage der Kostenbremse |

## Endpunkte

| Methode und Pfad | Zweck |
|---|---|
| `GET /healthz` | Lebenszeichen, immer offen |
| `GET /` | Oberfläche |
| `POST /api/investigations` | Neue Untersuchung (Hintergrundlauf), nur eine gleichzeitig |
| `GET /api/investigations` | Liste |
| `GET /api/investigations/{id}` | Karte mit Relevanz und Kurzübersichten |
| `GET /api/investigations/{id}/status` | Status, Schritt, Fehler |
| `POST /api/investigations/{id}/extend` | Karte erweitern |
| `POST /api/investigations/{id}/ask` | Folgefrage, `mode` rag oder graph |
| `GET /api/investigations/{id}/path?a=&b=` | Pfade zwischen zwei Entitäten |
| `GET /api/investigations/{id}/suggestions` | Vorschlagsfragen ohne Modell |
| `GET /api/investigations/{id}/export` | JSON-Export |
| `GET /api/investigations/{id}/report` | Bericht als Markdown |
| `POST /api/import` | JSON importieren (bis 30 MB), danach Zusammenführung |
| `POST /api/relations/{rel_id}/decision` | Kante bestätigen, verwerfen, zurücksetzen |
| `GET /api/chunks/{chunk_id}` | Quellabschnitt zu einem Beleg |
| `GET /api/costs` | Gesamtkosten und Kosten nach Zweck |

Die Umgebungsvariablen mit Standardwerten stehen in der Tabelle in `README.md` (Abschnitt Deployment).

## Komponenten

| Datei | Aufgabe |
|---|---|
| `app/main.py` | FastAPI: Oberfläche, JSON-API, Basic Auth, `/healthz`, Hintergrundlauf der Untersuchung |
| `app/graphinfo.py` | Relevanz je Firma und Kante, Kurzübersicht je Firma, Vorschlagsfragen (reine Funktionen, kein Modell) |
| `app/gap.py` | Lückenprüfung (nur mit `GAP_CHECK=1`) |
| `app/report.py` | Bericht als Markdown |
| `app/conflicts.py` | Mögliche Widersprüche zwischen Kanten |
| `app/cli.py` | Kommandozeile: run, ask, list, costs, export, import, resolve, extend |
| `app/config.py` | Einstellungen aus Umgebungsvariablen, Key-Nachladen unter Windows |
| `app/pipeline.py` | Ablaufsteuerung der Recherche und der Erweiterung, Statistik, Speichern |
| `app/resolve.py` | Entitäten zusammenführen (Regeln, Modell, Guard `guard_llm_group`), Kanten umhängen |
| `app/search.py` | SearXNG-Abfrage, Domain-Limit, Rückfall-Suchanfrage |
| `app/fetch.py` | Seiten laden (httpx), Text mit trafilatura, Wiederholung bei 403 mit Bot-Kennung |
| `app/chunking.py` | Text in überlappende Abschnitte teilen |
| `app/llm.py` | OpenAI-Aufrufe, Embeddings, Structured Output, Kostenzähler |
| `app/extract.py` | Extraktion je Abschnitt, Gate-Aufruf, Eskalation nano zu mini |
| `app/gate.py` | Evidenz-Gate als reine Funktion |
| `app/normalize.py` | Normalisierung von Text und Entitätsnamen |
| `app/prompts.py` | Prompts und JSON-Schemas mit Versionen |
| `app/retrieval.py` | Vektorsuche, Entitätserkennung, Kanten-Nachbarschaft, Pfadsuche (`find_paths`, `orient_path`), Kontextaufbau |
| `app/answer.py` | Folgefrage: Budgetprüfung, Kontext je Modus, Antwortmodell, Speichern |
| `app/db.py` | SQLite-Schema und Zugriffe, Export und Import |
| `app/pricing.py` | Preise je Modell und Kostenberechnung |
| `app/static/` | Oberfläche (HTML, Vanilla JS, Cytoscape.js lokal) |
