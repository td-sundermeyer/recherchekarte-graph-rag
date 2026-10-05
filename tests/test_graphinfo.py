"""R1 Mindestähnlichkeit, R2 Relevanz, R3 Vorschlagsfragen, R4 Kurzbeschreibung (alles ohne API)."""
import json

import numpy as np
import pytest

from app import db, graphinfo, llm, pipeline
from app.config import Settings
from app.extract import ChunkExtraction, ExtractedRelation
from app.fetch import Source
from tests.test_api import client  # noqa: F401  (Fixture)
from tests.test_db import _vec, make_result


# ---- R1 ----

def _run_prefilter(monkeypatch, settings):
    long = " Sonst nichts Besonderes hier im Text."
    src = [Source("http://a", "A", "passt CATL liefert Zellen an Tesla." + long, "t", True),
           Source("http://b", "B", "Kochrezept fuer Nudeln mit Tomaten." + long, "t", True)]
    monkeypatch.setattr(pipeline, "fetch_all", lambda urls, s: src)

    def fake_embed(tr, m, texts, p, timeout=None):
        return np.array([[1.0, 0.0] if (i == 0 or "passt" in t) else [0.0, 1.0] for i, t in enumerate(texts)],
                        dtype=np.float32)
    monkeypatch.setattr(pipeline.llm, "embed", fake_embed)
    seen = []

    def fake_extract(tracker, s, q, source, chunk):
        seen.append(source.url)
        return ChunkExtraction(entities=[], relations=[
            ExtractedRelation("CATL", "liefert_an", "Tesla", "CATL liefert Zellen an Tesla", "aktuell", "belegt")])
    monkeypatch.setattr(pipeline, "extract_chunk", fake_extract)
    res = pipeline.run_investigation("Wer liefert an Tesla?", n_sources=2, urls=["http://a", "http://b"],
                                     settings=settings)
    return res, seen


def test_prefilter_min_sim_skips_irrelevant_source(monkeypatch):
    res, seen = _run_prefilter(monkeypatch, Settings(prefilter_min_sim=0.35))
    assert seen == ["http://a"]
    assert "1 Quellen ohne Bezug zur Frage übersprungen" in res.notes


def test_prefilter_min_sim_zero_keeps_all(monkeypatch):
    res, seen = _run_prefilter(monkeypatch, Settings(prefilter_min_sim=0.0))
    assert sorted(seen) == ["http://a", "http://b"]
    assert not any("ohne Bezug" in n for n in res.notes)


def test_min_sim_env(monkeypatch):
    monkeypatch.setenv("PREFILTER_MIN_SIM", "0.5")
    assert Settings.from_env().prefilter_min_sim == 0.5
    monkeypatch.delenv("PREFILTER_MIN_SIM")
    assert Settings.from_env().prefilter_min_sim == 0.35


# ---- R2 ----

@pytest.fixture
def dbp(tmp_path, monkeypatch):
    monkeypatch.setenv("DB_PATH", str(tmp_path / "r.db"))
    db._EMBED_FAIL.clear()
    db.init_db()
    return str(tmp_path / "r.db")


