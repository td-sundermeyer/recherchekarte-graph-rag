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
    assert "[K7] CATL liefert an BMW (wörtlich belegt, aktuell)" in ctx["text"]
    assert "liefert_an" not in ctx["text"] and "—" not in ctx["text"].split("ABSCHNITTE")[0]
    ctx = build_context("graph", relations, [], [11, 12], ["a", "b"], m, q, info)
    assert not ctx["graph_used"] and all(c.startswith("A") for c in ctx["context_ids"])
    ctx = build_context("rag", relations, [], [11, 12], ["a", "b"], m, q, info)
    assert ctx["context_ids"] == ["A12", "A11"]


# ---- Pfade (Phase A) ----

from app.retrieval import find_paths, orient_path


def test_find_paths_direct_edge_and_chain():
    rels = [rel(1, 1, 2), rel(2, 2, 3), rel(3, 3, 4), rel(4, 5, 6)]
    assert find_paths([1, 2], rels) == [[1]]
    assert find_paths([1, 4], rels) == [[1, 2, 3]]  # über 3 Stationen, 3 Kanten
    assert find_paths([4, 1], rels) == [[3, 2, 1]]  # Pfad beginnt beim ersten Seed
    assert find_paths([1, 5], rels) == []  # kein Pfad
    assert find_paths([1], rels) == [] and find_paths([], rels) == []


def test_find_paths_ignores_discarded_and_unbelegt_and_respects_hops():
    rels = [rel(1, 1, 2), rel(2, 2, 3, dec="verworfen"), rel(3, 3, 4), rel(4, 1, 5), rel(5, 5, 3, "unbelegt"),
            rel(6, 1, 6), rel(7, 6, 7), rel(8, 7, 3)]
    # 1-2-3 verworfen, 1-5-3 unbelegt: nur der lange Umweg 1-6-7-3
    assert find_paths([1, 3], rels) == [[6, 7, 8]]
    assert find_paths([1, 3], rels, max_hops=2) == []
    assert find_paths([1, 4], rels) == [[6, 7, 8, 3]]
    assert find_paths([1, 4], rels, max_hops=3) == []


def test_find_paths_two_per_pair_and_cap():
    rels = [rel(1, 1, 2), rel(2, 2, 4), rel(3, 1, 3), rel(4, 3, 4), rel(5, 1, 5), rel(6, 5, 6), rel(7, 6, 4)]
    p = find_paths([1, 4], rels)
    assert len(p) == 2 and sorted(map(len, p)) == [2, 2] and [1, 2] in p and [3, 4] in p
    assert len(find_paths([1, 2, 3, 4], rels, max_paths=3)) == 3
    # entgegengesetzte Kante wird nicht doppelt gezählt (ungerichtet), Parallelkanten zählen als eine
    assert find_paths([1, 2], [rel(1, 1, 2), rel(2, 2, 1)]) == [[1]]


def test_orient_path():
    by = {1: rel(1, 1, 2), 2: rel(2, 3, 2), 3: rel(3, 3, 4)}
    st = orient_path([1, 2, 3], by)
    assert [(s["from_id"], s["to_id"], s["direction"]) for s in st] == [
        (1, 2, "vorwaerts"), (2, 3, "rueckwaerts"), (3, 4, "vorwaerts")]
    st = orient_path([1], by, start=2)
    assert (st[0]["from_id"], st[0]["to_id"], st[0]["direction"]) == (2, 1, "rueckwaerts")


def _named(i, s, sn, p, o, on, status="belegt"):
    return {"id": i, "subject_id": s, "object_id": o, "subject_name": sn, "object_name": on, "predicate": p,
            "status": status, "zeitbezug": "aktuell", "user_decision": None,
            "evidences": [{"chunk_id": 10 + i, "quote": f"Beleg {i}", "gate_status": status,
                           "source_title": "T", "source_url": "http://u"}]}


def test_build_context_with_paths():
    m = np.eye(3, dtype=np.float32)
    relations = [_named(12, 1, "A", "liefert_an", 2, "B", "belegt"),
                 _named(40, 3, "C", "kooperiert_mit", 2, "B", "belegt_unscharf"),
                 _named(41, 3, "C", "gehoert_zu", 9, "Z")]
    info = {11 + i: ("T", "http://u") for i in range(40)}
    ctx = build_context("graph", relations, [1, 3], [22, 50, 51], ["a", "b", "c"], m,
                        np.array([1, 0, 0], dtype=np.float32), info)
    assert ctx["paths"] == [[12, 40]]
    assert ctx["text"].startswith("Pfade zwischen den gefragten Entitäten:\n")
    assert "Pfad 1: A liefert an B; B kooperiert mit C [K12, K40]" in ctx["text"]
    assert ctx["context_ids"][:2] == ["K12", "K40"] and "K41" in ctx["context_ids"]
    # nur ein Seed: kein Pfadblock
    ctx = build_context("graph", relations, [1], [22, 50, 51], ["a", "b", "c"], m,
                        np.array([1, 0, 0], dtype=np.float32), info)
    assert ctx["paths"] == [] and "Pfade zwischen" not in ctx["text"]
    ctx = build_context("rag", relations, [], [22, 50, 51], ["a", "b", "c"], m, np.array([1, 0, 0], dtype=np.float32), info)
    assert ctx["paths"] == []


