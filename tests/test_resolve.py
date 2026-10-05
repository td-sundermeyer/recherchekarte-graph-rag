import json
import sqlite3

import numpy as np
import pytest

from app import db, llm, resolve
from app.fetch import Source
from app.pipeline import Chunk, Entity, Evidence, InvestigationResult, Relation


def _vec(seed, dim=4):
    v = np.random.default_rng(seed).normal(size=dim).astype(np.float32)
    return v / np.linalg.norm(v)


def vw_result():
    """Karte mit Inseln: VW unter vier Namen, BMW unter zwei, dazu Zulieferer."""
    res = InvestigationResult(question="Wer liefert an wen?")
    res.sources = [Source("http://a", "A", "ta", "2026-10-05", True), Source("http://b", "B", "tb", "2026-10-05", True)]
    res.chunks = [Chunk(0, 0, "CATL liefert an Volkswagen.", _vec(1), True),
                  Chunk(0, 1, "CATL beliefert VW.", _vec(2), True),
                  Chunk(1, 0, "Audi gehört zum Volkswagen-Konzern.", _vec(3), True),
                  Chunk(1, 1, "LG liefert an BMW.", _vec(4), True)]
    res.entities = [
        Entity("volkswagen aktiengesellschaft", "Volkswagen Aktiengesellschaft", "unternehmen",
               ["Volkswagen Aktiengesellschaft"]),
        Entity("volkswagen", "Volkswagen", "marke", ["Volkswagen"]),
        Entity("volkswagen konzern", "Volkswagen-Konzern", "organisation", ["Volkswagen-Konzern"]),
        Entity("vw", "VW", "organisation", ["VW"]),
        Entity("catl", "CATL", "unternehmen", ["CATL"]),
        Entity("audi", "Audi", "marke", ["Audi"]),
        Entity("bmw", "BMW", "marke", ["BMW"]),
        Entity("bayerische motoren werke aktiengesellschaft", "Bayerische Motoren Werke Aktiengesellschaft (BMW)",
               "unternehmen", ["Bayerische Motoren Werke Aktiengesellschaft (BMW)"]),
        Entity("lg", "LG", "unternehmen", ["LG"]),
    ]
    res.relations = [
        Relation("catl", "liefert_an", "volkswagen aktiengesellschaft", "historisch", "belegt_unscharf",
                 [Evidence("CATL liefert an Volkswagen.", 0, "http://a", "belegt_unscharf")]),
        Relation("catl", "liefert_an", "volkswagen", "aktuell", "belegt",
                 [Evidence("CATL liefert an Volkswagen.", 0, "http://a", "belegt"),
                  Evidence("CATL beliefert VW.", 1, "http://a", "belegt")]),
        Relation("volkswagen konzern", "gehoert_zu", "volkswagen", "unklar", "belegt",
                 [Evidence("Audi gehört zum Volkswagen-Konzern.", 2, "http://b", "belegt")]),
        Relation("audi", "gehoert_zu", "volkswagen konzern", "unklar", "belegt",
                 [Evidence("Audi gehört zum Volkswagen-Konzern.", 2, "http://b", "belegt")]),
        Relation("lg", "liefert_an", "bayerische motoren werke aktiengesellschaft", "aktuell", "belegt",
                 [Evidence("LG liefert an BMW.", 3, "http://b", "belegt")]),
        Relation("vw", "kooperiert_mit", "bmw", "unklar", "belegt_unscharf",
                 [Evidence("CATL beliefert VW.", 1, "http://a", "belegt_unscharf")]),
    ]
    res.calls = []
    res.stats = {"cost_usd": 0.01, "tokens": {"input": 10, "output": 5}, "runtime_s": 1.0, "prompt_version": "V3",
                 "n_sources_ok": 2}
    return res


@pytest.fixture
def dbp(tmp_path):
    p = str(tmp_path / "t.db")
    db.init_db(p)
    return p


def _names(d):
    return {e["id"]: e["name"] for e in d["entities"]}


