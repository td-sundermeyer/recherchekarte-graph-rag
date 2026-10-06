import pytest

from app import briefing, db, llm
from app.config import Settings


@pytest.fixture
def inv(tmp_path, monkeypatch):
    """CATL liefert an BMW und Mercedes, Samsung liefert an BMW, Tesla kooperiert mit BMW (unscharf),
    eine unbelegte und eine von Gate 2 verworfene Kante."""
    monkeypatch.setenv("DB_PATH", str(tmp_path / "b.db"))
    from app.fetch import Source
    from app.pipeline import Chunk, Entity, Evidence, InvestigationResult, Relation
    from tests.test_db import _vec
    db.init_db()
    res = InvestigationResult(question="Wer beliefert BMW und Mercedes?")
    res.sources = [Source("http://a.de/x", "A", "t", "2026-10-05", True), Source("http://b.de/y", "B", "t", "2026-10-05", True)]
    res.chunks = [Chunk(0, 0, "text", _vec(1), True), Chunk(1, 0, "text", _vec(2), True)]
    names = ["CATL", "BMW", "Mercedes", "Samsung", "Tesla", "Akku"]
    res.entities = [Entity(n.lower(), n, "produkt" if n == "Akku" else "unternehmen", [n]) for n in names]

    def rel(s, p, o, st="belegt", src=0):
        return Relation(s, p, o, "aktuell", st, [Evidence(f"{s} {o}", src, f"http://{'ab'[src]}.de/x", st)])
    res.relations = [rel("catl", "liefert_an", "bmw"), rel("catl", "liefert_an", "mercedes", src=1),
                     rel("samsung", "liefert_an", "bmw"), rel("tesla", "kooperiert_mit", "bmw", "belegt_unscharf"),
                     rel("catl", "produziert", "akku", "unbelegt"), rel("samsung", "liefert_an", "mercedes")]
    res.stats = {"cost_usd": 0.0, "tokens": {}, "runtime_s": 0.1, "n_sources_ok": 2}
    i = db.create_investigation(res.question, 2)
    db.save_result(i, res)
    con = db.connect()
    con.execute("UPDATE relations SET verify_verdict='traegt_nicht' WHERE id=(SELECT r.id FROM relations r "
                "JOIN entities e ON e.id=r.subject_id JOIN entities o ON o.id=r.object_id "
                "WHERE e.name='Samsung' AND o.name='Mercedes')")
    con.commit()
    con.close()
    return i


def _ids(inv_id):
    d = db.load_investigation(inv_id, with_relevance=False)
    return d, {(r["subject_name"], r["object_name"]): r["id"] for r in d["relations"]}


def test_prepare_filters_and_finds_shared_partners(inv):
    d, rid = _ids(inv)
    p = briefing.prepare(d)
    # unbelegt und "trägt nicht" sind ausgeschlossen
    assert p["n_usable"] == 4 and p["n_total"] == 6
    assert rid[("CATL", "Akku")] not in p["allowed"] and rid[("Samsung", "Mercedes")] not in p["allowed"]
    assert "liefert an" in p["text"] and "liefert_an" not in p["text"]
    # BMW und Mercedes haben keine direkte Kante, teilen CATL
    assert "BMW und Mercedes über CATL" in p["text"] or "Mercedes und BMW über CATL" in p["text"]


def test_clean_enforces_citations(inv):
    d, rid = _ids(inv)
    p = briefing.prepare(d)
    good = rid[("CATL", "BMW")]
    raw = {"headline": "CATL beliefert beide.",
           "findings": [{"text": "CATL liefert an BMW.", "edges": [good, good, 99999]},
                        {"text": "Erfunden.", "edges": [99999]},
                        {"text": "Verworfene Kante.", "edges": [rid[("Samsung", "Mercedes")]]}],
           "players": [{"name": "catl", "role": "Lieferant"}, {"name": "Phantom AG", "role": "x"}],
           "connections": [], "gaps": [" Lücke ", ""], "next_questions": ["Frage?"]}
    out = briefing.clean(raw, p)
    assert out["findings"] == [{"text": "CATL liefert an BMW.", "edges": [good]}]
    assert out["dropped"] == 2 and [x["name"] for x in out["players"]] == ["catl"]
    assert out["gaps"] == ["Lücke"] and out["headline"] == "CATL beliefert beide."
    # ohne belegte Aussage keine Überschrift
    assert briefing.clean({"headline": "x", "findings": []}, p)["headline"] == ""


