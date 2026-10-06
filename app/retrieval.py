"""Retrieval: Vektorsuche, Entitätserkennung in der Frage, Graph-Nachbarschaft, Kontextaufbau."""
from __future__ import annotations

import re
from collections import deque
from functools import lru_cache
from itertools import combinations

import numpy as np

from . import llm
from .normalize import abbreviation_in_parens, normalize_entity
from .prompts import MATCH_ENTITIES_SCHEMA, MATCH_ENTITIES_SYSTEM

STATUS_RANK = {"belegt": 2, "belegt_unscharf": 1, "unbelegt": 0}
# Gedeckelt 05.10.: 42 Kontexte verwässerten die Antwort und kosteten doppelt
MAX_EVIDENCE_CHUNKS = 8
MAX_CONTEXT_EDGES = 20

# A-V5 (2026-10-06): Kontext in Klartext, damit das Modell keine Rohbegriffe wie "besitzt_beteiligung" kopiert
PRED_TEXT = {
    "liefert_an": "liefert an", "besitzt_beteiligung": "ist beteiligt an", "gehoert_zu": "gehört zu",
    "kooperiert_mit": "kooperiert mit", "nutzt_technologie": "nutzt", "produziert": "produziert",
    "konkurriert_mit": "konkurriert mit", "sonstiges": "hat sonstige Beziehung zu",
}
# Umgekehrte Lesart (Objekt zuerst), für Pfade in Laufrichtung
PRED_TEXT_INV = {
    "liefert_an": "bezieht von", "besitzt_beteiligung": "hat als Beteiligten", "gehoert_zu": "hat als Teil",
    "kooperiert_mit": "kooperiert mit", "nutzt_technologie": "wird genutzt von",
    "produziert": "wird hergestellt von", "konkurriert_mit": "konkurriert mit",
    "sonstiges": "hat sonstige Beziehung zu",
}
STATUS_TEXT = {"belegt": "wörtlich belegt", "belegt_unscharf": "unscharf belegt", "unbelegt": "nicht wörtlich belegt"}
ZEIT_TEXT = {"aktuell": "aktuell", "historisch": "historisch", "unklar": "Zeitbezug unklar"}
ISSUE_TEXT = {"praedikat": "Art der Beziehung passt nicht", "richtung": "Richtung stimmt nicht",
              "zeitbezug": "Zeitbezug passt nicht", "spekulation": "nur Vermutung",
              "entitaet": "Name passt nicht", "nicht_ausgesagt": "Zitat sagt das nicht aus"}


def _bad(r: dict) -> int:
    """1 für Kanten, die laut Gate 2 nicht tragen (werden nachrangig behandelt)."""
    return 1 if r.get("verify_verdict") == "traegt_nicht" else 0


def verdict_text(r: dict) -> str:
    v = r.get("verify_verdict")
    if v == "traegt":
        return "Inhalt trägt laut KI-Prüfung"
    if v == "teilweise":
        return "Inhalt trägt teilweise laut KI-Prüfung"
    if v == "traegt_nicht":
        why = (r.get("verify_note") or "").strip().rstrip(".") or ISSUE_TEXT.get(r.get("verify_issue") or "", "")
        return "Inhalt trägt laut KI-Prüfung nicht" + (f": {why}" if why else "")
    return ""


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


# Wörter, die in Fragen vorkommen und nie als Teilwort eines Entitätsnamens gelten sollen
_PARTIAL_STOP = {
    "welche", "welcher", "welches", "welchen", "gibt", "eine", "einen", "einer", "zwischen", "verbindung",
    "beliefern", "beliefert", "liefert", "liefern", "hersteller", "zulieferer", "unternehmen", "firmen",
    "which", "what", "does", "have", "with", "from", "that", "this", "between", "connection", "connected",
    "company", "companies", "supplier", "suppliers", "supply", "supplies",
}


@lru_cache(maxsize=8192)
def _key_re(key: str) -> "re.Pattern[str]":
    """Vorkompiliertes Muster je Schlüssel (2026-10-06: vorher je Entität und Aufruf neu, Pythons Cache fasst nur 512)."""
    return re.compile(rf"(?<=\s){re.escape(key)}(?=\s)")


