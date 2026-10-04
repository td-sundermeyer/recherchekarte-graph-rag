import numpy as np

from app import db
from app.fetch import Source
from app.llm import LLMCall
from app.pipeline import Chunk, Entity, Evidence, InvestigationResult, Relation


def _vec(seed, dim=8):
    v = np.random.default_rng(seed).normal(size=dim).astype(np.float32)
    return v / np.linalg.norm(v)


def make_result():
    res = InvestigationResult(question="Wer liefert an wen?")
    res.sources = [
        Source("http://a", "A", "text a", "2026-10-04", True),
        Source("http://b", "B", "", "2026-10-04", False, "404"),
        Source("http://c", "C", "text c", "2026-10-04", True),
    ]
    res.chunks = [
        Chunk(0, 0, "CATL liefert Batterien an BMW.", _vec(1), True),
        Chunk(0, 1, "Anderer Abschnitt.", _vec(2), False),
        Chunk(2, 0, "LG liefert an Tesla.", _vec(3), True),
    ]
    res.entities = [
        Entity("catl", "CATL", "unternehmen", ["CATL", "Contemporary Amperex"]),
        Entity("bmw", "BMW", "unternehmen", ["BMW AG"]),
        Entity("lg", "LG", "unternehmen", ["LG"]),
        Entity("tesla", "Tesla", "unternehmen", ["Tesla"]),
    ]
    res.relations = [
        Relation("catl", "liefert_an", "bmw", "aktuell", "belegt",
                 [Evidence("CATL liefert Batterien an BMW.", 0, "http://a", "belegt")]),
        Relation("lg", "liefert_an", "tesla", "unklar", "belegt_unscharf",
                 [Evidence("LG liefert an Tesla.", 2, "http://c", "belegt_unscharf"),
                  Evidence("LG liefert an Tesla.", 2, "http://c", "belegt_unscharf")]),
    ]
    res.calls = [LLMCall("embed", "text-embedding-3-small", 100, 0, 0, 0.002, 0.1),
                 LLMCall("extract", "gpt-5.4-nano", 500, 0, 50, 0.001, 1.0)]
    res.stats = {"cost_usd": 0.003, "tokens": {"input": 600, "output": 50}, "runtime_s": 3.0,
                 "prompt_version": "V2"}
    return res


def test_roundtrip(tmp_path):
    p = str(tmp_path / "t.db")
    inv = db.create_investigation("Frage", 3, p)
    db.update_progress(inv, "Abruf 1/3", p)
    assert db.load_investigation(inv, p)["investigation"]["step"] == "Abruf 1/3"
    db.save_result(inv, make_result(), p)
    d = db.load_investigation(inv, p)
    assert d["investigation"]["status"] == "fertig"
    assert len(d["sources"]) == 3 and "text" not in d["sources"][0]
    assert len(d["entities"]) == 4
    assert d["entities"][0]["aliases"] == ["CATL", "Contemporary Amperex"]
    assert len(d["relations"]) == 2
    r0 = d["relations"][0]
    assert r0["subject_name"] == "CATL" and r0["object_name"] == "BMW"
    ev = r0["evidences"][0]
    assert ev["source_url"] == "http://a" and ev["gate_status"] == "belegt" and ev["chunk_id"]
    ids, texts, mat = db.load_chunks(inv, p)
    assert len(ids) == 3 and mat.shape == (3, 8)
    assert np.allclose(mat[0], _vec(1))
    assert abs(db.total_cost_usd(p) - 0.003) < 1e-9
    assert db.list_investigations(p)[0]["n_relations"] == 2


def test_failed(tmp_path):
    p = str(tmp_path / "t.db")
    inv = db.create_investigation("Frage", 3, p)
    db.mark_failed(inv, "kaputt", p)
    assert db.load_investigation(inv, p)["investigation"]["status"] == "fehler"


def test_export_import(tmp_path):
    p = str(tmp_path / "t.db")
    inv = db.create_investigation("Frage", 3, p)
    db.save_result(inv, make_result(), p)
    a = db.load_investigation(inv, p)
    rid = a["relations"][0]["id"]
    cid = a["relations"][0]["evidences"][0]["chunk_id"]
    db.save_question(inv, "F?", "graph", "A", [f"K{rid}", f"A{cid}"], "m", 1, 1, 0.01, 0.5, p)
    data = db.export_investigation(inv, p)
    assert data["version"] == 1
    new = db.import_investigation(data, p)
    assert new != inv
    a, b = db.load_investigation(inv, p), db.load_investigation(new, p)
    assert len(a["entities"]) == len(b["entities"])
    assert len(a["relations"]) == len(b["relations"])
    assert sum(len(r["evidences"]) for r in a["relations"]) == sum(len(r["evidences"]) for r in b["relations"])
    _, _, m1 = db.load_chunks(inv, p)
    _, _, m2 = db.load_chunks(new, p)
    assert np.array_equal(m1, m2)
    # Referenzen wurden auf neue IDs umgeschrieben
    new_rid = b["relations"][0]["id"]
    new_cid = b["relations"][0]["evidences"][0]["chunk_id"]
    assert new_rid != rid and new_cid != cid
    assert b["questions"][0]["context_ids"] == [f"K{new_rid}", f"A{new_cid}"]
    # Gesamtkosten werden durch Import nicht verdoppelt
    assert abs(db.total_cost_usd(p) - 0.003) < 1e-9