def test_build_caches_until_graph_changes(inv, monkeypatch):
    d, rid = _ids(inv)
    calls = []

    def fake(tracker, model, system, user, schema, name, effort, purpose):
        calls.append(user)
        c = llm.LLMCall(purpose, model, 10, 0, 5, 0.001, 0.1)
        tracker.add(c)
        return {"headline": "H", "findings": [{"text": "CATL liefert an BMW.", "edges": [rid[("CATL", "BMW")]]}], "players": [],
                "connections": [], "gaps": [], "next_questions": []}, c
    monkeypatch.setattr(briefing.llm, "structured", fake)
    s = Settings()
    a = briefing.build_briefing(inv, s)
    assert not a["cached"] and a["findings"][0]["text"] == "CATL liefert an BMW." and len(calls) == 1
    assert briefing.build_briefing(inv, s)["cached"] and len(calls) == 1
    db.set_decision(rid[("Samsung", "BMW")], "verworfen")
    assert not briefing.build_briefing(inv, s)["cached"] and len(calls) == 2
    assert briefing.build_briefing(inv, s, force=True)["cached"] is False and len(calls) == 3


def test_build_rejects_tiny_map_and_missing(inv, monkeypatch):
    with pytest.raises(KeyError):
        briefing.build_briefing(9999, Settings())
    con = db.connect()
    con.execute("UPDATE relations SET status='unbelegt'")
    con.commit()
    con.close()
    with pytest.raises(ValueError):
        briefing.build_briefing(inv, Settings())


def test_clean_drops_unrelated_citations_and_restricts_connections(inv):
    d, rid = _ids(inv)
    p = briefing.prepare(d)
    cb, cm, sb = rid[("CATL", "BMW")], rid[("CATL", "Mercedes")], rid[("Samsung", "BMW")]
    raw = {"headline": "H",
           "findings": [{"text": "Samsung beliefert BMW.", "edges": [cb, sb]},   # cb passt (BMW), sb passt
                        {"text": "Tesla ist wichtig.", "edges": [cm]}],           # sachfremd
           "players": [], "gaps": [], "next_questions": [],
           "connections": [{"text": "BMW und Mercedes teilen CATL.", "edges": [cb, cm]},
                           {"text": "Samsung und Tesla über BMW.", "edges": [sb]}]}  # sb ist kein gemeinsamer-Partner-Edge?
    out = briefing.clean(raw, p)
    assert [f["text"] for f in out["findings"]] == ["Samsung beliefert BMW."]
    assert out["connections"][0]["edges"] == [cb, cm]
    assert all(set(c["edges"]) <= p["shared_edges"] for c in out["connections"])
    assert out["dropped"] >= 1


def test_signature_changes_on_rename_evidence_and_model(inv):
    d, _ = _ids(inv)
    base = briefing.signature(d["relations"], "m1")
    assert briefing.signature(d["relations"], "m2") != base
    r2 = [dict(r) for r in d["relations"]]
    r2[0]["subject_name"] = "CATL Ltd"
    assert briefing.signature(r2, "m1") != base
    r3 = [dict(r) for r in d["relations"]]
    r3[0]["evidences"] = list(r3[0]["evidences"]) + [{}]
    assert briefing.signature(r3, "m1") != base


def test_mentions_matches_name_words():
    assert briefing._mentions("LG beliefert Tesla", "Tesla Inc.")
    assert briefing._mentions("Die Mercedes-Benz Group", "Mercedes-Benz")
    assert not briefing._mentions("BMW kauft ein", "CATL")
