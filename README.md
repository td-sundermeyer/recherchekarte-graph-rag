# Recherchekarte

**Evidence-backed relationship maps from open web sources, with graph-based RAG.**

[![tests](https://github.com/td-sundermeyer/recherchekarte-graph-rag/actions/workflows/tests.yml/badge.svg)](https://github.com/td-sundermeyer/recherchekarte-graph-rag/actions/workflows/tests.yml)

![Recherchekarte answering "How are BMW and Volkswagen connected?" with two paths on the map and the quotes behind every edge](docs/screenshots/11_antwort_pfade.png)

Ask who supplies whom or who holds stakes in whom. Instead of a paragraph, you get a map you can check: **every edge points to a verbatim quote from a public source, and plain Python verifies the quote is really there.**

**[Try the live demo](https://td-sundermeyer.github.io/recherchekarte-graph-rag/#36)**: click through finished research maps with all quotes, paths and the summary. No login, no costs. ([how the demo works](scripts/demo/))

| Built in | Automated tests | Cost per research | Graded |
|:---:|:---:|:---:|:---:|
| **6 days** | **225 passing** | **≈ 4.4 cents** | **358 / 360** |

<sub>🇩🇪 Recherchekarte beantwortet Fragen zu Beziehungen zwischen Unternehmen mit einer prüfbaren Karte statt mit Fließtext. Ausführliche deutsche Doku: [README.de.md](README.de.md)</sub>

## How it works

```mermaid
flowchart LR
    Q[Question] --> W[Web search<br/>SearXNG]
    W --> X[LLM extracts relations<br/>with verbatim quote]
    X --> G{Evidence gate<br/>plain Python}
    G -->|quote found| M[Map]
    G -->|not found| U[marked unbacked]
    M --> A[Follow-up questions<br/>RAG or graph RAG]
    classDef ai fill:#e6f4ee,stroke:#067054,color:#111
    classDef code fill:#eeeeee,stroke:#555555,color:#111
    class X,A ai
    class W,G,M,U code
```
<sub>Green: language model · Grey: deterministic code</sub>

A fixed pipeline, no agents: cheaper, reproducible, easier to check. One SQLite file holds everything, embeddings included. No graph or vector database needed.

<table>
<tr>
<td width="50%"><img src="docs/screenshots/17_lagebild.png" alt="Situation summary with key statements and surprising indirect connections"></td>
<td width="50%"><img src="docs/screenshots/02_beleg.png" alt="Evidence panel showing the verbatim quote behind an edge"></td>
</tr>
<tr>
<td><b>Summary:</b> key statements with evidence, plus hidden indirect connections.</td>
<td><b>Evidence:</b> the quote behind each edge, its source and gate status.</td>
</tr>
</table>

## What I found

- **Graph RAG helps most on multi-hop questions** ("How are BMW and Volkswagen connected?") and shared suppliers. On single facts both are equal, and graph RAG costs about 1.6 times as much. [Evaluation](docs/eval_uebersicht.md)
- **The gate catches what the model invents:** 96 % of quotes in the final demo passed, the rest are visibly marked.
- **Total OpenAI cost of the whole development: about 1.35 USD.** Hard cost limits are built into the code.

## How I built it with AI

I set scope, rules and evaluation. Claude Code wrote most of the code, inside guard rails:

- **[AGENTS.md](AGENTS.md):** rules for every AI assistant, including what needs my approval (deploys, deletions, secrets, costs).
- **[.claude/agents/](.claude/agents/):** three subagents on smaller models for building, testing and looking up docs.
- **[docs/prompts.md](docs/prompts.md)** and **[docs/fehler.md](docs/fehler.md):** every prompt version and every bug, with date and reason.

## Honest limits

- "Backed" means the quote is in the source, not that the source is right.
- The map shows what the search found, not the whole world.
- Graph RAG here is a simple variant (edge neighbourhood plus source text), not Microsoft GraphRAG.

<details>
<summary><b>Tech stack and running it locally</b></summary>

Python 3.12 · FastAPI · SQLite · numpy · trafilatura · rapidfuzz · OpenAI (gpt-5.4-nano, gpt-5.4-mini, text-embedding-3-small) · SearXNG · Cytoscape.js · Docker · Coolify

Requires an `OPENAI_API_KEY` environment variable. In PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m pytest -q
.venv\Scripts\python -m uvicorn app.main:app --port 8000
```

Then open http://127.0.0.1:8000. Settings: [.env.example](.env.example). Demo data to import: [demo/](demo/).
</details>

---

Capstone project of a full-time AI analyst program, built 4 to 9 October 2026. Interface and detailed docs in German.
Built by [Timo Dorian Sundermeyer](https://td-sundermeyer.de) · [LinkedIn](https://www.linkedin.com/in/timo-dorian-sundermeyer)
