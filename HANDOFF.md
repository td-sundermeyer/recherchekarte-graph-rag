# Übergabe Recherchekarte

Stand: 2026-10-04 abends | Zuletzt: Claude Code

## Zustand
- Etappen 0 bis 3 erledigt. App läuft lokal vollständig: Recherche, Karte, Belegpanel, Folgefragen RAG/Graph, Liste, Export/Import, Kostenanzeige.
- Etappe 4 vorbereitet (Dockerfile, .dockerignore, Basic Auth im Code, /healthz), aber NICHT deployt.
- 43 pytest grün.

## Lokal starten
- `.venv\Scripts\python -m uvicorn app.main:app --port 8000`, dann http://127.0.0.1:8000
- Direktlink auf eine Untersuchung: http://127.0.0.1:8000/#5

## Messwerte (gpt-5.4-nano Extraktion, gpt-5.4-mini Antworten)
- Batterie-Frage, 10 Quellen: 19 bis 21 Kanten, Gate-Quote 95 bis 100 %, 0,7 bis 1,0 Cent, 13 bis 19 s.
- TSMC-Frage, 10 Quellen: 45 Kanten (41 belegt, 0 unbelegt), 1,3 Cent, 22 s.
- Folgefrage: 0,4 bis 0,5 Cent, 2 bis 3 s. Graph-Modus liefert bei Lieferbeziehungen vollständigere Antworten als RAG.
- OpenAI-Kosten gesamt bisher ca. 0,08 USD.

## Prompt-Versionen
Extraktion V2, Antwort V2, Suchanfragen V1. Details und Gründe in `docs/prompts.md`, Fehler in `docs/fehler.md`.

## Bekannte Schwächen (bewusst nicht gelöst, Bauplan: nach dem Kurs)
- Entitätsauflösung nur einfach: „TSMC“ und „Taiwan Semiconductor Manufacturing“ bleiben getrennte Knoten (Abkürzungen).
- Typzuordnung des Modells schwankt (AMD mal Unternehmen, mal Marke).
- Kantenbeschriftungen bei dichten Graphen eng.

## Nächster Schritt
Etappe 4 Deployment, braucht Dorian:
1. A-Record `recherche` auf <SERVER-IP> bei All-Inkl.
2. Freigabe, dass Claude die Coolify-Application aus dem privaten Repo anlegt (Rückfrage-Pflicht Coolify-Einstellungen).
3. In Coolify: `OPENAI_API_KEY`, `BASIC_AUTH_USER`, `BASIC_AUTH_PASS` eintragen (Dorian), Volume `/data`.
4. Deploy nur nach Freigabe.
Danach Etappe 5 (Demo-Untersuchung, 5 Testfragen in beiden Modi, `docs/eval.md`).

## Offen bei Dorian
- A-Record (bis Di).
- Thema Mo mit Trainerteam abstimmen. Tool ist themenunabhängig.
- Im Browser einmal durchklicken: Kante, Knoten, [K]/[A]-Verweise, „Beide vergleichen“, Export/Import, schmales Fenster.

## Später (nicht in Version 1)
- Abkürzungen als Aliase zusammenführen („Taiwan Semiconductor Manufacturing (TSMC)“ → TSMC).