def test_relevance_with_fake_embeddings(dbp, monkeypatch):
    inv = db.create_investigation("Wer liefert an wen?", 3, dbp)
    db.save_result(inv, make_result(), dbp)
    db.create_step(inv, "Was macht BMW?", "extend", dbp)
    calls = []

    def fake_embed(tracker, model, texts, purpose, timeout=None):
        calls.append((purpose, list(texts)))
        tracker.add(llm.LLMCall(purpose, model, cost_usd=0.0001))
        # "liefert" zeigt auf Abschnitt 0 (CATL liefert an BMW), die zweite Frage woandershin
        return np.stack([_vec(1) if "liefert" in t else _vec(99) for t in texts])
    monkeypatch.setattr(llm, "embed", fake_embed)
    d = db.load_investigation(inv, dbp)
    assert len(calls) == 1 and len(calls[0][1]) == 2  # je Schritt ein Vektor, ein Aufruf
    rel = {(r["subject_name"], r["object_name"]): r["relevance"] for r in d["relations"]}
    assert rel[("CATL", "BMW")] == pytest.approx(1.0, abs=1e-3)
    assert 0.0 <= rel[("LG", "Tesla")] < 0.99
    ent = {e["name"]: e for e in d["entities"]}
    assert ent["BMW"]["in_question"] is True and ent["CATL"]["in_question"] is False
    assert ent["CATL"]["relevance"] == pytest.approx(1.0, abs=1e-3)
    assert ent["BMW"]["relevance"] == 1.0  # gedeckelt
    assert ent["LG"]["relevance"] == pytest.approx(rel[("LG", "Tesla")])
    # gespeichert: zweiter Aufruf ohne neuen API-Aufruf
    d2 = db.load_investigation(inv, dbp)
    assert len(calls) == 1 and d2["relations"][0]["relevance"] == d["relations"][0]["relevance"]
    assert any(r["purpose"] == "question_embed" for r in db.costs_breakdown(dbp))
    assert all("question_embedding" not in s for s in d["steps"])  # kein BLOB in der JSON-Antwort


def test_relevance_null_without_key(dbp):
    inv = db.create_investigation("Frage", 3, dbp)
    db.save_result(inv, make_result(), dbp)
    d = db.load_investigation(inv, dbp)  # conftest sperrt get_client, der Fehler wird geschluckt
    assert all(r["relevance"] is None for r in d["relations"])
    assert all(e["relevance"] is None for e in d["entities"])
    assert all("in_question" in e and "summary" in e for e in d["entities"])


def test_relevance_bonus_and_export_roundtrip(dbp, monkeypatch):
    inv = db.create_investigation("Was macht BMW?", 3, dbp)
    db.save_result(inv, make_result(), dbp)
    monkeypatch.setattr(llm, "embed", lambda tr, m, texts, p, timeout=None: np.stack([_vec(7) for _ in texts]))
    d = db.load_investigation(inv, dbp)
    bmw = next(e for e in d["entities"] if e["name"] == "BMW")
    rel = next(r for r in d["relations"] if r["object_name"] == "BMW")["relevance"]
    assert bmw["relevance"] == pytest.approx(min(1.0, rel + 0.3), abs=1e-3)
    exp = db.export_investigation(inv, dbp)  # darf kein BLOB enthalten
    json.dumps(exp)
    new = db.import_investigation(exp, dbp)
    assert db.load_investigation(new, dbp, with_relevance=False)["entities"]


# ---- R4 ----

def _e(i, name, typ="unternehmen", iq=False):
    return {"id": i, "name": name, "type": typ, "in_question": iq, "aliases": []}


def _r(i, s, p, o, status="belegt", zeit="aktuell", dec=None):
    return {"id": i, "subject_id": s, "predicate": p, "object_id": o, "status": status, "zeitbezug": zeit,
            "user_decision": dec}


def test_summary_directions():
    ents = [_e(1, "A"), _e(2, "B"), _e(3, "C"), _e(4, "D"), _e(5, "E"), _e(6, "F"), _e(7, "G")]
    rels = [_r(1, 1, "liefert_an", 2), _r(2, 3, "liefert_an", 1), _r(3, 1, "besitzt_beteiligung", 4),
            _r(4, 5, "besitzt_beteiligung", 1), _r(5, 1, "gehoert_zu", 6), _r(6, 7, "gehoert_zu", 1),
            _r(7, 1, "kooperiert_mit", 2, "belegt_unscharf"), _r(8, 1, "konkurriert_mit", 3),
            _r(9, 1, "nutzt_technologie", 4), _r(10, 1, "produziert", 5), _r(11, 1, "liefert_an", 6, dec="verworfen")]
    summ = graphinfo.entity_summaries(ents, rels)
    s = summ[1]

    def ids(k):
        return [x["id"] for x in s[k]]
    assert ids("liefert_an") == [2] and ids("bezieht_von") == [3]  # Verworfene (6) fehlt
    assert ids("beteiligt_an") == [4] and ids("beteiligte") == [5]
    assert ids("gehoert_zu") == [6] and ids("toechter") == [7]
    assert ids("kooperiert_mit") == [2] and s["kooperiert_mit"][0]["status"] == "belegt_unscharf"
    assert ids("konkurrenten") == [3] and ids("nutzt") == [4] and ids("sonstiges") == [5]
    assert set(s) == set(graphinfo.SUMMARY_KEYS)
    assert summ[2]["bezieht_von"] == [{"id": 1, "name": "A", "status": "belegt"}]
    assert summ[2]["kooperiert_mit"][0]["id"] == 1


