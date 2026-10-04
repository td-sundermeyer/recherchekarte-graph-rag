import numpy as np

from app.retrieval import build_context, graph_neighborhood, match_entities, vector_search


def test_vector_search_order():
    m = np.array([[1, 0], [0.6, 0.8], [0, 1]], dtype=np.float32)
    res = vector_search(np.array([0, 1], dtype=np.float32), [10, 20, 30], m, 2)
    assert [i for i, _ in res] == [30, 20]
    assert vector_search(np.array([1, 0]), [], np.zeros((0, 0)), 3) == []


ENTS = [
    {"id": 1, "name": "Volkswagen AG", "aliases": ["VW", "Volkswagen AG"]},
    {"id": 2, "name": "Mercedes-Benz Group AG", "aliases": ["Mercedes-Benz"]},
    {"id": 3, "name": "Mercedes", "aliases": []},
    {"id": 4, "name": "BMW", "aliases": ["BMW AG"]},
    {"id": 5, "name": "X", "aliases": []},
]


def test_match_entities_legal_form_and_alias():
    assert match_entities("Wer beliefert die BMW AG?", ENTS) == [4]
    assert set(match_entities("Wer liefert an VW und BMW?", ENTS)) == {1, 4}
    assert match_entities("Was ist mit Volkswagen?", ENTS) == [1]


def test_match_entities_longer_preferred():
    assert match_entities("Zellen für Mercedes-Benz?", ENTS) == [2]
    assert match_entities("Zellen für Mercedes?", ENTS) == [3]
    assert match_entities("Was ist X?", ENTS) == []  # Mindestlänge 2
    assert match_entities("Nichts bekanntes hier", ENTS) == []


def rel(i, s, o, status="belegt", dec=None):
    return {"id": i, "subject_id": s, "object_id": o, "status": status, "user_decision": dec}


def test_graph_two_hops():
    rels = [rel(1, 1, 2), rel(2, 2, 3), rel(3, 3, 4)]
    assert graph_neighborhood([1], rels) == [1, 2]  # Kante 3 liegt 3 Stationen entfernt
    assert set(graph_neighborhood([2], rels)) == {1, 2, 3}  # ungerichtet


def test_graph_unbelegt_and_verworfen():
    rels = [rel(1, 1, 2, "unbelegt"), rel(2, 1, 3, "belegt_unscharf"), rel(3, 1, 4, "belegt", "verworfen")]
    assert graph_neighborhood([1], rels) == [2]
    assert graph_neighborhood([1], [rel(1, 1, 2, "unbelegt")]) == [1]
    assert graph_neighborhood([1], [rel(3, 1, 4, "belegt", "verworfen")]) == []


def test_graph_order_and_max_edges():
    rels = [rel(1, 1, 2, "belegt_unscharf"), rel(2, 1, 3, "belegt"), rel(3, 3, 5), rel(4, 2, 6)]
    assert graph_neighborhood([1], rels, max_hops=1) == [2, 1]
    assert graph_neighborhood([1], rels) == [2, 1, 3, 4]
    assert graph_neighborhood([1], rels, max_edges=3) == [2, 1, 3]


def test_build_context_graph_and_fallback():
    m = np.array([[1, 0], [0, 1]], dtype=np.float32)
    relations = [{
        "id": 7, "subject_id": 1, "object_id": 2, "subject_name": "CATL", "object_name": "BMW",
        "predicate": "liefert_an", "status": "belegt", "zeitbezug": "aktuell", "user_decision": None,
        "evidences": [{"chunk_id": 11, "quote": "CATL liefert an BMW.", "gate_status": "belegt",
                       "source_title": "T", "source_url": "http://u"}],
    }]
    info = {11: ("T", "http://u"), 12: ("S", "http://v")}
    q = np.array([0, 1], dtype=np.float32)
    ctx = build_context("graph", relations, [1], [11, 12], ["a", "b"], m, q, info)
    assert ctx["graph_used"] and ctx["context_ids"][0] == "K7"
    assert set(ctx["context_ids"]) == {"K7", "A11", "A12"} and len(ctx["context_ids"]) == 3
    assert "[K7] CATL —liefert_an→ BMW (belegt, aktuell)" in ctx["text"]
    ctx = build_context("graph", relations, [], [11, 12], ["a", "b"], m, q, info)
    assert not ctx["graph_used"] and all(c.startswith("A") for c in ctx["context_ids"])
    ctx = build_context("rag", relations, [], [11, 12], ["a", "b"], m, q, info)
    assert ctx["context_ids"] == ["A12", "A11"]