def match_entities(question: str, entities: list[dict]) -> list[int]:
    """Entitäten, deren Name oder Alias (normalisiert) als Wortfolge in der Frage steht.

    entities: Liste von dicts mit id, name, aliases (Liste), optional key.
    Längere Treffer haben Vorrang, bereits abgedeckte Textstellen zählen nicht doppelt.
    Klammer-Abkürzungen ("Bayerische Motoren Werke (BMW)") zählen als Alias. Danach Teilwort-Treffer
    (2026-10-05): ein noch nicht abgedecktes Frage-Wort mit mindestens 4 Zeichen, das das erste Wort
    eines mehrteiligen Schlüssels ist ("Mercedes" -> "mercedes benz"), höchstens 3 Entitäten je Wort.
    """
    nq = f" {_norm_question(question)} "
    cands: list[tuple[str, int]] = []
    for e in entities:
        keys = {normalize_entity(e["name"]), e.get("key") or ""}
        keys.update(normalize_entity(a) for a in e.get("aliases", []))
        for n in [e["name"], *e.get("aliases", [])]:
            ab = abbreviation_in_parens(n)
            if ab:
                keys.add(ab)
        for k in keys:
            if len(k) >= 2:
                cands.append((k, e["id"]))
    cands.sort(key=lambda c: -len(c[0]))
    covered = [False] * len(nq)
    found: list[int] = []
    pos: dict[int, int] = {}
    for key, eid in cands:
        for m in _key_re(key).finditer(nq):
            if any(covered[m.start():m.end()]):
                continue
            for i in range(m.start(), m.end()):
                covered[i] = True
            if eid not in found:
                found.append(eid)
                pos[eid] = m.start()
            break
    first_word: dict[str, list[int]] = {}
    for key, eid in cands:
        parts = key.split(" ")
        if len(parts) > 1 and len(parts[0]) >= 4 and eid not in first_word.setdefault(parts[0], []):
            first_word[parts[0]].append(eid)
    for m in re.finditer(r"\S+", nq):
        w = m.group()
        if any(covered[m.start():m.end()]) or len(w) < 4 or w in _PARTIAL_STOP or w not in first_word:
            continue
        for eid in first_word[w][:3]:
            if eid not in found:
                found.append(eid)
                pos[eid] = m.start()
    return sorted(found, key=lambda e: pos[e])  # Reihenfolge der Frage (wichtig für Pfade: A nach B)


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
        ordered = sorted(level.values(), key=lambda r: (_bad(r), -STATUS_RANK.get(r["status"], 0), r["id"]))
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


def _usable_edges(relations: list[dict]) -> list[dict]:
    return [r for r in relations if r["status"] in ("belegt", "belegt_unscharf")
            and r.get("user_decision") != "verworfen"]


def find_paths(seed_ids: list[int], relations: list[dict], max_hops: int = 4, max_paths: int = 6) -> list[list[int]]:
    """Kürzeste Pfade zwischen je zwei Seeds (ungerichtet, nur belegt/unscharf, verworfene ignoriert).

    Je Paar bis zu 2 verschiedene einfache Pfade, kürzeste zuerst (Breitensuche). Zwischen zwei Knoten zählt
    nur die beste Kante (Status, dann kleinste ID). Ergebnis: Listen von Relation-IDs entlang des Pfads,
    dedupliziert, kürzeste zuerst, höchstens max_paths. Reine Funktion."""
    adj: dict[int, dict[int, dict]] = {}
    for r in sorted(_usable_edges(relations), key=lambda r: (_bad(r), -STATUS_RANK.get(r["status"], 0), r["id"])):
        a, b = r["subject_id"], r["object_id"]
        if a == b:
            continue
        adj.setdefault(a, {}).setdefault(b, r)
        adj.setdefault(b, {}).setdefault(a, r)
    seeds = [s for s in dict.fromkeys(seed_ids) if s in adj]
    found: list[tuple[int, ...]] = []
    for a, b in combinations(seeds, 2):
        queue = deque([(a, (a,), ())])
        got = 0
        steps = 0
        while queue and got < 2 and steps < 50000:
            node, nodes, rids = queue.popleft()
            steps += 1
            for nb, r in adj.get(node, {}).items():
                if nb in nodes:
                    continue
                if nb == b:
                    path = rids + (r["id"],)
                    if path not in found and tuple(reversed(path)) not in found:
                        found.append(path)
                        got += 1
                        if got >= 2:
                            break
                elif len(rids) + 1 < max_hops:
                    queue.append((nb, nodes + (nb,), rids + (r["id"],)))
    by_rel = {r["id"]: r for r in relations}
    found.sort(key=lambda p: (len(p), sum(_bad(by_rel[x]) for x in p)))  # gleich lang: tragende Kanten zuerst
    return [list(p) for p in found[:max_paths]]