def test_build_context_path_edges_first_and_cap():
    m = np.eye(2, dtype=np.float32)
    relations = [_named(1, 1, "A", "liefert_an", 2, "B"), _named(2, 2, "B", "liefert_an", 3, "C")]
    relations += [_named(100 + i, 1, "A", "liefert_an", 200 + i, f"N{i}") for i in range(30)]  # dichte Nachbarschaft
    info = {11 + i: ("T", "u") for i in range(2)}
    ctx = build_context("graph", relations, [1, 3], [11, 12], ["a", "b"], m, np.array([1, 0], dtype=np.float32), info)
    k = [c for c in ctx["context_ids"] if c.startswith("K")]
    assert k[:2] == ["K1", "K2"] and len(k) == 20


def test_match_entities_partial_word_and_abbreviation():
    ents = [{"id": 1, "name": "Mercedes-Benz", "aliases": []},
            {"id": 2, "name": "Bayerische Motoren Werke Aktiengesellschaft (BMW)", "aliases": []},
            {"id": 3, "name": "Volkswagen", "aliases": ["VW"]},
            {"id": 4, "name": "Taiwan Semiconductor Manufacturing", "aliases": ["TSMC"]}]
    assert match_entities("Zellen für Mercedes?", ents) == [1]  # Teilwort-Schlüssel
    assert set(match_entities("Gibt es eine Verbindung zwischen BMW und Volkswagen?", ents)) == {2, 3}
    assert match_entities("Wer beliefert die Zwischenhändler?", ents) == []
    assert match_entities("Was ist Taiwan?", ents) == [4]
    assert match_entities("Was ist Tai?", ents) == []  # unter 4 Zeichen


def test_context_verdict_text_and_bad_edges_last():
    m = np.eye(2, dtype=np.float32)
    a = _named(1, 1, "A", "besitzt_beteiligung", 2, "B")
    a["verify_verdict"] = "traegt_nicht"
    a["verify_note"] = "Zitat nennt nur eine Kooperation."
    b = _named(2, 1, "A", "liefert_an", 3, "C", "belegt_unscharf")
    b["verify_verdict"] = "teilweise"
    c = _named(3, 1, "A", "sonstiges", 4, "D")
    c["verify_verdict"] = "traegt"
    # traegt_nicht kommt in der Nachbarschaft zuletzt, obwohl Status belegt und kleinste ID
    assert graph_neighborhood([1], [a, b, c], max_hops=1) == [3, 2, 1]
    info = {11 + i: ("T", "u") for i in range(2)}
    t = build_context("graph", [a, b, c], [1], [11, 12], ["x", "y"], m, np.array([1, 0], dtype=np.float32), info)["text"]
    assert "A ist beteiligt an B (wörtlich belegt, aktuell, Inhalt trägt laut KI-Prüfung nicht: Zitat nennt nur eine Kooperation)" in t
    assert "A liefert an C (unscharf belegt, aktuell, Inhalt trägt teilweise laut KI-Prüfung)" in t
    assert "A hat sonstige Beziehung zu D (wörtlich belegt, aktuell, Inhalt trägt laut KI-Prüfung)" in t
    assert "besitzt_beteiligung" not in t


def test_paths_prefer_supported_edges_and_plain_inverse():
    # zwei gleich lange Wege 1-2-4 und 1-3-4, der erste enthält eine nicht tragende Kante
    r1, r2, r3, r4 = rel(1, 1, 2), rel(2, 2, 4), rel(3, 1, 3), rel(4, 3, 4)
    r1["verify_verdict"] = "traegt_nicht"
    p = find_paths([1, 4], [r1, r2, r3, r4])
    assert p[0] == [3, 4]
    rels = [_named(1, 5, "CATL", "liefert_an", 6, "BMW"), _named(2, 5, "CATL", "liefert_an", 7, "Volkswagen")]
    m = np.eye(2, dtype=np.float32)
    ctx = build_context("graph", rels, [6, 7], [11, 12], ["a", "b"], m, np.array([1, 0], dtype=np.float32),
                        {11: ("T", "u"), 12: ("T", "u")})
    assert "Pfad 1: BMW bezieht von CATL; CATL liefert an Volkswagen [K1, K2]" in ctx["text"]
