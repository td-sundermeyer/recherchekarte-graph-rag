"""Funde aus dem Code-Review vom 06.10. abends. Kein echter API-Aufruf."""
import pytest
from fastapi.testclient import TestClient

from app import db, llm, pipeline, verify
from app.config import Settings
from tests.test_db import make_result


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DB_PATH", str(tmp_path / "t.db"))
    for v in ("BASIC_AUTH_USER", "BASIC_AUTH_PASS", "REQUIRE_AUTH"):
        monkeypatch.delenv(v, raising=False)
    db.init_db()
    inv = db.create_investigation("Wer liefert an wen?", 3)
    db.save_result(inv, make_result())
    from app.main import app
    with TestClient(app) as c:
        c.inv = inv
        yield c


def test_cross_site_post_rejected_same_origin_allowed(client, monkeypatch):
    monkeypatch.setattr("app.verify.verify_investigation", lambda *a, **k: {"checked": 0})
    url = f"/api/investigations/{client.inv}/verify"
    assert client.post(url, headers={"Origin": "https://boese.example"}).status_code == 403
    assert client.post(url, headers={"Sec-Fetch-Site": "cross-site"}).status_code == 403
    assert client.post(url, headers={"Origin": "null"}).status_code == 403
    # gleiche Herkunft (TestClient-Host ist "testserver") und ohne Origin (curl) erlaubt
    assert client.post(url, headers={"Origin": "http://testserver", "Sec-Fetch-Site": "same-origin"}).status_code == 200
    assert client.post(url).status_code == 200
    # Lesen bleibt von überall möglich (nur Schreibschutz)
    assert client.get(f"/api/investigations/{client.inv}", headers={"Origin": "https://boese.example"}).status_code == 200
    assert client.delete(f"/api/investigations/{client.inv}", headers={"Origin": "https://boese.example"}).status_code == 403


def test_busy_lock_blocks_parallel_verify_delete_extend(client, monkeypatch):
    from app import main
    main._inv_busy.add(client.inv)
    try:
        monkeypatch.setattr("app.verify.verify_investigation", lambda *a, **k: {"checked": 0})
        assert client.post(f"/api/investigations/{client.inv}/verify").status_code == 409
        assert client.post(f"/api/investigations/{client.inv}/briefing").status_code == 409
        assert client.delete(f"/api/investigations/{client.inv}").status_code == 409
        assert client.post(f"/api/investigations/{client.inv}/extend", json={"question": "Mehr?"}).status_code == 409
    finally:
        main._inv_busy.discard(client.inv)
    assert client.post(f"/api/investigations/{client.inv}/verify").status_code == 200
    assert not main._inv_busy  # nach dem Aufruf wieder frei


def test_delete_is_atomic_against_running(client):
    con = db.connect()
    con.execute("UPDATE investigations SET extending=1 WHERE id=?", (client.inv,))
    con.commit()
    con.close()
    assert db.delete_investigation(client.inv) == "laeuft"
    assert any(r["id"] == client.inv for r in db.list_investigations())


def test_verify_survives_bad_batch(tmp_path, monkeypatch):
    edges = [{"id": i, "subject": "A", "predicate": "liefert_an", "object": "B", "zeitbezug": "aktuell",
              "quote": "A liefert an B"} for i in range(1, 31)]
    n = {"c": 0}

    def structured(tracker, model, system, user, schema, name, effort, purpose):
        n["c"] += 1
        ids = [int(x) for x in __import__("re").findall(r"\[id (\d+)\]", user)]
        if 1 in ids:
            raise RuntimeError("kaputt")
        if 16 in ids:
            return {"results": [{"id": 16, "verdict": "traegt"}, "kein dict"]}, None
        return {"results": []}, None
    monkeypatch.setattr(verify.llm, "structured", structured)
    out = verify.verify_edges(llm.CostTracker(1.0), "m", edges, "low")
    assert out == {16: {"id": 16, "verdict": "traegt"}}


def test_deep_rounds_stop_at_cumulative_cap(tmp_path, monkeypatch):
    dbp = str(tmp_path / "d.db")
    monkeypatch.setenv("DB_PATH", dbp)
    db.init_db()
    inv = db.create_investigation("Wer liefert an wen?", 3, depth=3)
    db.save_result(inv, make_result(), mark_done=False)
    db.log_calls([llm.LLMCall("extract", "m", cost_usd=0.7)], investigation_id=inv)
    called = []
    monkeypatch.setattr(pipeline, "run_investigation", lambda *a, **k: called.append(1))
    monkeypatch.setattr("app.resolve.resolve_safely", lambda *a, **k: {"cost_usd": 0.0})
    monkeypatch.setattr("app.verify.verify_safely", lambda *a, **k: {"cost_usd": 0.0})
    pipeline.deep_rounds(inv, "Wer liefert an wen?", 3, settings=Settings(db_path=dbp, max_deep_cost_usd=0.6))
    assert not called
    notes = db.load_investigation(inv, with_relevance=False)["investigation"]["stats"]["notes"]
    assert any("Obergrenze Tiefenrecherche" in x for x in notes)


def test_verify_checks_total_budget(tmp_path, monkeypatch):
    from app.answer import TotalBudgetExceeded
    dbp = str(tmp_path / "v.db")
    db.init_db(dbp)
    monkeypatch.setattr("app.answer.db.total_cost_usd", lambda *a, **k: 99.0)
    with pytest.raises(TotalBudgetExceeded):
        verify.verify_investigation(1, Settings(db_path=dbp), db_path=dbp)
    assert verify.verify_safely(1, Settings(db_path=dbp), db_path=dbp) is None
