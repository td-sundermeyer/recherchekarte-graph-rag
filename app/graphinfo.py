"""Reine Funktionen auf den geladenen Graphdaten: Kurzbeschreibung je Entität, Vorschlagsfragen, Relevanz.

2026-10-05 (R2 bis R4): Nach Rückmeldung "riesige Karte, wenig hängt zusammen" braucht die Oberfläche
Relevanz je Knoten und Kante (zum Ausblenden), eine Kurzbeschreibung für das Knotenpanel und Vorschläge
für Folgefragen. Alles deterministisch, kein LLM-Aufruf (die Fragen-Embeddings liegen in db.py).
"""
from __future__ import annotations

from itertools import combinations

import numpy as np

from .retrieval import STATUS_RANK, find_paths, match_entities

QUESTION_BONUS = 0.3
ORG_TYPES = ("unternehmen", "marke")
ORG_LIKE = ("unternehmen", "marke", "organisation")

SUMMARY_KEYS = ("bezieht_von", "liefert_an", "beteiligt_an", "beteiligte", "gehoert_zu", "toechter",
                "kooperiert_mit", "konkurrenten", "nutzt", "genutzt_von", "produziert", "hergestellt_von",
                "sonstiges")

# Prädikat -> (Gruppe wenn die Entität Subjekt ist, Gruppe wenn sie Objekt ist)
_ROLE = {
    "liefert_an": ("liefert_an", "bezieht_von"),
    "besitzt_beteiligung": ("beteiligt_an", "beteiligte"),
    "gehoert_zu": ("gehoert_zu", "toechter"),
    "kooperiert_mit": ("kooperiert_mit", "kooperiert_mit"),
    "konkurriert_mit": ("konkurrenten", "konkurrenten"),
    "nutzt_technologie": ("nutzt", "genutzt_von"),
    "produziert": ("produziert", "hergestellt_von"),
}


def _live(relations: list[dict]) -> list[dict]:
    """Alle nicht verworfenen Kanten (auch unbelegte, der Status wird mitgeliefert)."""
    return [r for r in relations if r.get("user_decision") != "verworfen"]


def _usable(relations: list[dict]) -> list[dict]:
    return [r for r in relations if r["status"] in ("belegt", "belegt_unscharf")
            and r.get("user_decision") != "verworfen"]


# ---- R2: Relevanz ----

def entity_in_question(texts: list[str], entities: list[dict]) -> set[int]:
    """IDs der Entitäten, die in einer der Fragen genannt werden (Name oder Alias, wie match_entities)."""
    found: set[int] = set()
    cands = [{"id": e["id"], "name": e["name"] or "", "aliases": e.get("aliases", []), "key": e.get("key")}
             for e in entities]
    for t in dict.fromkeys(x for x in texts if x):
        found.update(match_entities(t, cands))
    return found


def relation_relevance(chunk_ids: list[int], chunk_vecs: dict[int, np.ndarray],
                       question_vecs: list[np.ndarray]) -> float | None:
    """Maximaler Kosinus (Vektoren L2-normalisiert) zwischen Abschnitten und Fragen, auf 0..1 begrenzt."""
    best = None
    for cid in chunk_ids:
        v = chunk_vecs.get(cid)
        if v is None:
            continue
        for q in question_vecs:
            if q.shape != v.shape:
                continue
            s = float(v @ q)
            best = s if best is None or s > best else best
    return None if best is None else round(min(1.0, max(0.0, best)), 3)


def entity_relevance_all(entities: list[dict], relations: list[dict]) -> dict[int, float | None]:
    """Relevanz aller Entitäten in einem Durchlauf über die Relationen (O(R + E)): Maximum der Relevanz der
    nicht verworfenen Kanten plus Bonus, wenn die Entität in der Frage genannt wird (Schlüssel in_question).
    Überall None, wenn gar keine Relevanzwerte vorliegen (kein Embedding)."""
    if not any(r.get("relevance") is not None for r in relations):
        return {e["id"]: None for e in entities}
    best: dict[int, float] = {}
    for r in _live(relations):
        v = r.get("relevance")
        if v is None:
            continue
        for i in (r["subject_id"], r["object_id"]):
            if v > best.get(i, -1.0):
                best[i] = v
    return {e["id"]: round(min(1.0, best.get(e["id"], 0.0) + (QUESTION_BONUS if e.get("in_question") else 0.0)), 3)
            for e in entities}


def entity_relevance(entity_id: int, relations: list[dict], in_question: bool) -> float | None:
    """Einzelwert, siehe entity_relevance_all (für Tests und Einzelabfragen)."""
    return entity_relevance_all([{"id": entity_id, "in_question": in_question}], relations)[entity_id]


# ---- R4: Kurzbeschreibung ----

def entity_summaries(entities: list[dict], relations: list[dict]) -> dict[int, dict[str, list[dict]]]:
    """Je Entität die Nachbarn gruppiert nach Rolle: {gruppe: [{id, name, status}]}. Verworfene Kanten fehlen,
    je Nachbar und Gruppe zählt der beste Status. Alle Gruppen sind immer vorhanden (ggf. leer)."""
    name_of = {e["id"]: e["name"] for e in entities}
    acc: dict[int, dict[str, dict[int, str]]] = {e["id"]: {k: {} for k in SUMMARY_KEYS} for e in entities}
    for r in _live(relations):
        s, o = r["subject_id"], r["object_id"]
        if s == o:
            continue
        g_subj, g_obj = _ROLE.get(r["predicate"], ("sonstiges", "sonstiges"))
        for me, other, group in ((s, o, g_subj), (o, s, g_obj)):
            if me not in acc:
                continue
            cur = acc[me][group].get(other)
            if cur is None or STATUS_RANK.get(r["status"], 0) > STATUS_RANK.get(cur, 0):
                acc[me][group][other] = r["status"]
    out: dict[int, dict[str, list[dict]]] = {}
    for eid, groups in acc.items():
        out[eid] = {
            k: [{"id": n, "name": name_of.get(n, ""), "status": st}
                for n, st in sorted(v.items(), key=lambda kv: (-STATUS_RANK.get(kv[1], 0),
                                                              (name_of.get(kv[0]) or "").lower()))]
            for k, v in groups.items()
        }
    return out