# ---- R3 ----

def _graph():
    ents = [_e(1, "CATL", iq=True), _e(2, "BMW", iq=True), _e(3, "Tesla"), _e(4, "LG"), _e(5, "Audi"),
            _e(6, "Zell GmbH", "organisation"), _e(7, "Mutter AG")]
    rels = [_r(1, 1, "liefert_an", 2), _r(2, 1, "liefert_an", 3), _r(3, 4, "liefert_an", 3),
            _r(4, 4, "liefert_an", 5), _r(5, 4, "liefert_an", 2, zeit="historisch"),
            _r(6, 7, "besitzt_beteiligung", 1), _r(7, 7, "besitzt_beteiligung", 4),
            _r(8, 4, "liefert_an", 6, "unbelegt")]
    return ents, rels


def test_suggestions_kinds_and_texts():
    ents, rels = _graph()
    out = graphinfo.suggestions(ents, rels)
    assert len(out) <= 6 and all(set(s) == {"text", "kind"} for s in out)
    assert {"path", "neighbors", "compare", "time"} <= {s["kind"] for s in out}
    texts = [s["text"] for s in out]
    assert "Wen beliefert LG?" in texts
    assert "An wem ist Mutter AG beteiligt?" in [x["text"] for x in graphinfo.suggestions(ents, rels, limit=10)]
    assert "Welche Zulieferer teilen sich BMW und Tesla?" in texts
    assert "Welche Beziehungen von BMW sind historisch, welche aktuell?" in texts
    path = [t for s, t in ((s, s["text"]) for s in out) if s["kind"] == "path"]
    assert path and all(t.startswith("Wie hängen ") and t.endswith(" zusammen?") for t in path)
    assert graphinfo.suggestions(ents, rels) == out  # deterministisch


def test_suggestions_path_needs_no_direct_edge_and_ignores_discarded():
    ents = [_e(1, "A", iq=True), _e(2, "B", iq=True), _e(3, "C"), _e(4, "D"), _e(5, "E")]
    rels = [_r(1, 1, "liefert_an", 2), _r(2, 2, "liefert_an", 3), _r(3, 1, "liefert_an", 3, dec="verworfen"),
            _r(4, 3, "liefert_an", 4), _r(5, 4, "liefert_an", 5)]
    paths = [s["text"] for s in graphinfo.suggestions(ents, rels) if s["kind"] == "path"]
    assert "Wie hängen A und B zusammen?" not in paths  # direkte Kante
    assert "Wie hängen A und C zusammen?" in paths  # nur über B, die verworfene Kante zählt nicht
    assert "Wie hängen A und E zusammen?" not in paths  # Pfad länger als 3
    assert graphinfo.suggestions(ents, [_r(1, 1, "liefert_an", 2, dec="verworfen")]) == []
    assert graphinfo.suggestions([], []) == []


def test_suggestions_endpoint(client):  # noqa: F811
    r = client.get(f"/api/investigations/{client.inv}/suggestions")
    assert r.status_code == 200
    body = r.json()
    assert list(body) == ["suggestions"] and isinstance(body["suggestions"], list)
    assert client.get("/api/investigations/9999/suggestions").status_code == 404
    d = client.get(f"/api/investigations/{client.inv}").json()
    assert "relevance" in d["relations"][0] and "summary" in d["entities"][0] and "in_question" in d["entities"][0]
