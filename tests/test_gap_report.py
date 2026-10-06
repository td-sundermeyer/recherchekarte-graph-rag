"""Lückenprüfung (reine Auswahl), Bericht, Worker-Einstellung, Quellenzähler."""
import numpy as np
import pytest

from app import db, llm, pipeline
from app.config import Settings
from app.extract import ChunkExtraction, ExtractedRelation
from app.fetch import Source
from app.gap import select_gap_chunks
from tests.test_api import client  # noqa: F401  (Fixture)


def _rel(s, o, status="belegt"):
    return ExtractedRelation(s, "liefert_an", o, f"{s} liefert an {o}", "aktuell", status)


def _ce(*rels):
    return ChunkExtraction(entities=[], relations=list(rels))


Q = "Welche Zellhersteller beliefern Tesla und GM?"


def test_gap_selects_chunk_with_missing_pair():
    texts = {0: "CATL liefert Zellen an Tesla und GM.", 1: "Nichts Relevantes."}
    ex = {0: _ce(_rel("CATL", "Tesla")), 1: _ce()}
    sel = select_gap_chunks(Q, texts, ex)
    # Fokus: Tesla, GM (Frage) und CATL (Grad). Fehlend im Abschnitt 0: CATL-GM, Tesla-GM
    assert [gi for gi, _ in sel] == [0]
    assert {"CATL", "GM", "Tesla"} <= set(sel[0][1])


def test_gap_none_when_all_pairs_have_relation():
    texts = {0: "CATL liefert an Tesla."}
    ex = {0: _ce(_rel("CATL", "Tesla"))}
    assert select_gap_chunks(Q, texts, ex) == []


def test_gap_needs_two_focus_entities_and_ignores_unfocused():
    texts = {0: "Tesla kauft Zellen.", 1: "Foo liefert an Bar und Baz."}
    ex = {0: _ce(), 1: _ce(_rel("Foo", "Bar"))}
    assert select_gap_chunks(Q, texts, ex) == []  # Chunk 0 nur eine Fokus-Entität


def test_gap_top10_by_degree_counts_as_focus():
    # Hub hat 3 Nachbarn und gehört zu den Top 10, obwohl nicht in der Frage
    ex = {0: _ce(_rel("Hub", "A"), _rel("Hub", "B"), _rel("Hub", "C")),
          1: _ce()}
    texts = {0: "Hub liefert an A, B und C.", 1: "Hub und A werden erwähnt."}
    sel = select_gap_chunks("Frage ohne Namen?", texts, ex, top_n=2)
    assert [gi for gi, _ in sel] == [1]


def test_gap_ranking_and_limit():
    ex, texts = {}, {}
    for gi in range(10):
        n = 2 + (gi % 3)
        names = ["Tesla", "GM", "BMW", "Audi"][:n]
        texts[gi] = " und ".join(names) + " im Text."
        ex[gi] = _ce()
    q = "Tesla GM BMW Audi?"
    ex[0] = _ce(_rel("Tesla", "Zulieferer"), _rel("Audi", "Zulieferer"))  # Tesla und Audi sind bekannte Entitäten
    sel = select_gap_chunks(q, texts, ex, max_chunks=6)
    assert len(sel) == 6
    counts = [len(n) for _, n in sel]
    assert counts == sorted(counts, reverse=True)
    assert sel[0][0] == 2 and set(sel[0][1]) == {"Tesla", "GM", "BMW", "Audi"}


def test_gap_unbelegt_edges_do_not_count_for_degree():
    ex = {0: _ce(_rel("Hub", "A", "unbelegt"), _rel("Hub", "B", "unbelegt")), 1: _ce()}
    texts = {0: "Hub A B", 1: "Hub und A"}
    assert select_gap_chunks("Frage?", texts, ex, top_n=2) == []


# ---- Pipeline-Integration ohne API ----

def _run(monkeypatch, settings):
    src = [Source("http://a", "A", "CATL liefert Zellen an Tesla und GM.", "2026-10-05", True)]
    monkeypatch.setattr(pipeline, "fetch_all", lambda urls, s: src)
    monkeypatch.setattr(pipeline.llm, "embed", lambda tr, m, texts, p: np.ones((len(texts), 4), dtype=np.float32) / 2)
    seen = {}

    def first(tracker, settings, question, source, chunk):
        return ChunkExtraction(entities=[{"name": "CATL", "type": "unternehmen"}, {"name": "Tesla", "type": "unternehmen"}],
                               relations=[_rel("CATL", "Tesla")])

    def gap(tracker, settings, question, source, chunk, names):
        seen["names"] = names
        return ChunkExtraction(entities=[], relations=[
            _rel("CATL", "Tesla"), ExtractedRelation("CATL", "liefert_an", "GM", "CATL liefert Zellen an Tesla und GM", "aktuell", "belegt")])
    monkeypatch.setattr(pipeline, "extract_chunk", first)
    monkeypatch.setattr(pipeline, "extract_gap", gap)
    res = pipeline.run_investigation(Q, n_sources=1, urls=["http://a"], settings=settings)
    return res, seen


