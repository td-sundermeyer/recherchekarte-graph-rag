import pytest
from fastapi.testclient import TestClient

from app import db
from tests.test_db import make_result


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DB_PATH", str(tmp_path / "t.db"))
    monkeypatch.delenv("BASIC_AUTH_USER", raising=False)
    monkeypatch.delenv("BASIC_AUTH_PASS", raising=False)
    db.init_db()
    inv = db.create_investigation("Wer liefert an wen?", 3)
    db.save_result(inv, make_result())
    from app.main import app
    with TestClient(app) as c:
        c.inv = inv
        yield c


def test_healthz_and_index(client):
    assert client.get("/healthz").json() == {"ok": True}
    r = client.get("/")
    assert r.status_code == 200 and "Recherchekarte" in r.text
    assert client.get("/static/app.js").status_code == 200


def test_list_and_load(client):
    rows = client.get("/api/investigations").json()
    assert len(rows) == 1 and rows[0]["n_relations"] == 2 and rows[0]["status"] == "fertig"
    data = client.get(f"/api/investigations/{client.inv}").json()
    assert len(data["entities"]) == 4 and len(data["relations"]) == 2
    assert client.get(f"/api/investigations/{client.inv}/status").json()["status"] == "fertig"
    assert client.get("/api/investigations/999").status_code == 404


def test_chunk_export_import_costs(client):
    ev = client.get(f"/api/investigations/{client.inv}").json()["relations"][0]["evidences"][0]
    c = client.get(f"/api/chunks/{ev['chunk_id']}").json()
    assert "CATL" in c["text"] and c["source_url"] == "http://a"
    assert client.get("/api/chunks/9999").status_code == 404
    exp = client.get(f"/api/investigations/{client.inv}/export")
    assert "recherche-" in exp.headers["content-disposition"]
    new = client.post("/api/import", json=exp.json()).json()["id"]
    assert new != client.inv
    assert client.post("/api/import", json={"version": 99}).status_code == 400
    costs = client.get("/api/costs").json()
    assert costs["total_usd"] > 0 and costs["by_purpose"]


def test_validation(client):
    assert client.post("/api/investigations", json={"question": "  "}).status_code == 400
    assert client.post("/api/investigations", json={"question": "x" * 501}).status_code == 400
    assert client.post("/api/investigations", json={"question": "x", "urls": ["ftp://a"]}).status_code == 400
    assert client.post("/api/investigations", json={"question": "x", "n_sources": 21}).status_code == 422
    assert client.post(f"/api/investigations/{client.inv}/ask", json={"question": "x", "mode": "foo"}).status_code == 400
    assert client.post("/api/investigations/999/ask", json={"question": "x", "mode": "rag"}).status_code == 404


def test_basic_auth(client, monkeypatch):
    monkeypatch.setenv("BASIC_AUTH_USER", "u")
    monkeypatch.setenv("BASIC_AUTH_PASS", "p")
    r = client.get("/api/investigations")
    assert r.status_code == 401 and r.headers["www-authenticate"].startswith("Basic")
    assert client.get("/api/investigations", auth=("u", "falsch")).status_code == 401
    assert client.get("/api/investigations", auth=("u", "p")).status_code == 200
    assert client.get("/healthz").status_code == 200


def test_decision_endpoint(client):
    rid = client.get(f"/api/investigations/{client.inv}").json()["relations"][0]["id"]
    def cur():
        return next(r for r in client.get(f"/api/investigations/{client.inv}").json()["relations"] if r["id"] == rid)
    assert cur()["user_decision"] is None
    assert client.post(f"/api/relations/{rid}/decision", json={"decision": "verworfen"}).status_code == 200
    assert cur()["user_decision"] == "verworfen"
    assert client.post(f"/api/relations/{rid}/decision", json={"decision": "bestaetigt"}).json()["user_decision"] == "bestaetigt"
    assert client.post(f"/api/relations/{rid}/decision", json={"decision": "quatsch"}).status_code == 400
    assert client.post(f"/api/relations/{rid}/decision", json={"decision": None}).status_code == 200
    assert cur()["user_decision"] is None
    assert client.post("/api/relations/99999/decision", json={"decision": None}).status_code == 404
    assert "conflicts" in client.get(f"/api/investigations/{client.inv}").json()


# ---- Pfade (Phase A) ----