def orient_path(rids: list[int], by_id: dict[int, dict], start: int | None = None) -> list[dict]:
    """Stationen eines Pfads in Laufrichtung: [{relation_id, from_id, to_id, direction}].
    direction ist "vorwaerts", wenn die Kante in Laufrichtung subject -> object zeigt, sonst "rueckwaerts".
    Der Startknoten ergibt sich aus der zweiten Kante, bei einer einzigen Kante aus start (sonst subject)."""
    if not rids:
        return []
    r0 = by_id[rids[0]]
    ends = (r0["subject_id"], r0["object_id"])
    if len(rids) > 1:
        r1 = by_id[rids[1]]
        shared = {r1["subject_id"], r1["object_id"]} & set(ends)
        cur = next((n for n in ends if n not in shared), ends[0])
    else:
        cur = start if start in ends else ends[0]
    out = []
    for rid in rids:
        r = by_id[rid]
        fwd = r["subject_id"] == cur
        nxt = r["object_id"] if fwd else r["subject_id"]
        out.append({"relation_id": rid, "from_id": cur, "to_id": nxt,
                    "direction": "vorwaerts" if fwd else "rueckwaerts"})
        cur = nxt
    return out


def _path_line(n: int, rids: list[int], by_id: dict[int, dict], start: int | None) -> str:
    steps = orient_path(rids, by_id, start)
    name_of: dict[int, str] = {}
    for r in (by_id[x] for x in rids):
        name_of[r["subject_id"]] = r["subject_name"]
        name_of[r["object_id"]] = r["object_name"]
    parts = []
    for st in steps:
        r = by_id[st["relation_id"]]
        table = PRED_TEXT if st["direction"] == "vorwaerts" else PRED_TEXT_INV
        pred = table.get(r["predicate"], "hat Beziehung zu")
        parts.append(f'{name_of[st["from_id"]]} {pred} {name_of[st["to_id"]]}')
    return f"Pfad {n}: " + "; ".join(parts) + " [" + ", ".join(f"K{x}" for x in rids) + "]"


def _chunk_label(cid: int, text: str, info: dict) -> str:
    title, url = info.get(cid, ("", ""))
    return f"[A{cid}] (Quelle: {title}, {url})\n{text}"


def build_context(mode: str, relations: list[dict], seed_ids: list[int], chunk_ids: list[int],
                  chunk_texts: list[str], matrix: np.ndarray, query_vec, chunk_info: dict[int, tuple[str, str]],
                  path_seed_ids: list[int] | None = None) -> dict:
    """Liefert {"text", "context_ids", "graph_used", "paths"}.

    relations: Relationen mit subject_name, object_name und evidences (wie load_investigation).
    chunk_info: chunk_id -> (Titel, URL).
    """
    text_of = dict(zip(chunk_ids, chunk_texts))
    if mode == "rag":
        hits = vector_search(query_vec, chunk_ids, matrix, 8)
        parts = [_chunk_label(cid, text_of[cid], chunk_info) for cid, _ in hits]
        return {"text": "\n\n".join(parts), "context_ids": [f"A{cid}" for cid, _ in hits], "graph_used": False,
                "paths": []}
    if mode != "graph":
        raise ValueError(f"Unbekannter Modus: {mode}")

    graph_used = bool(seed_ids)
    by_id = {r["id"]: r for r in relations}
    # Pfade zwischen mehreren gefragten Entitäten haben Vorrang vor der übrigen Nachbarschaft (Deckel bleibt 20)
    # Pfade nur zwischen ausdrücklich genannten Entitäten (2 bis 3). Bei allgemeinen Fragen lieferten
    # Pfade zwischen geratenen Startpunkten nur Rauschen (Auswertung V2, Frage 6, 05.10.)
    ps = seed_ids if path_seed_ids is None else path_seed_ids
    paths = find_paths(ps, relations) if 2 <= len(ps) <= 3 else []
    path_edges = list(dict.fromkeys(rid for p in paths for rid in p))[:MAX_CONTEXT_EDGES]
    edge_ids = list(path_edges)
    if graph_used:
        edge_ids += [rid for rid in graph_neighborhood(seed_ids, relations, max_edges=MAX_CONTEXT_EDGES)
                     if rid not in path_edges][: MAX_CONTEXT_EDGES - len(path_edges)]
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
        pred = PRED_TEXT.get(r["predicate"], "hat Beziehung zu")
        facts = [STATUS_TEXT.get(r["status"], r["status"]), ZEIT_TEXT.get(r["zeitbezug"], "Zeitbezug unklar")]
        vt = verdict_text(r)
        if vt:
            facts.append(vt)
        edge_parts.append(f'[K{rid}] {r["subject_name"]} {pred} {r["object_name"]} ({", ".join(facts)}): "{quote}" {src}')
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
    if paths:
        text += "Pfade zwischen den gefragten Entitäten:\n" + "\n".join(
            _path_line(i, p, by_id, seed_ids[0]) for i, p in enumerate(paths, 1)) + "\n\n"
    if edge_parts:
        text += "KANTEN\n" + "\n".join(edge_parts) + "\n\n"
    text += "ABSCHNITTE\n" + "\n\n".join(chunk_parts)
    return {"text": text, "context_ids": ctx_ids, "graph_used": graph_used, "paths": paths}
