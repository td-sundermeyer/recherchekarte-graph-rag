# Recherchekarte: Regeln für KI-Assistenten

Zuerst die zentrale `../AGENTS.md` beachten. Verbindlicher Bauplan ist die Notion-Seite
„Projekt: Recherchekarte (KI-Analyst Abschlussprojekt)“ https://app.notion.com/p/3ef84fce0dbf81ba974ce7347ee6b48a
Umfang, Architektur und Etappen sind entschieden. Nicht neu verhandeln, keine neuen Features.
Neue Ideen nur unter „Später“ in `HANDOFF.md`.

## Rahmen
- Präsentation Fr 09.10.2026. Feature-Freeze Mi 07.10. abends. Do nur Fehlerbehebung, Demo-Daten, Präsentation.
- Abbruchkriterium Di 06.10. 18 Uhr: Läuft die Pipeline nicht durchgängig, Deployment streichen und lokal präsentieren.
- Fertig schlägt perfekt.

## Technik
- Python 3.12 (Docker), lokal läuft 3.14. FastAPI, Uvicorn, httpx, trafilatura, rapidfuzz, numpy, openai.
- Frontend: eine HTML-Seite, Vanilla JS, Cytoscape.js lokal unter `app/static/` (kein CDN, kein Build).
- Speicher: SQLite unter `DB_PATH` (lokal `data/recherche.db`, produktiv `/data/recherche.db`).
  Embeddings als BLOB, Kosinus mit numpy. Keine Graph- oder Vektordatenbank.
- Suche: SearXNG `https://searxng.td-sundermeyer.de/search?q=...&format=json` (am 04.10. geprüft, liefert JSON).
- Modelle nur über Umgebungsvariablen (`EXTRACT_MODEL`, `ESCALATE_MODEL`, `ANSWER_MODEL`, `EMBED_MODEL`), siehe `.env.example`.
- Evidenz-Gate und Normalisierung sind reine Funktionen mit pytest-Tests. Status nur `belegt`, `belegt_unscharf`, `unbelegt`.
- Begriffe: „graphgestützte RAG“, „Pipeline“. Nicht „Agent“, nicht „Microsoft GraphRAG“.

## Befehle (lokal, PowerShell im Projektordner)
- Umgebung: `python -m venv .venv` und `.venv\Scripts\python -m pip install -r requirements.txt`
- Tests (kein echter API-Aufruf, `tests/conftest.py` sperrt ihn): `.venv\Scripts\python -m pytest -q`
- Untersuchung starten (speichert in SQLite, JSON-Kopie nach `runs/`): `.venv\Scripts\python -m app.cli run "Frage" --sources 10 [--urls ...] [--urls-file datei]`
- Frage stellen: `.venv\Scripts\python -m app.cli ask <id> "Frage" --mode rag|graph|both`
- Übersicht: `.venv\Scripts\python -m app.cli list` und `... costs` (Kosten nach Zweck und Modell)
- Namen zusammenführen (Entitätsauflösung, ca. 0,1 Cent je Untersuchung): `.venv\Scripts\python -m app.cli resolve <id>|all [--no-llm] [-v]`. Deterministische Beschreibungswort-Regel und Schutz gegen falsche LLM-Gruppen (Geschwisterfirmen, mehrdeutige Kurznamen, Werke) siehe `docs/fehler.md`. Läuft automatisch nach Recherche, Erweiterung, Import und beim Serverstart für alte Untersuchungen (`AUTO_RESOLVE=0` schaltet den Start ab).
- Untersuchung erweitern (hängt Quellen, Knoten und Kanten an, löst danach auf): `.venv\Scripts\python -m app.cli extend <id> "Frage" --sources 10`. API: `POST /api/investigations/{id}/extend`, Pfade: `GET /api/investigations/{id}/path?a=<entity_id>&b=<entity_id>`.
- Gründliche Recherche (2026-10-06): `POST /api/investigations` mit `depth` 1 (schnell, Standard), 2 oder 3. Nach dem ersten Lauf folgen depth-1 Erweiterungsrunden mit je 2 Fragen („Welche Lieferanten, Kunden und Beteiligungen hat {Firma}?“, je 8 Quellen, Ausgangsfrage als Kontext für die Suchanfragen). Zielfirmen: Firmen mit den meisten verlässlichen Kanten, eine aus der Frage genannte mit wenigen Kanten zuerst, nie dieselbe zweimal. `step` beginnt dann mit „Runde 2 von 3: …“, `/status` liefert `depth` und `round`. CLI: `run "Frage" --sources 12 --depth 3`. Bricht eine Runde ab, bleibt die Untersuchung fertig, Notiz in `stats.notes` und `last_extend_error`. Kosten etwa 12 bis 15 Cent.
- Löschen: `DELETE /api/investigations/{id}` (204, 404, 409 solange laeuft/Erweiterung). Löscht Quellen, Abschnitte, Graph, Fragen, Schritte; `llm_calls` bleiben ohne Bezug (Gesamtkosten stimmen).
- Sichern und laden: `.venv\Scripts\python -m app.cli export <id> datei.json` und `... import datei.json`
- E2E-Klicktest (Edge, nur dev, `requirements-dev.txt`, startet Server auf Port 8014, ein Frage-Aufruf unter 1 ct, arbeitet auf einer Kopie der Datenbank): `$env:E2E=1; .venv\Scripts\python -m pytest tests/e2e -q`
- Tempo und Lückenprüfung: `EXTRACT_WORKERS` (parallele Extraktionsaufrufe, Default 8). `GAP_CHECK=1` schaltet die Lückenprüfung ein (Default aus, Messung siehe `docs/fehler.md`). Bericht als Markdown: `GET /api/investigations/{id}/report`.
- Gate 2 (inhaltliche Prüfung mit nano, Felder `verify_verdict`, `verify_issue`, `verify_note` je Kante): `VERIFY=1` (Standard), `VERIFY_REASONING_EFFORT=medium`. CLI: `.venv\Scripts\python -m app.cli verify <id>|all [--redo]`. Läuft nach Recherche und Erweiterung, ca. 2 bis 3 Cent je Untersuchung.
- Vorfilter: `PREFILTER_MIN_SIM` (Default 0.35, Kosinus-Untergrenze für Abschnitte, 0 = aus, Messung in `docs/fehler.md`).
- Karten-Daten (`GET /api/investigations/{id}`): je Entität `relevance`, `in_question`, `summary` (Nachbarn nach Rolle), je Kante `relevance` (Fragen-Embeddings in `research_steps.question_embedding`, beim ersten Laden nachgerechnet, ohne Key `null`). Folgefragen ohne LLM: `GET /api/investigations/{id}/suggestions`.
- Globale Kostenbremse `MAX_TOTAL_COST_USD` (Default 5.0), je Frage 0,05 USD.
- Server: `.venv\Scripts\python -m uvicorn app.main:app --reload --port 8000`, Oberfläche unter http://127.0.0.1:8000
  (Basic Auth nur aktiv, wenn `BASIC_AUTH_USER` und `BASIC_AUTH_PASS` gesetzt sind; `/healthz` immer offen).