def _fake_llm(monkeypatch, groups, cost=0.001):
    seen = {}

    def structured(tracker, model, system, user, schema, schema_name, effort, purpose):
        seen["user"] = user
        call = llm.LLMCall(purpose, model, input_tokens=100, output_tokens=20, cost_usd=cost)
        tracker.add(call)
        return {"groups": groups}, call
    monkeypatch.setattr(resolve.llm, "structured", structured)
    return seen


def test_deterministic_merge_vw_and_bmw(dbp):
    inv = db.create_investigation("F", 2, dbp)
    db.save_result(inv, vw_result(), dbp)
    rid_conf = db.load_investigation(inv, dbp)["relations"][0]["id"]
    db.set_decision(rid_conf, "bestaetigt", dbp)  # Entscheidung an einer der beiden Duplikat-Relationen
    r = resolve.resolve_investigation(inv, use_llm=False, db_path=dbp)
    d = db.load_investigation(inv, dbp)
    names = sorted(e["name"] for e in d["entities"])
    # VW-Familie ohne "VW" ist ein Knoten, BMW (Klammer-Abkürzung) ebenso, VW bleibt ohne LLM getrennt
    assert names == ["Audi", "BMW", "CATL", "LG", "VW", "Volkswagen"]
    assert r["entities_before"] == 9 and r["entities_after"] == 6 and r["merges"] == 3
    vwg = next(e for e in d["entities"] if e["name"] == "Volkswagen")
    assert vwg["type"] == "unternehmen" and vwg["key"] == "volkswagen"
    assert {"Volkswagen Aktiengesellschaft", "Volkswagen-Konzern"} <= set(vwg["aliases"])
    # Selbstschleife (Konzern gehoert_zu Volkswagen) entfernt, Duplikat catl->vw zusammengeführt
    assert r["self_loops_removed"] == 1 and r["duplicate_relations_merged"] == 1
    by = {(x["subject_name"], x["predicate"], x["object_name"]): x for x in d["relations"]}
    assert len(d["relations"]) == 4
    catl = by[("CATL", "liefert_an", "Volkswagen")]
    assert catl["status"] == "belegt" and catl["zeitbezug"] == "aktuell"
    assert len(catl["evidences"]) == 2  # gleiche Stelle nur einmal, mit dem besseren Status
    assert {e["gate_status"] for e in catl["evidences"]} == {"belegt"}
    assert catl["user_decision"] == "bestaetigt"
    assert ("Audi", "gehoert_zu", "Volkswagen") in by
    bmw = next(e for e in d["entities"] if e["name"] == "BMW")
    assert by[("LG", "liefert_an", "BMW")]["object_id"] == bmw["id"]
    assert d["investigation"]["entities_resolved"] == 1


def test_stats_and_components(dbp):
    inv = db.create_investigation("F", 2, dbp)
    db.save_result(inv, vw_result(), dbp)
    before = db.load_investigation(inv, dbp)["investigation"]["stats"]
    # vorher: Inseln (CATL-VWAG, CATL-VW..., Audi-Konzern, LG-BMW, VW-BMW)
    assert before["n_entities"] == 9 and before["n_components"] == 3
    resolve.resolve_investigation(inv, use_llm=False, db_path=dbp)
    st = db.load_investigation(inv, dbp)["investigation"]["stats"]
    assert st["n_entities"] == 6 and st["n_relations"] == 4
    assert st["n_belegt"] == 4 and st["n_unscharf"] == 1  # Belegzahlen aus Evidenzen
    # Komponenten: {CATL, Audi, Volkswagen} und {LG, BMW, VW}
    assert st["n_components"] == 2 and st["largest_component_share"] == 0.5
    assert st["prompt_version"] == "V3" and st["runtime_s"] == 1.0 and "notes" in st


