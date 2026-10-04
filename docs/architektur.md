# Architektur

Zwei Abläufe: die Recherche-Pipeline (einmal je Untersuchung) und die Folgefrage (beliebig oft je Untersuchung). Beide sind feste Pipelines, keine Agenten.

## Recherche-Pipeline

```mermaid
flowchart TD
    A["Frage"] --> B["nano: 3 Suchanfragen"]
    B --> C["SearXNG: Treffer, höchstens 3 je Domain"]
    U["Eigene URLs, zuerst"] --> D
    C --> D["httpx + trafilatura: Seiten laden und Text extrahieren"]
    D --> E["Abschnitte: 800 Token, 100 Überlappung, höchstens 8 je Quelle"]
    E --> F["Embeddings: text-embedding-3-small"]
    F --> G["Vorfilter: Top 3 je Quelle nach Kosinus zur Frage"]
    G --> H["Extraktion nano: Structured Output, Beziehungen mit Zitat"]
    H --> I{"JSON gültig und Gate-Quote mindestens 50 Prozent?"}
    I -- "ja" --> K
    I -- "nein" --> J["Eskalation mini: gleicher Abschnitt, besseres Ergebnis zählt"]
    J --> K["Evidenz-Gate je Beziehung: belegt, belegt_unscharf, unbelegt"]
    K --> L["Normalisierung und Zusammenführung: Entitäten über Schlüssel, Beziehungen über Subjekt, Prädikat, Objekt"]
    L --> M[("SQLite")]

    Z["Kostenbremse: 0,25 USD je Untersuchung, globales Limit in llm_calls"] -.-> B
    Z -.-> F
    Z -.-> H
    Z -.-> J
```

Hinweise zum Code:
- Fallback für Suchanfragen: Schlagen die Suchanfragen fehl, wird die Frage von Füllwörtern befreit und als einzelne Anfrage genutzt.
- Eskalation (`app/extract.py`): bei ungültigem JSON oder wenn Beziehungen vorhanden sind und weniger als 50 Prozent nicht `unbelegt` sind. Das Mini-Ergebnis wird genommen, wenn es mindestens so viele nicht unbelegte Beziehungen hat wie das Nano-Ergebnis.
- Das Gate läuft bereits in der Extraktion (Quote für die Eskalation) und bestimmt den Status, der in SQLite landet.
- Bei Erreichen der Kostenbremse werden restliche Abschnitte übersprungen, der Lauf endet mit Vermerk.
- Extraktion läuft parallel (4 Threads).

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
    G3 --> G4["Kanten-Nachbarschaft: bis 2 Stationen, höchstens 30 Kanten, verworfene ausgeschlossen"]
    G4 --> G5["Evidenz-Abschnitte der Kanten, höchstens 12"]
    G5 --> G6["Kontext: Kanten mit Verweis K, Abschnitte mit Verweis A, plus Top 5 der Vektorsuche"]

    R2 --> P["Antwortmodell mini mit gleichem Antwortprompt V2"]
    G6 --> P
    P --> GR["Guardrails im Prompt: nur Kontext, Verweis hinter jeder Aussage, Pfade statt direkter Beziehung, fester Fehlt-Satz, unscharf belegt kennzeichnen"]
    GR --> S[("SQLite: questions und llm_calls")]
    GR --> ANT["Antwort mit Verweisen"]

    Z["Kostenbremse: 0,05 USD je Frage, globales Limit"] -.-> QE
    Z -.-> P
```

## SQLite-Tabellen

| Tabelle | Zweck |
|---|---|
| `investigations` | Eine Untersuchung: Frage, Status, Fortschritt, Kosten, Laufzeit, Prompt-Version, Statistik |
| `sources` | Geladene Quellen mit URL, Titel, Ladefehler und Volltext |
| `chunks` | Abschnitte je Quelle mit Embedding (BLOB) und Markierung, ob extrahiert |
| `entities` | Normalisierte Entitäten mit Schlüssel, Name und Typ, eindeutig je Untersuchung |
| `aliases` | Abweichende Schreibweisen einer Entität |
| `relations` | Beziehungen Subjekt, Prädikat, Objekt mit Zeitbezug, Gate-Status und Nutzerentscheidung |
| `evidence` | Zitate je Beziehung mit Verweis auf den Abschnitt und Gate-Status |
| `questions` | Folgefragen mit Modus, Antwort, Kontext-IDs, Modell, Tokens, Kosten, Latenz |
| `llm_calls` | Jeder Modellaufruf mit Zweck, Modell, Tokens, Kosten, Fehler; Grundlage der Kostenbremse |

## Komponenten

| Datei | Aufgabe |
|---|---|
| `app/main.py` | FastAPI: Oberfläche, JSON-API, Basic Auth, `/healthz`, Hintergrundlauf der Untersuchung |
| `app/cli.py` | Kommandozeile: run, ask, list, costs, export, import |
| `app/config.py` | Einstellungen aus Umgebungsvariablen, Key-Nachladen unter Windows |
| `app/pipeline.py` | Ablaufsteuerung der Recherche, Zusammenführung, Statistik, Speichern |
| `app/search.py` | SearXNG-Abfrage, Domain-Limit, Rückfall-Suchanfrage |
| `app/fetch.py` | Seiten laden (httpx), Text mit trafilatura, Wiederholung bei 403 mit Bot-Kennung |
| `app/chunking.py` | Text in überlappende Abschnitte teilen |
| `app/llm.py` | OpenAI-Aufrufe, Embeddings, Structured Output, Kostenzähler |
| `app/extract.py` | Extraktion je Abschnitt, Gate-Aufruf, Eskalation nano zu mini |
| `app/gate.py` | Evidenz-Gate als reine Funktion |
| `app/normalize.py` | Normalisierung von Text und Entitätsnamen |
| `app/prompts.py` | Prompts und JSON-Schemas mit Versionen |
| `app/retrieval.py` | Vektorsuche, Entitätserkennung, Kanten-Nachbarschaft, Kontextaufbau |
| `app/answer.py` | Folgefrage: Budgetprüfung, Kontext je Modus, Antwortmodell, Speichern |
| `app/db.py` | SQLite-Schema und Zugriffe, Export und Import |
| `app/pricing.py` | Preise je Modell und Kostenberechnung |
| `app/static/` | Oberfläche (HTML, Vanilla JS, Cytoscape.js lokal) |