# ---- R3: Vorschlagsfragen ohne LLM ----

def suggestions(entities: list[dict], relations: list[dict], limit: int = 6) -> list[dict]:
    """Deterministische Folgefragen aus dem Graphen (nur belegte/unscharfe, nicht verworfene Kanten).
    Entitäten brauchen optional in_question (bool). Ergebnis: [{"text", "kind"}], höchstens `limit`."""
    ents = {e["id"]: e for e in entities}
    rels = [r for r in _usable(relations) if r["subject_id"] != r["object_id"]
            and r["subject_id"] in ents and r["object_id"] in ents]
    deg: dict[int, set[int]] = {}
    for r in rels:
        deg.setdefault(r["subject_id"], set()).add(r["object_id"])
        deg.setdefault(r["object_id"], set()).add(r["subject_id"])

    def name(i: int) -> str:
        return ents[i]["name"]

    def rank(i: int):  # wichtig zuerst: in der Frage genannt, dann Grad, dann Name (deterministisch)
        return (not ents[i].get("in_question"), -len(deg.get(i, ())), name(i).lower(), i)

    path_q: list[dict] = []
    cands = sorted((i for i in deg if ents[i]["type"] in ORG_TYPES), key=rank)
    if len(cands) < 4:  # wenige Unternehmen: übrige Organisationen zulassen
        cands = sorted((i for i in deg if ents[i]["type"] in ORG_LIKE), key=rank)
    cands = cands[:8]
    pairs = []
    for a, b in combinations(cands, 2):
        if b in deg.get(a, ()):
            continue  # direkte Kante vorhanden
        if find_paths([a, b], rels, max_hops=3, max_paths=1):
            pairs.append((rank(a)[:2] + rank(b)[:2], a, b))
    pairs.sort()
    used: dict[int, int] = {}
    for _, a, b in pairs:
        if len(path_q) >= 3:
            break
        if used.get(a, 0) >= 2 or used.get(b, 0) >= 2:
            continue
        used[a] = used.get(a, 0) + 1
        used[b] = used.get(b, 0) + 1
        path_q.append({"text": f"Wie hängen {name(a)} und {name(b)} zusammen?", "kind": "path"})

    # neighbors: zentralster Akteur je Prädikat und Richtung, mindestens 2 solche Kanten
    nb_q: list[dict] = []
    for pred, subj_side, tmpl in (("liefert_an", True, "Wen beliefert {x}?"),
                                  ("liefert_an", False, "Von wem bezieht {x}?"),
                                  ("besitzt_beteiligung", True, "An wem ist {x} beteiligt?")):
        count: dict[int, set[int]] = {}
        for r in rels:
            if r["predicate"] != pred:
                continue
            me, other = (r["subject_id"], r["object_id"]) if subj_side else (r["object_id"], r["subject_id"])
            if ents[me]["type"] in ORG_LIKE:
                count.setdefault(me, set()).add(other)
        best = sorted((i for i, v in count.items() if len(v) >= 2),
                      key=lambda i: (-len(count[i]), rank(i)))
        if best:
            nb_q.append({"text": tmpl.format(x=name(best[0])), "kind": "neighbors"})

    # compare: zwei Abnehmer mit gemeinsamen Lieferanten
    cmp_q: list[dict] = []
    suppliers: dict[int, set[int]] = {}
    for r in rels:
        if r["predicate"] == "liefert_an" and ents[r["object_id"]]["type"] in ORG_LIKE:
            suppliers.setdefault(r["object_id"], set()).add(r["subject_id"])
    best_pair = None
    for a, b in combinations(sorted(suppliers, key=rank)[:12], 2):
        shared = len(suppliers[a] & suppliers[b])
        if shared >= 1 and (best_pair is None or shared > best_pair[0]):
            best_pair = (shared, a, b)
    if best_pair:
        cmp_q.append({"text": f"Welche Zulieferer teilen sich {name(best_pair[1])} und {name(best_pair[2])}?",
                      "kind": "compare"})

    # time: Entität mit historischen und aktuellen Kanten
    time_q: list[dict] = []
    zt: dict[int, list[int]] = {}
    for r in rels:
        for i in (r["subject_id"], r["object_id"]):
            c = zt.setdefault(i, [0, 0])
            if r.get("zeitbezug") == "historisch":
                c[0] += 1
            elif r.get("zeitbezug") == "aktuell":
                c[1] += 1
    best_t = sorted((i for i, (h, a) in zt.items() if h >= 1 and a >= 1 and ents[i]["type"] in ORG_LIKE),
                    key=lambda i: (-min(zt[i]), rank(i)))
    if best_t:
        time_q.append({"text": f"Welche Beziehungen von {name(best_t[0])} sind historisch, welche aktuell?",
                       "kind": "time"})

    # gemischt, damit die Arten abwechseln
    order = [path_q[:1], nb_q[:1], cmp_q, time_q, path_q[1:2], nb_q[1:2], path_q[2:3], nb_q[2:3]]
    out: list[dict] = []
    seen: set[str] = set()
    for group in order:
        for s in group:
            if s["text"] not in seen and len(out) < limit:
                seen.add(s["text"])
                out.append(s)
    return out
