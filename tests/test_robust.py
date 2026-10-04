import base64
import threading
import time
import types
from pathlib import Path

import numpy as np
import pytest
from fastapi.testclient import TestClient

from app import answer, db, llm, pipeline
from app.config import Settings
from app.extract import ChunkExtraction, ExtractedRelation
from app.fetch import Source
from tests.test_db import make_result

TEXT = "Dies ist ein langer Absatz mit genug Text für den Test. " * 8


@pytest.fixture
def dbp(tmp_path, monkeypatch):
    monkeypatch.setenv("DB_PATH", str(tmp_path / "r.db"))
    for v in ("BASIC_AUTH_USER", "BASIC_AUTH_PASS", "REQUIRE_AUTH"):
        monkeypatch.delenv(v, raising=False)
    db.init_db()
    return str(tmp_path / "r.db")


# ---- safe_error, Preise, Tracker ----

def test_safe_error_masks_key_and_truncates():
    e = RuntimeError("Falscher Key sk-proj-AbC_123-xyz***abc. " + "x" * 500)
    out = llm.safe_error(e)
    assert "sk-proj" not in out and "sk-***" in out and out.startswith("RuntimeError: ")
    assert len(out) <= 200


def _fake_client(usage_in=1000, usage_out=100):
    resp = types.SimpleNamespace(
        output_text="{}", usage=types.SimpleNamespace(
            input_tokens=usage_in, output_tokens=usage_out,
            input_tokens_details=types.SimpleNamespace(cached_tokens=0)))
    return types.SimpleNamespace(responses=types.SimpleNamespace(create=lambda **k: resp))


def test_unknown_model_not_free(monkeypatch):
    monkeypatch.setattr(llm, "get_client", lambda: _fake_client())
    tr = llm.CostTracker(10.0)
    _, call = llm.text(tr, "gpt-unbekannt", "s", "u", None, "t")
    assert call.ok and call.cost_usd > 0 and "Unbekanntes Modell" in call.error
    assert call.cost_usd == pytest.approx(llm.cost_usd("gpt-5.4-mini", 1000, 0, 100))


def test_on_call_logs_each_call(dbp):
    inv = db.create_investigation("F", 1, dbp)
    tr = llm.CostTracker(1.0, on_call=lambda c: db.log_calls([c], investigation_id=inv, db_path=dbp))
    tr.add(llm.LLMCall("a", "gpt-5.4-nano", cost_usd=0.01))
    tr.add(llm.LLMCall("b", "gpt-5.4-nano", cost_usd=0.02))
    assert db.total_cost_usd(dbp) == pytest.approx(0.03)


# ---- Doppelzählung, Fehlerpfad ----

def test_run_and_store_no_double_count(dbp, monkeypatch):
    def fake_run(question, n_sources, urls, settings, progress, investigation_id, tracker):
        tracker.add(llm.LLMCall("embed", "text-embedding-3-small", cost_usd=0.002))
        tracker.add(llm.LLMCall("extract", "gpt-5.4-nano", cost_usd=0.001))
        res = make_result()
        res.calls = list(tracker.calls)
        return res
    monkeypatch.setattr(pipeline, "run_investigation", fake_run)
    inv = pipeline.run_and_store("F", 1, settings=Settings(db_path=dbp), investigation_id=db.create_investigation("F", 1))
    assert db.total_cost_usd() == pytest.approx(0.003)
    assert db.load_investigation(inv)["investigation"]["status"] == "fertig"


def test_run_and_store_failure_logs_once(dbp, monkeypatch):
    def fake_run(question, n_sources, urls, settings, progress, investigation_id, tracker):
        tracker.add(llm.LLMCall("extract", "gpt-5.4-nano", cost_usd=0.004))
        raise RuntimeError("kaputt sk-abc123")
    monkeypatch.setattr(pipeline, "run_investigation", fake_run)
    inv_id = db.create_investigation("F", 1)
    with pytest.raises(RuntimeError):
        pipeline.run_and_store("F", 1, settings=Settings(db_path=dbp), investigation_id=inv_id)
    inv = db.load_investigation(inv_id)["investigation"]
    assert inv["status"] == "fehler" and "sk-abc123" not in inv["error"]
    assert db.total_cost_usd() == pytest.approx(0.004)