def test_llm_merge_adds_cost_and_ignores_invented_names(dbp, monkeypatch):
    inv = db.create_investigation("F", 2, dbp)
    db.save_result(inv, vw_result(), dbp)
    c0 = db.load_investigation(inv, dbp)["investigation"]["cost_usd"]
    seen = _fake_llm(monkeypatch, [
        {"canonical": "Volkswagen", "members": ["Volkswagen", "VW"]},
        {"canonical": "X", "members": ["Erfunden", "Audi"]},  # nur ein gültiger Name: verworfen
    ])
    r = resolve.resolve_investigation(inv, use_llm=True, db_path=dbp)
    d = db.load_investigation(inv, dbp)
    assert sorted(e["name"] for e in d["entities"]) == ["Audi", "BMW", "CATL", "LG", "Volkswagen"]
    assert "- Audi | marke" in seen["user"]
    assert r["llm_used"] and r["llm_ok"] and r["cost_usd"] == pytest.approx(0.001)
    inv_d = d["investigation"]
    assert inv_d["cost_usd"] == pytest.approx(c0 + 0.001)
    assert inv_d["stats"]["cost_usd"] == pytest.approx(0.011)
    assert inv_d["entities_resolved"] == 1
    # VW und BMW hängen jetzt an einem Zusammenhang: eine große Komponente
    assert inv_d["stats"]["n_components"] == 1 and inv_d["stats"]["largest_component_share"] == 1.0
    assert db.total_cost_usd(dbp) == pytest.approx(0.001)  # Aufruf wurde protokolliert (nur der Resolve-Aufruf)


def test_llm_failure_keeps_deterministic_and_flag_zero(dbp, monkeypatch):
    inv = db.create_investigation("F", 2, dbp)
    db.save_result(inv, vw_result(), dbp)

    def structured(tracker, model, system, user, schema, schema_name, effort, purpose):
        call = llm.LLMCall(purpose, model, ok=False, error="Netz")
        tracker.add(call)
        return None, call
    monkeypatch.setattr(resolve.llm, "structured", structured)
    r = resolve.resolve_investigation(inv, use_llm=True, db_path=dbp)
    d = db.load_investigation(inv, dbp)
    assert r["entities_after"] == 6 and not r["llm_ok"]
    assert d["investigation"]["entities_resolved"] == 0  # Serverstart versucht es später erneut
    assert resolve.unresolved_ids(dbp) == [inv]


def test_resolve_is_idempotent(dbp):
    inv = db.create_investigation("F", 2, dbp)
    db.save_result(inv, vw_result(), dbp)
    resolve.resolve_investigation(inv, use_llm=False, db_path=dbp)
    a = db.load_investigation(inv, dbp)
    r = resolve.resolve_investigation(inv, use_llm=False, db_path=dbp)
    b = db.load_investigation(inv, dbp)
    assert r["merges"] == 0 and len(a["relations"]) == len(b["relations"])
    assert _names(a) == _names(b)


def test_parent_child_not_merged_deterministically(dbp):
    res = InvestigationResult(question="F")
    res.sources = [Source("http://a", "A", "t", "x", True)]
    res.chunks = [Chunk(0, 0, "text", _vec(1), True)]
    res.entities = [Entity("sony", "Sony", "unternehmen", ["Sony"]),
                    Entity("sony semiconductor solutions", "Sony Semiconductor Solutions", "unternehmen", []),
                    Entity("audi", "Audi", "marke", []), Entity("volkswagen", "Volkswagen", "unternehmen", []),
                    Entity("foo", "Foo Corp (ABC)", "unternehmen", []), Entity("bar", "Bar Ltd (ABC)", "unternehmen", [])]
    res.relations = []
    inv = db.create_investigation("F", 1, dbp)
    db.save_result(inv, res, dbp)
    r = resolve.resolve_investigation(inv, use_llm=False, db_path=dbp)
    assert r["merges"] == 0


