# Recherchekarte

**Evidence-backed relationship maps from open web sources, with graph-based RAG.**

![Recherchekarte answering "How are BMW and Volkswagen connected?" with two paths on the map and the quotes behind every edge](docs/screenshots/11_antwort_pfade.png)

Ask who supplies whom, who holds stakes in whom, who works with whom. Recherchekarte does not answer with a paragraph of text. It answers with a map you can check: every edge points to a verbatim quote from a public source, and plain Python code verifies that the quote really appears in that source before the edge counts as backed.

> **Kurzfassung auf Deutsch:** Recherchekarte beantwortet Fragen zu Beziehungen zwischen Unternehmen mit einer prüfbaren Karte statt mit Fließtext. Jede Kante hängt an einem wörtlichen Zitat aus einer öffentlichen Quelle, und ein Prüfschritt im Code (kein Sprachmodell) kontrolliert, ob das Zitat wirklich dort steht. Folgefragen lassen sich mit klassischer RAG oder mit graphgestützter RAG beantworten, beides wurde systematisch verglichen. Die ausführliche deutsche Dokumentation steht in [README.de.md](README.de.md).

## Why

Language models state relationships like "A supplies B" with confidence, even when the source does not say so. If you research for a living, you can only trust such a claim if you can trace it back to a specific sentence. So the question behind this project was:

*Can you build a connected relationship map from open web sources where every edge is backed by a verbatim quote, and does graph-based RAG answer relationship questions better than plain RAG over the same text?*

## What it does

- **Research:** turns a question into search queries, pulls public web pages through a self-hosted SearXNG, extracts the text and splits it into chunks.
- **Extraction with proof:** a small model extracts relationships, each with the exact quote it is based on.
- **Evidence gate:** a pure, tested function checks every quote against its source chunk and labels the edge *backed*, *loosely backed* or *unbacked*. No model involved.
- **Entity resolution:** merges name variants of the same company (rules first, a small model for abbreviations, guard rails in code against false merges).
- **The map:** interactive graph with an evidence panel, core network view, time filter (current, past, unclear), key players, contradiction markers, and "find connection" between any two companies.
- **Follow-up questions** in three modes: plain RAG, graph RAG (edge neighbourhood plus shortest paths between the companies you ask about), or both side by side. Every statement in an answer links to its edge or source chunk.
- **Cost control:** live cost display and hard limits in code, per research, per question and in total.

<table>
<tr>
<td width="50%"><img src="docs/screenshots/17_lagebild.png" alt="Situation summary with key statements and surprising indirect connections"></td>
<td width="50%"><img src="docs/screenshots/02_beleg.png" alt="Evidence panel showing the verbatim quote behind an edge"></td>
</tr>
<tr>
<td>Situation summary: key statements, each with its evidence, plus surprising indirect connections.</td>
<td>Evidence panel: the quote behind an edge, its source and the gate status.</td>
</tr>
</table>

## How it works

A fixed pipeline, no agents. Cheaper, reproducible and easier to check.

```mermaid
flowchart LR
    Q[Question] --> S[Search queries<br/>small LLM]
    S --> W[SearXNG<br/>public web]
    W --> C[Text extraction<br/>chunks + embeddings]
    C --> X[Relation extraction<br/>with verbatim quote]
    X --> G{Evidence gate<br/>pure Python}
    G --> R[Entity resolution]
    R --> M[Map + evidence panel]
    M --> A[Follow-up questions<br/>RAG or graph RAG]
```

Storage is a single SQLite file, embeddings included (cosine similarity with numpy). No graph database, no vector database. The frontend is one HTML page with vanilla JavaScript and Cytoscape.js, no build step.

## Results

- **RAG vs. graph RAG**, compared on three topics (battery cells, TSMC, camera sensors) and five question types: graph RAG helps with multi-hop connections and shared suppliers. On single facts and "nothing found" cases both are equally good, while graph RAG costs about 1.6 times as much. And it can only be as good as the extracted edges.
- **Final demo:** 23 sources read, 88 edges, 124 entities, 96 % of quotes passed the evidence gate, 4.4 cents and 62 seconds per research.
- **Total OpenAI cost of the whole development:** about 1.35 USD across 1,268 model calls.
- **233 automated tests**, plus an end-to-end click test in the browser.

Evaluation details (German): [overview](docs/eval_uebersicht.md), [v2](docs/eval_v2.md), [final v3](docs/eval_v3.md).

## How I built it with AI

I defined scope, rules, evaluation and acceptance. Claude Code wrote most of the code, inside guard rails I set up for it:

- **[AGENTS.md](AGENTS.md):** project rules for every AI assistant. Scope freeze, cost budget, security rules and the list of actions that need my approval (deploys, deletions, secrets, spending above 2 €).
- **[.claude/agents/](.claude/agents/):** three subagents on smaller models: one implements, one runs tests and reads logs, one looks up current documentation.
- **[docs/prompts.md](docs/prompts.md):** every prompt version with date, reason and the bug it fixed.
- **[docs/fehler.md](docs/fehler.md):** log of errors and how they were solved.
- **Security and robustness review:** 13 findings (among them SSRF protection, size limits, timeouts), all fixed.

The point was not to let AI build something unchecked. Every edge has a quote, every prompt change has a reason, every euro has a limit.

## Honest limits

- The gate checks that a quote is in the source, not that the source is right. "Backed" is not proof of truth.
- The map shows the sources the search found, not the whole world. "No connection on the map" does not mean "no connection".
- Entity resolution is a compromise: one or two name variants per run stay separate.
- Graph RAG here is a simple variant (edge neighbourhood plus source chunks), not Microsoft GraphRAG.
- Text goes to the OpenAI API (US). So: public sources only, no confidential data.

## Tech stack

Python 3.12 · FastAPI · SQLite · numpy · trafilatura · rapidfuzz · OpenAI (gpt-5.4-nano, gpt-5.4-mini, text-embedding-3-small) · SearXNG · Cytoscape.js · Docker · Coolify on a Hetzner server

## Run it locally

Requires Python 3.12+ and an `OPENAI_API_KEY` environment variable. In PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m pytest -q
.venv\Scripts\python -m uvicorn app.main:app --port 8000
```

Then open http://127.0.0.1:8000. All settings are listed in [.env.example](.env.example). Demo data to import is in [demo/](demo/).

## Context

Built in six days (4 to 9 October 2026) as the capstone project of a full-time AI analyst program. Presented on 9 October 2026 and graded 358 of 360 points. The interface and the detailed documentation are in German.

Built by [Timo Dorian Sundermeyer](https://td-sundermeyer.de) · [LinkedIn](https://www.linkedin.com/in/timo-dorian-sundermeyer)