def test_answer_logs_paid_calls_on_exception(dbp, monkeypatch):
    inv = db.create_investigation("F", 1)
    db.save_result(inv, make_result(), write_calls=False)

    def fake_embed(tracker, model, texts, purpose):
        tracker.add(llm.LLMCall("answer_embed", model, cost_usd=0.0005))
        return np.ones((1, 8), dtype=np.float32)

    def fake_text(*a, **k):
        raise RuntimeError("Netzfehler")
    monkeypatch.setattr(answer.llm, "embed", fake_embed)
    monkeypatch.setattr(answer.llm, "text", fake_text)
    with pytest.raises(RuntimeError):
        answer.answer_question(inv, "Wer?", "rag", Settings(db_path=dbp))
    assert db.total_cost_usd() == pytest.approx(0.0005)


# ---- Pipeline: stille Leerergebnisse, Entitätstyp ----

def _run(monkeypatch, sources, extract=None, structured=None):
    monkeypatch.setattr(pipeline, "fetch_all", lambda urls, settings: sources)
    monkeypatch.setattr(pipeline.llm, "embed",
                        lambda tr, m, texts, p: np.ones((len(texts), 4), dtype=np.float32) / 2)
    if extract:
        monkeypatch.setattr(pipeline, "extract_chunk", extract)
    if structured:
        monkeypatch.setattr(pipeline.llm, "structured", structured)
    urls = [s.url for s in sources]
    return pipeline.run_investigation("Frage?", n_sources=len(urls), urls=urls, settings=Settings())


def test_zero_sources_is_error(monkeypatch):
    bad = [Source("http://a", "", "", "t", False, "HTTP 404")]
    with pytest.raises(RuntimeError, match="Keine Quelle ladbar"):
        _run(monkeypatch, bad)


def test_all_extractions_failed_is_error(monkeypatch):
    def structured(tracker, *a, **k):
        call = llm.LLMCall("extract", "gpt-5.4-nano", ok=False, error="RateLimitError: zu viele")
        tracker.add(call)
        return None, call
    with pytest.raises(RuntimeError, match="RateLimitError"):
        _run(monkeypatch, [Source("http://a", "A", TEXT, "t", True)], structured=structured)


def _rel(s, o):
    return ExtractedRelation(s, "liefert_an", o, "q", "aktuell", "belegt")


def test_real_type_replaces_fallback(monkeypatch):
    srcs = [Source("http://a", "A", TEXT, "t", True), Source("http://b", "B", TEXT, "t", True)]

    def extract(tracker, settings, question, source, chunk):
        if source.url == "http://a":  # nur Relation: Typ "organisation" ist Platzhalter
            return ChunkExtraction(entities=[{"name": "CATL", "type": "organisation", "fallback": True},
                                             {"name": "BMW", "type": "organisation", "fallback": True}],
                                   relations=[_rel("CATL", "BMW")])
        return ChunkExtraction(entities=[{"name": "CATL", "type": "unternehmen"}])
    res = _run(monkeypatch, srcs, extract=extract)
    assert {e.name: e.type for e in res.entities} == {"CATL": "unternehmen", "BMW": "organisation"}


def test_real_type_not_overwritten_by_fallback(monkeypatch):
    srcs = [Source("http://a", "A", TEXT, "t", True), Source("http://b", "B", TEXT, "t", True)]

    def extract(tracker, settings, question, source, chunk):
        if source.url == "http://a":
            return ChunkExtraction(entities=[{"name": "CATL", "type": "unternehmen"}])
        return ChunkExtraction(entities=[{"name": "CATL", "type": "organisation", "fallback": True},
                                         {"name": "BMW", "type": "organisation", "fallback": True}],
                               relations=[_rel("CATL", "BMW")])
    res = _run(monkeypatch, srcs, extract=extract)
    assert {e.name: e.type for e in res.entities}["CATL"] == "unternehmen"