def test_export_import_after_resolve(dbp):
    inv = db.create_investigation("F", 2, dbp)
    db.save_result(inv, vw_result(), dbp)
    resolve.resolve_investigation(inv, use_llm=False, db_path=dbp)
    a = db.load_investigation(inv, dbp)
    cid = a["relations"][0]["evidences"][0]["chunk_id"]
    db.save_question(inv, "F?", "graph", "A", [f"K{a['relations'][0]['id']}", f"A{cid}"], "m", 1, 1, 0.0, 0.1, dbp,
                     paths=[[a["relations"][0]["id"], a["relations"][1]["id"]]])
    data = json.loads(json.dumps(db.export_investigation(inv, dbp)))
    new = db.import_investigation(data, dbp)
    b = db.load_investigation(new, dbp)
    assert sorted(e["name"] for e in a["entities"]) == sorted(e["name"] for e in b["entities"])
    assert len(a["relations"]) == len(b["relations"])
    assert [len(r["evidences"]) for r in a["relations"]] == [len(r["evidences"]) for r in b["relations"]]
    assert b["investigation"]["entities_resolved"] == 1
    assert b["investigation"]["stats"]["n_components"] == a["investigation"]["stats"]["n_components"]
    assert len(b["steps"]) == 1 and b["steps"][0]["kind"] == "start"
    assert {e["step_id"] for e in b["entities"]} == {b["steps"][0]["id"]}
    assert b["questions"][0]["paths"] == [[b["relations"][0]["id"], b["relations"][1]["id"]]]
    # ältere Exporte ohne steps und step_id bleiben importierbar
    old = json.loads(json.dumps(data))
    old.pop("steps")
    for e in old["entities"]:
        e.pop("step_id")
    for r in old["relations"]:
        r.pop("step_id")
    for q in old["questions"]:
        q.pop("paths_json")
    old["investigation"].pop("entities_resolved")
    old2 = db.import_investigation(old, dbp)
    c = db.load_investigation(old2, dbp)
    assert len(c["steps"]) == 1 and c["steps"][0]["question"] == "F"
    assert c["investigation"]["entities_resolved"] in (0, None)


def test_graph_metrics_pure():
    rels = [
        {"subject_id": 1, "object_id": 2, "status": "belegt", "user_decision": None},
        {"subject_id": 2, "object_id": 3, "status": "belegt_unscharf", "user_decision": None},
        {"subject_id": 4, "object_id": 5, "status": "belegt", "user_decision": None},
        {"subject_id": 3, "object_id": 4, "status": "unbelegt", "user_decision": None},
        {"subject_id": 5, "object_id": 6, "status": "belegt", "user_decision": "verworfen"},
    ]
    m = db.graph_metrics(rels)
    assert m["n_components"] == 2 and m["n_connected_entities"] == 5
    assert m["largest_component_share"] == pytest.approx(0.6)
    assert db.graph_metrics([])["largest_component_share"] is None


def test_migration_old_database(tmp_path):
    p = str(tmp_path / "old.db")
    con = sqlite3.connect(p)
    con.executescript("""
    CREATE TABLE investigations(id INTEGER PRIMARY KEY, question TEXT NOT NULL, n_sources INTEGER, status TEXT NOT NULL,
      step TEXT, created_at TEXT, finished_at TEXT, cost_usd REAL, tokens_in INTEGER, tokens_out INTEGER,
      runtime_s REAL, prompt_version TEXT, error TEXT, stats_json TEXT);
    CREATE TABLE entities(id INTEGER PRIMARY KEY, investigation_id INTEGER NOT NULL, key TEXT NOT NULL, name TEXT,
      type TEXT, UNIQUE(investigation_id, key));
    CREATE TABLE relations(id INTEGER PRIMARY KEY, investigation_id INTEGER NOT NULL, subject_id INTEGER NOT NULL,
      predicate TEXT, object_id INTEGER NOT NULL, zeitbezug TEXT, status TEXT, user_decision TEXT NULL);
    CREATE TABLE questions(id INTEGER PRIMARY KEY, investigation_id INTEGER NOT NULL, question TEXT, mode TEXT,
      answer TEXT, context_ids TEXT, model TEXT, tokens_in INTEGER, tokens_out INTEGER, cost_usd REAL, latency_s REAL,
      created_at TEXT);
    INSERT INTO investigations(id,question,status,created_at,cost_usd,stats_json)
      VALUES(1,'Alte Frage','fertig','2026-10-01T10:00:00+00:00',0.01,'{"n_sources_ok": 7}');
    INSERT INTO entities(investigation_id,key,name,type) VALUES(1,'a','A','unternehmen');
    """)
    con.commit()
    con.close()
    db.init_db(p)
    d = db.load_investigation(1, p)
    assert d["investigation"]["entities_resolved"] == 0
    assert len(d["steps"]) == 1 and d["steps"][0]["question"] == "Alte Frage" and d["steps"][0]["n_sources_ok"] == 7
    assert d["steps"][0]["kind"] == "start" and d["entities"][0]["step_id"] is None
    db.init_db(p)  # zweiter Lauf ändert nichts
    assert len(db.load_investigation(1, p)["steps"]) == 1


