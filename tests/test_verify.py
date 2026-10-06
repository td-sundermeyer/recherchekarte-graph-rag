import pytest

from app import db, llm, verify
from app.config import Settings
from tests.test_resolve import vw_result


@pytest.fixture
def dbp(tmp_path):
    p = str(tmp_path / "t.db")
    db.init_db(p)
    return p


def _fake(monkeypatch, verdicts, calls=None):
    """verdicts: {Relation-ID: (verdict, issue)}, unbekannte IDs bekommen traegt."""
    def structured(tracker, model, system, user, schema, schema_name, effort, purpose):
        if calls is not None:
            calls.append((model, effort, user))
        ids = [int(x) for x in __import__("re").findall(r"\[id (\d+)\]", user)]
        res = [{"id": i, "verdict": verdicts.get(i, ("traegt", "keins"))[0],
                "issue": verdicts.get(i, ("traegt", "keins"))[1], "suggested_predicate": "keins",
                "note": "Test"} for i in ids]
        call = llm.LLMCall(purpose, model, input_tokens=100, output_tokens=20, cost_usd=0.001)
        tracker.add(call)
        return {"results": res}, call
    monkeypatch.setattr(verify.llm, "structured", structured)


def _setup(dbp):
    inv = db.create_investigation("F", 2, dbp)
    db.save_result(inv, vw_result(), dbp)
    return inv


def test_migration_adds_columns(dbp):
    con = db.connect(dbp)
    cols = {r["name"] for r in con.execute("PRAGMA table_info(relations)")}
    con.close()
    assert {"verify_verdict", "verify_issue", "verify_note"} <= cols


def test_verify_writes_and_skips_rejected_and_done(dbp, monkeypatch):
    inv = _setup(dbp)
    rels = db.load_investigation(inv, dbp, with_relevance=False)["relations"]
    db.set_decision(rels[0]["id"], "verworfen", dbp)
    _fake(monkeypatch, {rels[1]["id"]: ("traegt_nicht", "spekulation")})
    s = Settings()
    r = verify.verify_investigation(inv, s, db_path=dbp)
    assert r["pending"] == len(rels) - 1 and r["checked"] == r["pending"] and r["failed"] == 0
    assert r["distribution"]["traegt_nicht"] == 1 and r["cost_usd"] > 0
    d = {x["id"]: x for x in db.load_investigation(inv, dbp, with_relevance=False)["relations"]}
    assert d[rels[0]["id"]]["verify_verdict"] is None
    assert d[rels[1]["id"]]["verify_verdict"] == "traegt_nicht" and d[rels[1]["id"]]["verify_issue"] == "spekulation"
    assert d[rels[1]["id"]]["status"] == rels[1]["status"]  # Status bleibt unberührt
    calls = []
    _fake(monkeypatch, {}, calls)
    assert verify.verify_investigation(inv, s, db_path=dbp)["pending"] == 0 and calls == []
    con = db.connect(dbp)
    assert con.execute("SELECT COUNT(*) FROM llm_calls WHERE purpose='verify' AND investigation_id=?",
                       (inv,)).fetchone()[0] == 1
    con.close()


def test_batches_of_15(dbp, monkeypatch):
    edges = [dict(id=i, subject="A", predicate="liefert_an", object="B", zeitbezug="unklar", quote="q")
             for i in range(1, 36)]
    calls = []
    _fake(monkeypatch, {}, calls)
    res = verify.verify_edges(llm.CostTracker(1.0), "m", edges, "low")
    assert len(calls) == 3 and len(res) == 35


def test_failed_call_leaves_no_verdict_and_safely_never_raises(dbp, monkeypatch):
    inv = _setup(dbp)
    # conftest sperrt die API: structured liefert ok=False, keine Urteile, keine Ausnahme
    r = verify.verify_investigation(inv, Settings(), db_path=dbp)
    assert r["checked"] == 0 and r["failed"] == r["pending"] > 0

    def boom(*a, **k):
        raise RuntimeError("x")
    monkeypatch.setattr(verify, "verify_investigation", boom)
    assert verify.verify_safely(inv, Settings(), db_path=dbp) is None


def test_switch_off(dbp, monkeypatch):
    inv = _setup(dbp)
    calls = []
    _fake(monkeypatch, {}, calls)
    assert verify.verify_safely(inv, Settings(verify=False), db_path=dbp) is None and calls == []


def test_export_import_roundtrip_and_old_export(dbp, monkeypatch):
    inv = _setup(dbp)
    _fake(monkeypatch, {})
    verify.verify_investigation(inv, Settings(), db_path=dbp)
    data = db.export_investigation(inv, dbp)
    assert any(r["verify_verdict"] == "traegt" for r in data["relations"])
    new = db.import_investigation(data, dbp)
    rels = db.load_investigation(new, dbp, with_relevance=False)["relations"]
    assert all(r["verify_verdict"] == "traegt" and r["verify_note"] == "Test" for r in rels)
    for r in data["relations"]:  # alter Export ohne Felder
        for k in ("verify_verdict", "verify_issue", "verify_note"):
            r.pop(k)
    old = db.import_investigation(data, dbp)
    assert all(r["verify_verdict"] is None for r in db.load_investigation(old, dbp, with_relevance=False)["relations"])


def test_parallel_batches_same_result_as_sequential(dbp, monkeypatch):
    import threading
    import time
    edges = [dict(id=i, subject="A", predicate="liefert_an", object="B", zeitbezug="unklar", quote="q")
             for i in range(1, 91)]
    verdicts = {i: (("traegt", "keins") if i % 3 else ("traegt_nicht", "spekulation")) for i in range(1, 91)}
    threads, active, peak = set(), [0], [0]
    lock = threading.Lock()
    base_calls = []
    _fake(monkeypatch, verdicts, base_calls)
    seq = verify.verify_edges(llm.CostTracker(1.0), "m", edges, "low")
    inner = verify.llm.structured

    def slow(*a, **k):
        with lock:
            threads.add(threading.get_ident()); active[0] += 1; peak[0] = max(peak[0], active[0])
        time.sleep(0.05)
        try:
            return inner(*a, **k)
        finally:
            with lock:
                active[0] -= 1
    monkeypatch.setattr(verify.llm, "structured", slow)
    par = verify.verify_edges(llm.CostTracker(1.0), "m", edges, "low")
    assert par == seq and len(par) == 90
    assert 1 < peak[0] <= verify.MAX_WORKERS


def test_parallel_budget_exceeded_ends_quietly(dbp, monkeypatch):
    edges = [dict(id=i, subject="A", predicate="liefert_an", object="B", zeitbezug="unklar", quote="q")
             for i in range(1, 61)]

    def structured(tracker, *a, **k):
        tracker.check()
        call = llm.LLMCall("verify", "m", input_tokens=1, output_tokens=1, cost_usd=0.5)
        tracker.add(call)
        import re
        ids = [int(x) for x in re.findall(r"\[id (\d+)\]", a[2])]
        return {"results": [{"id": i, "verdict": "traegt", "issue": "keins", "note": ""} for i in ids]}, call
    monkeypatch.setattr(verify.llm, "structured", structured)
    res = verify.verify_edges(llm.CostTracker(0.5), "m", edges, "low", batch_size=15)
    assert 0 < len(res) < 60