def _chain_inv():
    """CATL liefert an BMW, BMW kooperiert mit Tesla (CATL und Tesla ohne direkte Kante), Audi isoliert."""
    from app.fetch import Source
    from app.pipeline import Chunk, Entity, Evidence, InvestigationResult, Relation
    from tests.test_db import _vec
    res = InvestigationResult(question="Kette?")
    res.sources = [Source("http://k", "K", "t", "2026-10-05", True)]
    res.chunks = [Chunk(0, 0, "CATL liefert an BMW. BMW kooperiert mit Tesla.", _vec(5), True)]
    res.entities = [Entity("catl", "CATL", "unternehmen", ["CATL"]), Entity("bmw", "BMW", "unternehmen", ["BMW"]),
                    Entity("tesla", "Tesla", "unternehmen", ["Tesla"]), Entity("audi", "Audi", "marke", ["Audi"])]
    res.relations = [
        Relation("catl", "liefert_an", "bmw", "aktuell", "belegt", [Evidence("CATL liefert an BMW.", 0, "http://k", "belegt")]),
        Relation("tesla", "kooperiert_mit", "bmw", "aktuell", "belegt_unscharf",
                 [Evidence("BMW kooperiert mit Tesla.", 0, "http://k", "belegt_unscharf")]),
    ]
    res.stats = {"cost_usd": 0.0, "tokens": {}, "runtime_s": 0.1, "n_sources_ok": 1}
    inv = db.create_investigation("Kette?", 1)
    db.save_result(inv, res)
    return inv


def test_path_endpoint(client):
    inv = _chain_inv()
    d = client.get(f"/api/investigations/{inv}").json()
    ids = {e["name"]: e["id"] for e in d["entities"]}
    rid = {(r["subject_name"], r["object_name"]): r["id"] for r in d["relations"]}
    r = client.get(f"/api/investigations/{inv}/path", params={"a": ids["CATL"], "b": ids["Tesla"]})
    assert r.status_code == 200
    paths = r.json()["paths"]
    assert len(paths) == 1 and len(paths[0]) == 2
    s1, s2 = paths[0]
    assert s1 == {"relation_id": rid[("CATL", "BMW")], "from_id": ids["CATL"], "to_id": ids["BMW"],
                  "predicate": "liefert_an", "status": "belegt", "direction": "vorwaerts"}
    assert (s2["from_id"], s2["to_id"], s2["direction"], s2["status"]) == (
        ids["BMW"], ids["Tesla"], "rueckwaerts", "belegt_unscharf")
    # Rückrichtung läuft von b nach a
    back = client.get(f"/api/investigations/{inv}/path", params={"a": ids["Tesla"], "b": ids["CATL"]}).json()["paths"]
    assert back[0][0]["from_id"] == ids["Tesla"] and back[0][0]["direction"] == "vorwaerts"
    # kein Pfad, verworfene Kante, Fehlerfälle
    assert client.get(f"/api/investigations/{inv}/path", params={"a": ids["CATL"], "b": ids["Audi"]}).json() == {"paths": []}
    client.post(f"/api/relations/{rid[('CATL', 'BMW')]}/decision", json={"decision": "verworfen"})
    assert client.get(f"/api/investigations/{inv}/path", params={"a": ids["CATL"], "b": ids["Tesla"]}).json() == {"paths": []}
    assert client.get(f"/api/investigations/{inv}/path", params={"a": 1, "b": 1}).status_code == 400
    assert client.get(f"/api/investigations/{inv}/path", params={"a": ids["CATL"], "b": 99999}).status_code == 404
    assert client.get("/api/investigations/9999/path", params={"a": 1, "b": 2}).status_code == 404
    assert client.get(f"/api/investigations/{inv}/path").status_code == 422


def test_answer_with_paths(client, monkeypatch):
    import numpy as np
    from app import answer, llm
    from app.config import Settings
    inv = _chain_inv()
    seen = {}

    def fake_embed(tracker, model, texts, purpose):
        tracker.add(llm.LLMCall(purpose, model, cost_usd=0.0))
        return np.ones((len(texts), 8), dtype=np.float32) / np.sqrt(8)

    def fake_text(tracker, model, system, user, effort, purpose):
        seen["system"], seen["user"] = system, user
        call = llm.LLMCall(purpose, model, 10, 0, 5, 0.0001, 0.1)
        tracker.add(call)
        return "Kurzantwort: CATL → BMW → Tesla", call
    monkeypatch.setattr(answer.llm, "embed", fake_embed)
    monkeypatch.setattr(answer.llm, "text", fake_text)
    out = answer.answer_question(inv, "Gibt es eine Verbindung zwischen CATL und Tesla?", "graph", Settings())
    assert out["prompt_version"] == "V5" and "Pfade" in seen["system"]
    assert len(out["paths"]) == 1 and len(out["paths"][0]) == 2
    assert "Pfad 1: CATL liefert an BMW; BMW kooperiert mit Tesla" in seen["user"]
    q = db.load_investigation(inv)["questions"][0]
    assert q["paths"] == out["paths"] and q["context_ids"][0].startswith("K")
