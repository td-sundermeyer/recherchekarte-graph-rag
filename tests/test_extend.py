import threading
import time

import numpy as np
import pytest
from fastapi.testclient import TestClient

from app import db, llm, pipeline
from app.config import Settings
from app.fetch import Source
from app.pipeline import Chunk, Entity, Evidence, InvestigationResult, Relation
from tests.test_db import make_result


def _vec(seed, dim=8):
    v = np.random.default_rng(seed).normal(size=dim).astype(np.float32)
    return v / np.linalg.norm(v)


def ext_result():
    """Erweiterungslauf: http://a ist schon bekannt, http://n neu. CATL und BMW gibt es schon, VW ist neu."""
    res = InvestigationResult(question="Wer beteiligt sich an CATL?")
    res.sources = [Source("http://a", "A", "dup", "2026-10-05", True), Source("http://n", "N", "neu", "2026-10-05", True)]
    res.chunks = [Chunk(0, 0, "Doppelter Abschnitt aus bekannter Quelle.", _vec(10), True),
                  Chunk(1, 0, "CATL liefert Batterien an BMW und an Mercedes.", _vec(11), True)]
    res.entities = [Entity("catl", "CATL", "unternehmen", ["CATL", "CATL Group"]),
                    Entity("bmw", "BMW", "marke", ["BMW"]),
                    Entity("mercedes", "Mercedes", "unternehmen", ["Mercedes"])]
    res.relations = [
        Relation("catl", "liefert_an", "bmw", "aktuell", "belegt",  # gibt es schon: Beleg kommt dazu
                 [Evidence("CATL liefert Batterien an BMW und an Mercedes.", 1, "http://n", "belegt")]),
        Relation("catl", "liefert_an", "mercedes", "aktuell", "belegt",  # neu
                 [Evidence("CATL liefert Batterien an BMW und an Mercedes.", 1, "http://n", "belegt")]),
        Relation("bmw", "kooperiert_mit", "mercedes", "unklar", "belegt",  # nur aus der doppelten Quelle: entfällt
                 [Evidence("Doppelter Abschnitt aus bekannter Quelle.", 0, "http://a", "belegt")]),
    ]
    res.calls = [llm.LLMCall("extract", "gpt-5.4-nano", 100, 0, 10, 0.002, 0.5)]
    res.stats = {"cost_usd": 0.002, "tokens": {"input": 100, "cached": 0, "output": 10}, "runtime_s": 2.0,
                 "n_sources_ok": 2, "prompt_version": "V3"}
    res.notes = ["Suchanfragen: x"]
    return res


@pytest.fixture
def dbp(tmp_path, monkeypatch):
    monkeypatch.setenv("DB_PATH", str(tmp_path / "t.db"))
    for v in ("BASIC_AUTH_USER", "BASIC_AUTH_PASS", "REQUIRE_AUTH"):
        monkeypatch.delenv(v, raising=False)
    db.init_db()
    return str(tmp_path / "t.db")


def _base(dbp):
    inv = db.create_investigation("Erste Frage", 3, dbp)
    res = make_result()
    res.stats["n_sources_ok"] = 2
    db.save_result(inv, res, dbp)
    return inv


def test_start_step_and_step_ids(dbp):
    inv = _base(dbp)
    d = db.load_investigation(inv, dbp)
    assert len(d["steps"]) == 1 and d["steps"][0]["kind"] == "start" and d["steps"][0]["question"] == "Erste Frage"
    assert d["steps"][0]["n_sources_ok"] == 2 and d["steps"][0]["n_new_relations"] == 2
    sid = d["steps"][0]["id"]
    assert all(e["step_id"] == sid for e in d["entities"]) and all(r["step_id"] == sid for r in d["relations"])


