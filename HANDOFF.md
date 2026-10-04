# Übergabe Recherchekarte

Stand: 2026-10-05 nachts | Zuletzt: Claude Code (Opus als Planer, Arbeit über Sonnet- und Haiku-Unteragenten)

## Zustand
- Etappen 0 bis 3 fertig, alle „Kann“-Funktionen fertig (Kanten bestätigen/verwerfen, Filter inkl. „Knoten ohne Kante ausblenden“, Widersprüche, Weiterrecherche vorbefüllen).
- Etappe 4 vorbereitet, NICHT deployt: Dockerfile (Python 3.12, non-root, `REQUIRE_AUTH=1`, Healthcheck), Basic Auth, `/healthz`.
- Etappe 5 vorläufig: `docs/eval.md` (5 Testfragen, RAG gegen Graph, auf Untersuchung 1). Finale Auswertung erst mit gewähltem Demo-Thema.
- Etappe 6 vorbereitet: `README.md`, `docs/architektur.md` (Mermaid), `docs/praesentation.md` (Foliengliederung, Kennzahlen, Demo-Drehbuch, Reflexion, Vergleichsanleitung), Screenshots in `docs/screenshots/`.
- Demo-Kandidaten in `demo/` (Batterie ID 17, TSMC ID 8, Kamera ID 14) als JSON zum Import, Übersicht in `demo/README.md`.
- Tests: 94 Unit-Tests grün, E2E-Klicktest (Playwright mit Edge, 8 Schritte) grün, alle Tests auch unter Python 3.12.

## Nacht 04./05.10.: was dazukam
- Klicktest der Oberfläche, Darstellung bei dichten Graphen verbessert (Kantenlabels nur bei Hover/Auswahl).
- Code-Review (Sicherheit, Robustheit) mit 13 Funden, alle behoben: SSRF-Schutz beim Abruf, 3-MB-Grenze, Zeitlimits, hängende Untersuchungen nach Neustart, Import nur feste Spalten, nur 1 Recherche gleichzeitig, Kosten sofort protokolliert, Auth-Pflicht im Container, keine stillen Leerergebnisse, keine Key-Fragmente in Fehlertexten. Details `docs/fehler.md`.
- Suche verbessert: SearXNG-Kategorie News zuerst, Shops/Startseiten gefiltert, kurze Suchanfragen (Suchprompt V2), vom Modell ergänzte Namen werden im Code gestrichen (Selection Bias). Kamera 6 → 50 Kanten, Batterie 26 → 43.
- Extraktions-Prompt V3 (Zeitbezug, Richtung gehoert_zu).

## Lokal starten
- `.venv\Scripts\python -m uvicorn app.main:app --port 8000`, dann http://127.0.0.1:8000
- Direktlink: http://127.0.0.1:8000/#17 (Batterie), /#8 (TSMC), /#14 (Kamera)

## Messwerte
- Untersuchung mit 20 angefragten Quellen: 43 bis 104 Kanten, 2 bis 3,6 Cent, 28 bis 45 s.
- Folgefrage: 0,4 bis 0,5 Cent, 2 bis 3 s.
- OpenAI-Kosten Entwicklung gesamt laut `llm_calls`: ca. 0,27 USD (plus wenige Cent aus frühen CLI-Läufen ohne DB).

## Prompt-Versionen
Extraktion V3, Antwort A-V2, Suche S-V2. Siehe `docs/prompts.md`.

## Bekannte Schwächen (bewusst, Bauplan: nach dem Kurs)
- Entitätsauflösung einfach (Abkürzungen wie TSMC und Taiwan Semiconductor Manufacturing getrennt).
- Typzuordnung des Modells schwankt.
- SSRF-Schutz ohne IP-Pinning (DNS-Rebinding theoretisch möglich), App ist aber hinter Basic Auth.
- In der Liste stehen Testläufe (z. B. „Test“ mit Fehler, Importkopien). Löschen nur nach Rückfrage, eine Löschfunktion gibt es nicht.

## Wofür Claude Dorian braucht
1. A-Record `recherche` auf <SERVER-IP> bei All-Inkl.
2. GitHub: der Coolify-App `td-sundermeyer-coolify` Zugriff auf `recherchekarte` geben (github.com/settings/installations, App konfigurieren, Repository access). Geprüft 05.10.: die App sieht bisher nur `landingpage`.
3. Freigabe: Coolify-Application aus dem privaten Repo anlegen (Projekt „n8n Project“ oder neues Projekt, Dorian entscheidet).
4. In Coolify selbst eintragen: `OPENAI_API_KEY`, `BASIC_AUTH_USER`, `BASIC_AUTH_PASS`. Persistentes Volume für `/data` (Named Volume, sonst Schreibrechte prüfen).
5. Freigabe für den Deploy.
6. Demo-Thema wählen (nach Abstimmung mit dem Trainerteam), dann finale Auswertung mit `python -m scripts.eval <id>` und Spalte „Korrekt?“ bewerten.
7. Einmal selbst durchklicken.
8. Vergleiche in NotebookLM, Perplexity, ChatGPT (Anleitung in `docs/praesentation.md`), Gamma-Folien.

## Später (nicht in Version 1)
- Abkürzungen als Aliase zusammenführen.
- Untersuchungen in der Oberfläche löschen.
