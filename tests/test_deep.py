"""Tiefenrecherche (B1) und Löschen (B2), 2026-10-06. Kein echter API-Aufruf."""
import pytest
from fastapi.testclient import TestClient

from app import db, llm, pipeline
from app.config import Settings
from tests.test_db import make_result
from tests.test_extend import ext_result


@pytest.fixture
def dbp(tmp_path, monkeypatch):
    monkeypatch.setenv("DB_PATH", str(tmp_path / "t.db"))
    for v in ("BASIC_AUTH_USER", "BASIC_AUTH_PASS", "REQUIRE_AUTH"):
        monkeypatch.delenv(v, raising=False)
    db.init_db()
    return str(tmp_path / "t.db")


def _ent(i, name, typ="unternehmen"):
    return {"id": i, "name": name, "type": typ, "aliases": [], "key": name.lower()}


def _rel(i, s, o, status="belegt", verdict=None):
    return {"id": i, "subject_id": s, "object_id": o, "status": status, "user_decision": None,
            "verify_verdict": verdict}


def test_pick_targets_mixes_question_company_and_hub():
    ents = [_ent(1, "BMW"), _ent(2, "CATL"), _ent(3, "LG"), _ent(4, "Tesla"), _ent(5, "Zelle", "technologie"),
            _ent(6, "Randfirma")]
    rels = [_rel(1, 2, 1), _rel(2, 2, 4), _rel(3, 3, 1), _rel(4, 2, 3), _rel(5, 2, 5), _rel(6, 6, 2, "unbelegt")]
    used: set[str] = set()
    t = pipeline.pick_targets(ents, rels, "Wer beliefert BMW und Tesla?", used)
    names = [e["name"] for e in t]
    assert len(names) == 2 and "Tesla" in names  # in der Frage genannt, wenige Kanten
    assert "Zelle" not in names and "Randfirma" not in names  # Typ bzw. nur unbelegte Kante
    assert used == {n.lower() for n in names}
    t2 = pipeline.pick_targets(ents, rels, "Wer beliefert BMW und Tesla?", used)
    assert not {e["name"] for e in t2} & set(names)  # nie zweimal dieselbe


def test_pick_targets_ignores_traegt_nicht_edges():
    ents = [_ent(1, "A"), _ent(2, "B")]
    rels = [_rel(1, 1, 2, verdict="traegt_nicht")]
    assert pipeline.pick_targets(ents, rels, "x", set()) == []


def test_deep_rounds_runs_extension_rounds(dbp, monkeypatch):
    inv = db.create_investigation("Wer liefert an wen?", 3, dbp, depth=3)
    db.save_result(inv, make_result(), dbp, mark_done=False)
    calls = []

    def run(question, n_sources, urls, settings, progress, investigation_id, tracker, skip_urls=None,
            context=None, step_prefix=""):
        calls.append((question, n_sources, context, step_prefix))
        tracker.add(llm.LLMCall("extract", "gpt-5.4-nano", cost_usd=0.002))
        res = ext_result()
        res.sources[1].url = f"http://neu{len(calls)}"
        for ev in res.relations[0].evidences + res.relations[1].evidences:
            ev.source_url = res.sources[1].url
        res.calls = list(tracker.calls)
        return res
    monkeypatch.setattr(pipeline, "run_investigation", run)
    monkeypatch.setattr("app.resolve.resolve_safely", lambda *a, **k: {"cost_usd": 0.001})
    monkeypatch.setattr("app.verify.verify_safely", lambda *a, **k: {"cost_usd": 0.001})
    pipeline.deep_rounds(inv, "Wer liefert an wen?", 3, settings=Settings(db_path=dbp))
    assert len(calls) == 4  # 2 Runden mal 2 Fragen
    assert all(c[0].startswith("Welche Lieferanten, Kunden und Beteiligungen hat ") for c in calls)
    assert all(c[1] == 8 and c[2] == "Wer liefert an wen?" for c in calls)
    assert calls[0][3].startswith("Runde 2 von 3: Lieferanten, Kunden und Beteiligungen von ")
    assert calls[2][3].startswith("Runde 3 von 3: ")
    assert len({c[0] for c in calls}) == 4
    d = db.load_investigation(inv, dbp, with_relevance=False)
    assert d["investigation"]["round"] == 3 and d["investigation"]["depth"] == 3
    steps = d["steps"]
    assert [s["kind"] for s in steps] == ["start", "extend", "extend", "extend", "extend"]


