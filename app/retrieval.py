"""Retrieval: Vektorsuche, Entitätserkennung in der Frage, Graph-Nachbarschaft, Kontextaufbau."""
from __future__ import annotations

import re
from collections import deque

import numpy as np

from . import llm
from .normalize import normalize_entity
from .prompts import MATCH_ENTITIES_SCHEMA, MATCH_ENTITIES_SYSTEM

STATUS_RANK = {"belegt": 2, "belegt_unscharf": 1, "unbelegt": 0}
# Gedeckelt 05.10.: 42 Kontexte verwässerten die Antwort und kosteten doppelt
MAX_EVIDENCE_CHUNKS = 8


def vector_search(query_vec, ids: list[int], matrix: np.ndarray, k: int) -> list[tuple[int, float]]:
    """Kosinus-Ähnlichkeit (Matrix und Frage L2-normalisiert), beste zuerst."""
    if not ids or matrix.size == 0:
        return []
    scores = matrix @ np.asarray(query_vec, dtype=np.float32)
    order = np.argsort(-scores, kind="stable")[:k]
    return [(ids[int(i)], float(scores[int(i)])) for i in order]


def _norm_question(question: str) -> str:
    # Wie normalize_entity, aber ohne Rechtsformen zu entfernen, die Wörter der Frage bleiben erhalten
    return " ".join(normalize_entity(w) for w in question.split() if normalize_entity(w))


def match_entities(question: str, entities: list[dict]) -> list[int]:
    """Entitäten, deren Name oder Alias (normalisiert) als Wortfolge in der Frage steht.

    entities: Liste von dicts mit id, name, aliases (Liste), optional key.
    Längere Treffer haben Vorrang, bereits abgedeckte Textstellen zählen nicht doppelt.
    """
    nq = f" {_norm_question(question)} "
    cands: list[tuple[str, int]] = []
    for e in entities:
        keys = {normalize_entity(e["name"]), e.get("key") or ""}
        keys.update(normalize_entity(a) for a in e.get("aliases", []))
        for k in keys:
            if len(k) >= 2:
                cands.append((k, e["id"]))
    cands.sort(key=lambda c: -len(c[0]))
    covered = [False] * len(nq)
    found: list[int] = []
    for key, eid in cands:
        for m in re.finditer(rf"(?<=\s){re.escape(key)}(?=\s)", nq):
            if any(covered[m.start():m.end()]):
                continue
            for i in range(m.start(), m.end()):
                covered[i] = True
            if eid not in found:
                found.append(eid)
            break
    return found


def match_entities_llm(tracker, settings, question: str, entities: list[dict]) -> list[int]:
    """Rückfall: Das Extraktionsmodell wählt gemeinte Entitäten aus der Liste (max. 200 Namen)."""
    names = [e["name"] for e in entities][:200]
    if not names:
        return []
    user = f"Frage: {question}\n\nEntitäten:\n" + "\n".join(f"- {n}" for n in names)
    data, _ = llm.structured(
        tracker, settings.extract_model, MATCH_ENTITIES_SYSTEM, user, MATCH_ENTITIES_SCHEMA,
        "entity_match", settings.extract_reasoning_effort, "entity_match",
    )
    if not data:
        return []
    wanted = set(data.get("names", []))
    # Höchstens 5 Startpunkte, sonst wird der Graph-Kontext bei allgemeinen Fragen zu breit
    return [e["id"] for e in entities[:200] if e["name"] in wanted][:5]


def _bfs(seed_ids, rels: list[dict], max_hops: int, max_edges: int) -> list[int]:
    adj: dict[int, list[dict]] = {}
    for r in rels:
        adj.setdefault(r["subject_id"], []).append(r)
        adj.setdefault(r["object_id"], []).append(r)
    seen_nodes = set(seed_ids)
    frontier = list(dict.fromkeys(seed_ids))
    taken: dict[int, dict] = {}
    out: list[int] = []
    for _ in range(max_hops):
        level: dict[int, dict] = {}
        for n in frontier:
            for r in adj.get(n, []):
                if r["id"] not in taken:
                    level[r["id"]] = r
        ordered = sorted(level.values(), key=lambda r: (-STATUS_RANK.get(r["status"], 0), r["id"]))
        nxt: list[int] = []
        for r in ordered:
            if len(out) >= max_edges:
                return out
            taken[r["id"]] = r
            out.append(r["id"])
            for n in (r["subject_id"], r["object_id"]):
                if n not in seen_nodes:
                    seen_nodes.add(n)
                    nxt.append(n)
        frontier = nxt
        if not frontier:
            break
    return out