# ---- API ----

@pytest.fixture
def client(dbp):
    from app.main import app
    with TestClient(app) as c:
        yield c


def test_stale_running_marked_on_startup(dbp):
    inv = db.create_investigation("hängt", 1)
    done = db.create_investigation("fertig", 1)
    db.save_result(done, make_result(), write_calls=False)
    from app.main import app
    with TestClient(app):
        pass
    d = db.load_investigation(inv)["investigation"]
    assert d["status"] == "fehler" and d["error"] == "Abgebrochen (Server-Neustart)"
    assert db.load_investigation(done)["investigation"]["status"] == "fertig"


def test_only_one_running_investigation(client):
    from app import main
    assert main._run_lock.acquire(blocking=False)
    try:
        r = client.post("/api/investigations", json={"question": "x"})
        assert r.status_code == 409 and "bereits eine Recherche" in r.json()["detail"]
    finally:
        main._run_lock.release()


def test_lock_released_after_run(client, monkeypatch):
    from app import main
    done = threading.Event()

    def fake(question, **k):
        done.set()
        return 1
    monkeypatch.setattr(pipeline, "run_and_store", fake)
    assert client.post("/api/investigations", json={"question": "x"}).status_code == 200
    assert done.wait(5)
    for _ in range(50):
        if main._run_lock.acquire(blocking=False):
            main._run_lock.release()
            return
        time.sleep(0.1)
    pytest.fail("Sperre wurde nicht freigegeben")


def _export(client):
    inv = db.create_investigation("F", 1)
    db.save_result(inv, make_result(), write_calls=False)
    return client.get(f"/api/investigations/{inv}/export").json()


def test_import_ignores_unknown_columns(client):
    data = _export(client)
    data["investigation"]["evil) VALUES (1); DROP TABLE sources; --"] = "x"
    data["investigation"]["nicht_vorhanden"] = 1
    r = client.post("/api/import", json=data)
    assert r.status_code == 200
    assert len(client.get(f"/api/investigations/{r.json()['id']}").json()["sources"]) == 3


def test_import_rejects_mixed_embedding_dims(client):
    data = _export(client)
    data["chunks"][0]["embedding"] = base64.b64encode(np.zeros(5, dtype=np.float32).tobytes()).decode()
    r = client.post("/api/import", json=data)
    assert r.status_code == 400 and "Dimension" in r.json()["detail"]


def test_import_too_large(client):
    r = client.post("/api/import", content=b"x" * (30 * 1024 * 1024 + 1),
                    headers={"content-type": "application/json"})
    assert r.status_code == 413


def test_import_bad_json(client):
    assert client.post("/api/import", content=b"{kaputt", headers={"content-type": "application/json"}).status_code == 400
    assert client.post("/api/import", json=[1]).status_code == 400


def test_require_auth_without_credentials(client, monkeypatch):
    monkeypatch.setenv("REQUIRE_AUTH", "1")
    for path in ("/", "/api/investigations", "/static/app.js"):
        r = client.get(path)
        assert r.status_code == 503 and "Zugangsschutz nicht konfiguriert" in r.text
    assert client.get("/healthz").status_code == 200
    monkeypatch.setenv("BASIC_AUTH_USER", "u")
    monkeypatch.setenv("BASIC_AUTH_PASS", "p")
    assert client.get("/api/investigations").status_code == 401
    assert client.get("/api/investigations", auth=("u", "p")).status_code == 200


def test_dockerfile_requires_auth():
    assert "REQUIRE_AUTH=1" in (Path(__file__).parents[1] / "Dockerfile").read_text(encoding="utf-8")
