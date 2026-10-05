"""Antwort auf Fragen zu einer Untersuchung: RAG oder graphgestützt."""
from __future__ import annotations

from . import db, llm
from .config import Settings, get_settings
from .prompts import ANSWER_PROMPT_VERSION, ANSWER_SYSTEM
from .retrieval import build_context, match_entities, match_entities_llm


class TotalBudgetExceeded(Exception):
    pass


def check_total_budget(settings: Settings) -> None:
    total = db.total_cost_usd()
    if total >= settings.max_total_cost_usd:
        raise TotalBudgetExceeded(
            f"Gesamtbudget {settings.max_total_cost_usd:.2f} USD erreicht (bisher {total:.4f} USD). "
            "MAX_TOTAL_COST_USD erhöhen, um weiterzumachen."
        )


def answer_question(investigation_id: int, question: str, mode: str, settings: Settings | None = None) -> dict:
    if mode not in ("rag", "graph"):
        raise ValueError("mode muss 'rag' oder 'graph' sein")
    settings = settings or get_settings()
    check_total_budget(settings)
    # Jeder bezahlte Aufruf wird sofort protokolliert, auch wenn danach eine Ausnahme fliegt.
    tracker = llm.CostTracker(settings.max_cost_per_question_usd,
                              on_call=lambda c: db.log_calls([c], investigation_id=investigation_id))

    chunk_ids, chunk_texts, matrix = db.load_chunks(investigation_id)
    if not chunk_ids:
        raise ValueError("Die Untersuchung hat keine Abschnitte mit Embedding.")
    data = db.load_investigation(investigation_id, with_relevance=False)
    qvec = llm.embed(tracker, settings.embed_model, [question], "answer_embed")[0]

    seeds: list[int] = []
    explicit: list[int] = []
    if mode == "graph":
        ents = data["entities"]
        seeds = explicit = match_entities(question, ents)
        if not seeds:
            seeds = match_entities_llm(tracker, settings, question, ents)
    ctx = build_context(mode, data["relations"], seeds, chunk_ids, chunk_texts, matrix, qvec,
                        db.chunk_sources(investigation_id), path_seed_ids=explicit)
    user = f"Kontext:\n{ctx['text']}\n\nFrage: {question}"
    out, call = llm.text(tracker, settings.answer_model, ANSWER_SYSTEM, user,
                         settings.answer_reasoning_effort, f"answer_{mode}")
    if not call.ok:
        raise RuntimeError(f"Antwort fehlgeschlagen: {call.error}")
    answer_calls = [c for c in tracker.calls if c.purpose == f"answer_{mode}"]
    tin = sum(c.input_tokens for c in answer_calls)
    tout = sum(c.output_tokens for c in answer_calls)
    latency = sum(c.latency_s for c in tracker.calls)
    cost = tracker.total_usd
    qid = db.save_question(investigation_id, question, mode, out, ctx["context_ids"], settings.answer_model,
                           tin, tout, cost, latency, paths=ctx.get("paths"))
    return {
        "answer": out, "context_ids": ctx["context_ids"], "graph_used": ctx["graph_used"],
        "model": settings.answer_model, "tokens_in": tin, "tokens_out": tout, "cost_usd": cost,
        "latency_s": latency, "question_id": qid, "prompt_version": ANSWER_PROMPT_VERSION,
        "paths": ctx.get("paths", []),
    }