def test_append_result(dbp):
    inv = _base(dbp)
    before = db.load_investigation(inv, dbp)
    cost0 = before["investigation"]["cost_usd"]
    step = db.create_step(inv, "Wer beteiligt sich an CATL?", "extend", dbp)
    info = db.append_result(inv, ext_result(), step, dbp)
    assert info["n_sources_new"] == 1 and info["n_sources_skipped"] == 1
    assert info["n_new_entities"] == 1 and info["n_new_relations"] == 1
    d = db.load_investigation(inv, dbp)
    assert len(d["sources"]) == 4 and [s["url"] for s in d["sources"]].count("http://a") == 1
    ids, texts, mat = db.load_chunks(inv, dbp)
    assert len(ids) == 4 and "Doppelter Abschnitt aus bekannter Quelle." not in texts
    # Entität per Schlüssel abgebildet, Alias ergänzt, kein Duplikat
    names = [e["name"] for e in d["entities"]]
    assert names.count("CATL") == 1 and "Mercedes" in names and len(names) == 5
    catl = next(e for e in d["entities"] if e["name"] == "CATL")
    assert "CATL Group" in catl["aliases"] and catl["step_id"] != step
    merc = next(e for e in d["entities"] if e["name"] == "Mercedes")
    assert merc["step_id"] == step
    # bestehende Relation bekam den Beleg, neue Relation trägt step_id
    by = {(r["subject_name"], r["predicate"], r["object_name"]): r for r in d["relations"]}
    assert len(d["relations"]) == 3
    assert len(by[("CATL", "liefert_an", "BMW")]["evidences"]) == 2 and by[("CATL", "liefert_an", "BMW")]["step_id"] != step
    assert by[("CATL", "liefert_an", "Mercedes")]["step_id"] == step
    assert ("BMW", "kooperiert_mit", "Mercedes") not in by
    # Kosten, Laufzeit, Schritt, Kennzahlen
    inv_d = d["investigation"]
    assert inv_d["cost_usd"] == pytest.approx(cost0 + 0.002) and inv_d["stats"]["runtime_s"] == pytest.approx(5.0)
    assert inv_d["stats"]["n_relations"] == 3 and inv_d["stats"]["n_entities"] == 5
    assert inv_d["stats"]["n_sources_ok"] == 3  # 2 vorhandene + 1 neue
    st = next(s for s in d["steps"] if s["id"] == step)
    assert st["n_sources_ok"] == 1 and st["n_new_relations"] == 1 and st["cost_usd"] == pytest.approx(0.002)
    assert any("Erweiterung" in n for n in inv_d["stats"]["notes"])
    # keine Doppelzählung: write_calls=False schreibt keine llm_calls
    assert db.total_cost_usd(dbp) == pytest.approx(0.003)


def test_append_maps_entity_by_alias(dbp):
    inv = _base(dbp)
    res = ext_result()
    res.entities = [Entity("contemporary amperex technology", "Contemporary Amperex", "unternehmen", ["Contemporary Amperex"])]
    res.entities[0].aliases.append("CATL")  # Alias trifft vorhandene Entität
    res.relations = []
    step = db.create_step(inv, "q", "extend", dbp)
    info = db.append_result(inv, res, step, dbp)
    assert info["n_new_entities"] == 0
    assert "Contemporary Amperex" in next(e for e in db.load_investigation(inv, dbp)["entities"]
                                          if e["name"] == "CATL")["aliases"]


def _fake_extend_run(result_fn=None, error=None):
    def run(question, n_sources, urls, settings, progress, investigation_id, tracker, skip_urls=None):
        tracker.add(llm.LLMCall("extract", "gpt-5.4-nano", cost_usd=0.002))
        if error:
            raise error
        res = (result_fn or ext_result)()
        res.calls = list(tracker.calls)
        return res
    return run


def test_extend_and_store_success(dbp, monkeypatch):
    inv = _base(dbp)
    seen = {}

    def run(*a, **k):
        seen["skip"] = k.get("skip_urls")
        return _fake_extend_run()(*a, **k)
    monkeypatch.setattr(pipeline, "run_investigation", run)
    monkeypatch.setattr("app.resolve.resolve_safely", lambda *a, **k: {"cost_usd": 0.001})
    step = db.begin_extend(inv, "Frage 2", dbp)
    assert db.load_investigation(inv, dbp)["investigation"]["status"] == "laeuft"
    pipeline.extend_and_store(inv, step, "Frage 2", 5, settings=Settings(db_path=dbp))
    d = db.load_investigation(inv, dbp)
    assert d["investigation"]["status"] == "fertig" and d["investigation"]["last_extend_error"] is None
    assert seen["skip"] == {"http://a", "http://b", "http://c"}
    assert [s["kind"] for s in d["steps"]] == ["start", "extend"]
    assert d["steps"][1]["question"] == "Frage 2" and d["steps"][1]["cost_usd"] == pytest.approx(0.003)
    assert db.total_cost_usd(dbp) == pytest.approx(0.003 + 0.002)  # make_result (0.003) + ein Aufruf, nicht doppelt


def test_extend_failure_keeps_investigation(dbp, monkeypatch):
    inv = _base(dbp)
    before = db.load_investigation(inv, dbp)
    monkeypatch.setattr(pipeline, "run_investigation", _fake_extend_run(error=RuntimeError("kaputt sk-abc123")))
    step = db.begin_extend(inv, "Frage 2", dbp)
    with pytest.raises(RuntimeError):
        pipeline.extend_and_store(inv, step, "Frage 2", 5, settings=Settings(db_path=dbp))
    after = db.load_investigation(inv, dbp)
    assert after["investigation"]["status"] == "fertig" and after["investigation"]["error"] is None
    assert "kaputt" in after["investigation"]["last_extend_error"] and "sk-abc123" not in after["investigation"]["last_extend_error"]
    assert after["entities"] == before["entities"] and after["relations"] == before["relations"]
    assert len(after["steps"]) == 1 and after["investigation"]["stats"]["n_relations"] == 2
    assert after["investigation"]["cost_usd"] == before["investigation"]["cost_usd"]
    assert db.total_cost_usd(dbp) == pytest.approx(0.003 + 0.002)  # gezahlter Aufruf bleibt protokolliert


