# Static demo (GitHub Pages)

The live demo runs without a server and without any model calls.

- `build_demo.py` exports finished investigations through the real API (FastAPI TestClient, no OpenAI key) and copies the frontend.
- `demo-shim.js` answers the frontend's `/api` requests from these files. The path search ("Verbindung finden") is a JavaScript port of `find_paths` and `orient_path` from `app/retrieval.py`.
- `compare_paths.py` checks the port against the real API (120 of 120 random entity pairs identical).
- `check_demo.py` clicks through the demo in headless Edge and saves screenshots.
- `demo-tour.js` is a guided tour in six steps (German or English, by browser language). Each step can click the real interface: open a quote, play an indirect connection, open the summary, show earlier questions. It starts once by itself and can be restarted from the demo note.
- `check_tour.py` runs the tour in both languages and checks that it ends cleanly and does not start again on the next visit.

Everything that needs a server or a language model (new research, follow-up questions, regenerating the summary, import, delete) is switched off and answers with a short notice.

```powershell
.venv\Scripts\python scripts\demo\build_demo.py . <copy of recherche.db> <output folder>
```