def graph_neighborhood(seed_ids: list[int], relations: list[dict], max_hops: int = 2,
                       max_edges: int = 20) -> list[int]:
    """Relation-IDs der Nachbarschaft (ungerichtet). Unbelegte Kanten nur, wenn sonst nichts gefunden wird."""
    usable = [r for r in relations if r.get("user_decision") != "verworfen"]
    good = [r for r in usable if r["status"] in ("belegt", "belegt_unscharf")]
    res = _bfs(seed_ids, good, max_hops, max_edges)
    if not res:
        res = _bfs(seed_ids, usable, max_hops, max_edges)
    return res


def _chunk_label(cid: int, text: str, info: dict) -> str:
    title, url = info.get(cid, ("", ""))
    return f"[A{cid}] (Quelle: {title}, {url})\n{text}"


def build_context(mode: str, relations: list[dict], seed_ids: list[int], chunk_ids: list[int],
                  chunk_texts: list[str], matrix: np.ndarray, query_vec, chunk_info: dict[int, tuple[str, str]],
                  ) -> dict:
    """Liefert {"text", "context_ids", "graph_used"}.

    relations: Relationen mit subject_name, object_name und evidences (wie load_investigation).
    chunk_info: chunk_id -> (Titel, URL).
    """
    text_of = dict(zip(chunk_ids, chunk_texts))
    if mode == "rag":
        hits = vector_search(query_vec, chunk_ids, matrix, 8)
        parts = [_chunk_label(cid, text_of[cid], chunk_info) for cid, _ in hits]
        return {"text": "\n\n".join(parts), "context_ids": [f"A{cid}" for cid, _ in hits], "graph_used": False}
    if mode != "graph":
        raise ValueError(f"Unbekannter Modus: {mode}")

    graph_used = bool(seed_ids)
    edge_ids = graph_neighborhood(seed_ids, relations) if graph_used else []
    by_id = {r["id"]: r for r in relations}
    ctx_ids: list[str] = []
    edge_parts: list[str] = []
    ev_chunks: list[int] = []
    for rid in edge_ids:
        r = by_id[rid]
        evs = sorted(r["evidences"], key=lambda e: -STATUS_RANK.get(e["gate_status"], 0))
        quote = ""
        src = ""
        if evs:
            quote = evs[0]["quote"].replace("\n", " ")
            src = f'(Quelle: {evs[0]["source_title"]}, {evs[0]["source_url"]})'
            if evs[0]["chunk_id"] in text_of and evs[0]["chunk_id"] not in ev_chunks:
                ev_chunks.append(evs[0]["chunk_id"])
        edge_parts.append(
            f'[K{rid}] {r["subject_name"]} —{r["predicate"]}→ {r["object_name"]} '
            f'({r["status"]}, {r["zeitbezug"]}): "{quote}" {src}'
        )
        ctx_ids.append(f"K{rid}")
    chunk_parts: list[str] = []
    seen: set[int] = set()
    vec_hits = [cid for cid, _ in vector_search(query_vec, chunk_ids, matrix, 5)]
    for cid in ev_chunks[:MAX_EVIDENCE_CHUNKS] + vec_hits:
        if cid in seen:
            continue
        seen.add(cid)
        chunk_parts.append(_chunk_label(cid, text_of[cid], chunk_info))
        ctx_ids.append(f"A{cid}")
    text = ""
    if edge_parts:
        text += "KANTEN\n" + "\n".join(edge_parts) + "\n\n"
    text += "ABSCHNITTE\n" + "\n\n".join(chunk_parts)
    return {"text": text, "context_ids": ctx_ids, "graph_used": graph_used}