def test_append_failure_is_atomic(dbp, monkeypatch):
    inv = _base(dbp)
    before = db.load_investigation(inv, dbp)
    bad = ext_result()
    bad.relations[1].object_key = "gibt es nicht"  # KeyError mitten in der Transaktion
    monkeypatch.setattr(pipeline, "run_investigation", _fake_extend_run(lambda: bad))
    step = db.begin_extend(inv, "Frage 2", dbp)
    with pytest.raises(KeyError):
        pipeline.extend_and_store(inv, step, "Frage 2", 5, settings=Settings(db_path=dbp))
    after = db.load_investigation(inv, dbp)
    assert after["investigation"]["status"] == "fertig"
    assert len(after["sources"]) == 3 and len(after["entities"]) == 4 and len(after["relations"]) == 2
    assert db.load_chunks(inv, dbp)[2].shape[0] == 3


def test_begin_extend_only_when_done(dbp):
    running = db.create_investigation("läuft", 1, dbp)
    assert db.begin_extend(running, "x", dbp) is None
    inv = _base(dbp)
    assert db.begin_extend(inv, "x", dbp) is not None
    assert db.begin_extend(inv, "y", dbp) is None  # läuft schon


def test_stale_extend_restored_on_startup(dbp):
    inv = _base(dbp)
    db.begin_extend(inv, "Frage 2", dbp)
    from app.main import app
    with TestClient(app):
        pass
    d = db.load_investigation(inv)
    assert d["investigation"]["status"] == "fertig" and "Neustart" in d["investigation"]["last_extend_error"]
    assert len(d["steps"]) == 1 and len(d["relations"]) == 2


# ---- API ----

@pytest.fixture
def client(dbp):
    from app.main import app
    with TestClient(app) as c:
        c.inv = _base(dbp)
        yield c


def test_extend_endpoint(client, monkeypatch):
    done = threading.Event()
    seen = {}

    def fake(inv_id, step_id, question, n_sources=10, urls=None, settings=None, progress=None):
        seen.update(inv=inv_id, step=step_id, q=question, n=n_sources, urls=urls)
        db.finish_extend(inv_id, step_id)
        done.set()
        return {}
    monkeypatch.setattr(pipeline, "extend_and_store", fake)
    r = client.post(f"/api/investigations/{client.inv}/extend",
                    json={"question": "  Mehr zu CATL?  ", "n_sources": 4, "urls": ["https://x.de"]})
    assert r.status_code == 200 and r.json()["id"] == client.inv and r.json()["step_id"] > 0
    assert done.wait(5)
    assert seen["q"] == "Mehr zu CATL?" and seen["n"] == 4 and seen["urls"] == ["https://x.de"]
    assert client.get(f"/api/investigations/{client.inv}/status").json()["status"] == "fertig"
    steps = client.get(f"/api/investigations/{client.inv}").json()["steps"]
    assert [s["kind"] for s in steps] == ["start", "extend"]
    from app import main
    for _ in range(50):  # Sperre wird nach dem Lauf freigegeben
        if main._run_lock.acquire(blocking=False):
            main._run_lock.release()
            break
        time.sleep(0.1)
    else:
        pytest.fail("Sperre nicht freigegeben")


def test_extend_endpoint_validation_and_conflicts(client):
    from app import main
    url = f"/api/investigations/{client.inv}/extend"
    assert client.post(url, json={"question": " "}).status_code == 400
    assert client.post(url, json={"question": "x", "n_sources": 21}).status_code == 422
    assert client.post(url, json={"question": "x", "urls": ["ftp://a"]}).status_code == 400
    assert client.post("/api/investigations/999/extend", json={"question": "x"}).status_code == 404
    assert main._run_lock.acquire(blocking=False)
    try:
        assert client.post(url, json={"question": "x"}).status_code == 409
    finally:
        main._run_lock.release()
    running = db.create_investigation("läuft", 1)  # nicht fertig
    assert client.post(f"/api/investigations/{running}/extend", json={"question": "x"}).status_code == 409
    assert main._run_lock.acquire(blocking=False)  # Sperre nach 409 wieder frei
    main._run_lock.release()