def test_pipeline_gap_adds_edge(monkeypatch):
    res, seen = _run(monkeypatch, Settings(gap_check=True))
    assert len(res.relations) == 2
    assert "Lückenprüfung: 1 Abschnitte, +1 Kanten" in res.notes
    cat_tesla = next(r for r in res.relations if r.object_key == "tesla")
    assert len(cat_tesla.evidences) == 1  # gleiches Zitat nicht doppelt
    assert "GM" in seen["names"]


def test_pipeline_gap_off(monkeypatch):
    res, seen = _run(monkeypatch, Settings(gap_check=False))
    assert len(res.relations) == 1 and not seen
    assert not any("Lückenprüfung" in n for n in res.notes)


def test_pipeline_progress_texts_in_order(monkeypatch):
    """Die Stationenleiste der Oberflaeche haengt an diesen Texten (Schluesselwoerter, Reihenfolge)."""
    msgs: list[str] = []
    src = [Source("http://a", "A", "CATL liefert Zellen an Tesla und GM.", "2026-10-05", True)]
    monkeypatch.setattr(pipeline, "fetch_all", lambda urls, s: src)
    monkeypatch.setattr(pipeline.llm, "embed", lambda tr, m, texts, p: np.ones((len(texts), 4), dtype=np.float32) / 2)
    monkeypatch.setattr(pipeline, "extract_chunk", lambda *a, **k: ChunkExtraction(
        entities=[{"name": "CATL", "type": "unternehmen"}], relations=[_rel("CATL", "Tesla")]))
    pipeline.run_investigation(Q, n_sources=1, urls=["http://a"], settings=Settings(gap_check=False), progress=msgs.append)
    keys = ["lade Seiten", "Quellen geladen", "Chunks", "starte Extraktion", "Extraktion 1/1", "Zitat-Gate: 1 von 1 Zitaten"]
    pos = [next(i for i, m in enumerate(msgs) if k in m) for k in keys]
    assert pos == sorted(pos), msgs


def test_settings_env(monkeypatch):
    monkeypatch.setenv("EXTRACT_WORKERS", "3")
    monkeypatch.setenv("GAP_CHECK", "1")
    s = Settings.from_env()
    assert s.extract_workers == 3 and s.gap_check is True
    monkeypatch.delenv("EXTRACT_WORKERS")
    monkeypatch.delenv("GAP_CHECK")
    s = Settings.from_env()
    assert s.extract_workers == 8 and s.gap_check is False


def test_cost_tracker_thread_safe():
    import threading
    t = llm.CostTracker(100.0)

    def add():
        for _ in range(200):
            t.add(llm.LLMCall("x", "m", cost_usd=0.001))
    th = [threading.Thread(target=add) for _ in range(8)]
    [x.start() for x in th]
    [x.join() for x in th]
    assert len(t.calls) == 1600 and t.total_usd == pytest.approx(1.6)


# ---- Quellenzähler, Bericht ----

def test_sources_have_counts(client):  # noqa: F811
    d = client.get(f"/api/investigations/{client.inv}").json()
    by = {s["url"]: s for s in d["sources"]}
    assert (by["http://a"]["n_evidences"], by["http://a"]["n_relations"]) == (1, 1)
    assert (by["http://c"]["n_evidences"], by["http://c"]["n_relations"]) == (2, 1)
    assert (by["http://b"]["n_evidences"], by["http://b"]["n_relations"]) == (0, 0)


def test_report_endpoint(client):  # noqa: F811
    r = client.get(f"/api/investigations/{client.inv}/report")
    assert r.status_code == 200
    assert r.headers["content-type"] == "text/markdown; charset=utf-8"
    assert r.headers["content-disposition"] == f'attachment; filename="recherche-{client.inv}.md"'
    md = r.text
    assert md.startswith("# Wer liefert an wen?")
    for part in ("## Kennzahlen", "## Zentrale Akteure", "## Beziehungen", "### liefert an (2)",
                 "**CATL → BMW** (belegt, aktuell)", "„CATL liefert Batterien an BMW.“",
                 "[Quelle: a, A](http://a)", "abgerufen am 2026-10-04", "## Fragen und Antworten",
                 "## Quellen", "nicht ladbar (404)", "Evidenz-Gate"):
        assert part in md, part
    assert "1. CATL (1 Kanten)" in md or "1. BMW (1 Kanten)" in md
    assert client.get("/api/investigations/999/report").status_code == 404


def test_report_drops_rejected_marks_confirmed_and_clips(client):  # noqa: F811
    d = client.get(f"/api/investigations/{client.inv}").json()
    rid = {r["subject_name"]: r["id"] for r in d["relations"]}
    client.post(f"/api/relations/{rid['LG']}/decision", json={"decision": "verworfen"})
    client.post(f"/api/relations/{rid['CATL']}/decision", json={"decision": "bestaetigt"})
    md = client.get(f"/api/investigations/{client.inv}/report").text
    assert "LG →" not in md and "von Dorian bestätigt" in md
    from app.report import _clip
    assert len(_clip("x" * 500, 240)) == 240