def test_deep_round_failure_keeps_investigation(dbp, monkeypatch):
    inv = db.create_investigation("Wer liefert an wen?", 3, dbp, depth=3)
    db.save_result(inv, make_result(), dbp, mark_done=False)

    def run(*a, **k):
        raise llm.BudgetExceeded("Grenze")
    monkeypatch.setattr(pipeline, "run_investigation", run)
    monkeypatch.setattr("app.resolve.resolve_safely", lambda *a, **k: {"cost_usd": 0.0})
    monkeypatch.setattr("app.verify.verify_safely", lambda *a, **k: {"cost_usd": 0.0})
    pipeline.deep_rounds(inv, "Wer liefert an wen?", 3, settings=Settings(db_path=dbp))
    db.mark_done(inv, dbp)
    d = db.load_investigation(inv, dbp, with_relevance=False)
    assert d["investigation"]["status"] == "fertig" and len(d["relations"]) == 2
    assert any("Tiefenrecherche in Runde 2 abgebrochen" in n for n in d["investigation"]["stats"]["notes"])
    assert [s["kind"] for s in d["steps"]] == ["start"]  # halber Schritt entfernt, keine Runde 3


def test_run_and_store_depth_one_has_no_rounds(dbp, monkeypatch):
    seen = {}
    monkeypatch.setattr(pipeline, "run_investigation", lambda *a, **k: (seen.setdefault("k", k), make_result())[1])
    monkeypatch.setattr(pipeline, "deep_rounds", lambda *a, **k: seen.setdefault("deep", True))
    monkeypatch.setattr("app.resolve.resolve_safely", lambda *a, **k: None)
    monkeypatch.setattr("app.verify.verify_safely", lambda *a, **k: None)
    pipeline.run_and_store("Frage", 3, settings=Settings(db_path=dbp))
    assert "deep" not in seen and "step_prefix" not in seen["k"]
    pipeline.run_and_store("Frage", 3, settings=Settings(db_path=dbp), depth=2)
    assert seen["deep"] is True


# ---- API ----

@pytest.fixture
def client(dbp):
    from app.main import app
    with TestClient(app) as c:
        c.inv = db.create_investigation("Wer liefert an wen?", 3, dbp)
        db.save_result(c.inv, make_result(), dbp)
        yield c


def test_status_has_depth_and_round(client):
    s = client.get(f"/api/investigations/{client.inv}/status").json()
    assert s["depth"] == 1 and s["round"] == 1
    deep = db.create_investigation("tief", 3, depth=3)
    s = client.get(f"/api/investigations/{deep}/status").json()
    assert s["depth"] == 3 and s["round"] == 1 and s["status"] == "laeuft"


def test_depth_validation(client):
    assert client.post("/api/investigations", json={"question": "x", "depth": 4}).status_code == 422
    assert client.post("/api/investigations", json={"question": "x", "depth": 0}).status_code == 422


def test_delete_investigation(client):
    from app.answer import db as _db  # noqa: F401
    inv = client.inv
    # Frage und Aufrufe anlegen
    qid = db.save_question(inv, "Frage?", "rag", "Antwort", ["A1"], "m", 1, 1, 0.01, 0.1)
    db.log_calls([llm.LLMCall("answer_rag", "m", 10, 0, 5, 0.01, 0.1)], investigation_id=inv, question_id=qid)
    total_before = db.total_cost_usd()
    assert total_before > 0
    assert client.delete("/api/investigations/999").status_code == 404
    r = client.delete(f"/api/investigations/{inv}")
    assert r.status_code == 204 and r.content == b""
    assert client.get(f"/api/investigations/{inv}").status_code == 404
    assert client.get("/api/investigations").json() == []
    con = db.connect()
    try:
        for t in ("sources", "chunks", "entities", "relations", "questions", "research_steps"):
            col = "investigation_id"
            assert con.execute(f"SELECT COUNT(*) FROM {t} WHERE {col}=?", (inv,)).fetchone()[0] == 0, t
        assert con.execute("SELECT COUNT(*) FROM evidence").fetchone()[0] == 0
        assert con.execute("SELECT COUNT(*) FROM aliases").fetchone()[0] == 0
        assert con.execute("SELECT COUNT(*) FROM llm_calls WHERE investigation_id IS NOT NULL").fetchone()[0] == 0
        assert con.execute("SELECT COUNT(*) FROM llm_calls").fetchone()[0] > 0
    finally:
        con.close()
    assert db.total_cost_usd() == pytest.approx(total_before)  # Gesamtkosten bleiben


def test_delete_refuses_running(client):
    running = db.create_investigation("läuft", 1)
    assert client.delete(f"/api/investigations/{running}").status_code == 409
    assert client.get(f"/api/investigations/{running}/status").json()["status"] == "laeuft"
    assert db.begin_extend(client.inv, "mehr") is not None  # extending
    assert client.delete(f"/api/investigations/{client.inv}").status_code == 409