- Der Key liegt als Benutzer-Umgebungsvariable `OPENAI_API_KEY`. Nach dem Setzen ist VS Code evtl. noch nicht neu gestartet,
  dann liest `app/config.py` ihn aus der Windows-Benutzerumgebung nach.

## Kosten
- Budget gesamt 5 bis 10 €. Guthaben prepaid (7,82 $ am 04.10.), geteilt mit einem anderen Projekt.
- Harte Grenze 0,25 $ pro Untersuchung im Code, Gesamtzähler in `llm_calls`.
- In der Entwicklung über 2 € nur nach Rückfrage bei Dorian.
- Preise vor Nutzung in aktueller OpenAI-Doku prüfen und in `app/pricing.py` mit Datum eintragen.
- Der OpenAI-Key läuft um den 03.11.2026 ab.

## Prozesse
- Testserver nur über ihren Port beenden: `Get-NetTCPConnection -LocalPort <port> -State Listen | % { Stop-Process -Id $_.OwningProcess }`.
  Nie `taskkill /IM python.exe` oder alle Python-Prozesse beenden, das trifft andere Programme auf Dorians Rechner (Vorfall 04.10.).

## Live-Betrieb (seit 05.10.2026)
- Live unter https://recherche.td-sundermeyer.de (Basic Auth). Coolify-App `recherchekarte`, UUID `whxa3dhtv8gsjs8eabv6iab1`, Projekt „n8n Project“, production. Volume `recherche-data` unter `/data`.
- **Jeder Push auf `main` löst automatisch einen Deploy aus** (GitHub-App-Webhook). Deshalb Push nur nach Dorians Freigabe.
- Geheimnisse `OPENAI_API_KEY`, `BASIC_AUTH_USER`, `BASIC_AUTH_PASS` trägt Dorian in Coolify ein. Nach Änderung App neu starten (`control restart`).
- Anlegen von Coolify-Apps geht nicht per MCP, nur über die REST-API mit dem Token aus `COOLIFY_MCP_TOKEN_CLAUDE` (nie ausgeben).

## Rückfrage-Pflicht
Deploy, Push auf `main` (= Deploy), Löschen, DNS, Firewall, Coolify-Einstellungen,
Geheimnisse, API-Kosten über 2 €. Geheimnisse nie im Chat, nie im Repo. `.env` steht in `.gitignore`.

## Modelle und Unteragenten (Claude Code)
- Hauptsitzung Sonnet. Opus nur für Architekturentscheidungen oder einen Fehler nach zwei Fehlversuchen,
  dann Dorian sagen: „Bitte jetzt mit /model auf Opus wechseln, Grund: …“.
- `.claude/agents/umsetzer.md` (sonnet): Code nach klarer Vorgabe.
- `.claude/agents/pruefer.md` (haiku): Tests, Linter, Testläufe, Logs zusammenfassen.
- `.claude/agents/doku-recherche.md` (haiku): aktuelle Doku nachschlagen.
- Scheitert ein Unteragent zweimal an derselben Aufgabe, übernimmt die Hauptsitzung.

## Nachweise für die Präsentation (laufend pflegen)
- `docs/prompts.md`: Prompt-Versionen mit Datum, Grund und behobenem Fehler.
- `docs/fehler.md`: Fehler und Lösungen.
- `docs/eval.md`: Vergleich RAG gegen Graph (Etappe 5).

## Übergabe
Nach jeder Etappe: `HANDOFF.md` überschreiben, committen, in Notion nur den Abschnitt „Übergabe“ minimal anpassen.