# ---- 2026-10-06: R-V3 ----

def _plain_result(names_types):
    res = InvestigationResult(question="F")
    res.sources = [Source("http://a", "A", "t", "x", True)]
    res.chunks = [Chunk(0, 0, "text", _vec(1), True)]
    res.entities = [Entity(n.lower(), n, t, [n]) for n, t in names_types]
    res.relations = []
    return res


def test_descriptor_rule_merges_sites_and_subsidiary_but_not_plants_of_a_company(dbp):
    res = _plain_result([
        ("PowerCo SE", "organisation"), ("PowerCo battery subsidiary", "organisation"),
        ("PowerCo Salzgitter", "organisation"),  # Werk mit Ort: bleibt getrennt
        ("Valencia", "organisation"), ("Valencia plant", "organisation"), ("Valencia (Spain) joint venture", "organisation"),
        ("LG", "unternehmen"), ("LG Energy Solution", "unternehmen"),  # Basis unter 5 Zeichen
        ("Tesla", "unternehmen"), ("Tesla battery", "produkt"),  # anderer Typ
        ("Gotion", "unternehmen"), ("Gotion Power Morocco", "unternehmen"),  # Ort und Firmenwort, keine Beschreibung
    ])
    inv = db.create_investigation("F", 1, dbp)
    db.save_result(inv, res, dbp)
    r = resolve.resolve_investigation(inv, use_llm=False, db_path=dbp)
    names = sorted(e["name"] for e in db.load_investigation(inv, dbp)["entities"])
    assert r["merges"] == 3
    assert names == sorted(["PowerCo SE", "PowerCo Salzgitter", "Valencia", "LG", "LG Energy Solution", "Tesla",
                            "Tesla battery", "Gotion", "Gotion Power Morocco"])


def test_guard_rejects_sibling_companies_and_ambiguous_bare_name():
    u = ["LG", "LG Chem", "LG Energy Solution", "Mercedes", "Mercedes-Benz", "Gotion", "Gotion High-Tech"]
    assert resolve.guard_llm_group(["LG", "LG Chem", "LG Energy Solution"], u) is None
    assert resolve.guard_llm_group(["LG", "LG Energy Solution"], u) is None  # LG ist mehrdeutig, bleibt allein
    assert resolve.guard_llm_group(["LG Chem", "LG Energy Solution"], u) is None
    assert resolve.guard_llm_group(["Mercedes", "Mercedes-Benz"], u) == ["Mercedes", "Mercedes-Benz"]
    assert resolve.guard_llm_group(["Gotion", "Gotion High-Tech"], u) == ["Gotion", "Gotion High-Tech"]
    # Werk = Firma plus Ort, der selbst Entität ist: raus aus der Gruppe
    u2 = ["PowerCo SE", "PowerCo Salzgitter", "Salzgitter", "PowerCo", "Sunwoda", "Sunwoda Electronic"]
    assert resolve.guard_llm_group(["PowerCo", "PowerCo SE", "PowerCo Salzgitter"], u2) == ["PowerCo", "PowerCo SE"]
    assert resolve.guard_llm_group(["Sunwoda", "Sunwoda Electronic"], u2) == ["Sunwoda", "Sunwoda Electronic"]
    # ohne andere LG-Firmen ist "LG" eindeutig
    assert resolve.guard_llm_group(["LG", "LG Energy Solution"], ["LG", "LG Energy Solution"]) == ["LG", "LG Energy Solution"]


def test_llm_group_with_sibling_companies_is_dropped(dbp, monkeypatch):
    res = _plain_result([("LG", "unternehmen"), ("LG Chem", "unternehmen"), ("LG Energy Solution", "unternehmen"),
                         ("Audi", "marke")])
    inv = db.create_investigation("F", 1, dbp)
    db.save_result(inv, res, dbp)
    _fake_llm(monkeypatch, [{"canonical": "LG Energy Solution", "members": ["LG", "LG Chem", "LG Energy Solution"]}])
    r = resolve.resolve_investigation(inv, use_llm=True, db_path=dbp)
    assert r["merges"] == 0
