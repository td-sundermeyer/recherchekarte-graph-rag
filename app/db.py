"""SQLite-Speicher: Untersuchungen, Quellen, Abschnitte, Graph, Fragen, LLM-Aufrufe."""
from __future__ import annotations

import base64
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from .config import get_settings

EXPORT_VERSION = 1

SCHEMA = """
CREATE TABLE IF NOT EXISTS investigations(
  id INTEGER PRIMARY KEY, question TEXT NOT NULL, n_sources INTEGER, status TEXT NOT NULL,
  step TEXT, created_at TEXT, finished_at TEXT, cost_usd REAL, tokens_in INTEGER, tokens_out INTEGER,
  runtime_s REAL, prompt_version TEXT, error TEXT, stats_json TEXT,
  entities_resolved INTEGER DEFAULT 0, last_extend_error TEXT, extending INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS research_steps(
  id INTEGER PRIMARY KEY, investigation_id INTEGER NOT NULL REFERENCES investigations(id) ON DELETE CASCADE,
  question TEXT, created_at TEXT, n_sources_ok INTEGER, n_new_relations INTEGER, cost_usd REAL,
  kind TEXT NOT NULL DEFAULT 'start');
CREATE TABLE IF NOT EXISTS sources(
  id INTEGER PRIMARY KEY, investigation_id INTEGER NOT NULL REFERENCES investigations(id) ON DELETE CASCADE,
  url TEXT, title TEXT, fetched_at TEXT, ok INTEGER, error TEXT, text TEXT);
CREATE TABLE IF NOT EXISTS chunks(
  id INTEGER PRIMARY KEY, investigation_id INTEGER NOT NULL REFERENCES investigations(id) ON DELETE CASCADE,
  source_id INTEGER NOT NULL REFERENCES sources(id) ON DELETE CASCADE,
  idx INTEGER, text TEXT, embedding BLOB, extracted INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS entities(
  id INTEGER PRIMARY KEY, investigation_id INTEGER NOT NULL REFERENCES investigations(id) ON DELETE CASCADE,
  key TEXT NOT NULL, name TEXT, type TEXT, step_id INTEGER, UNIQUE(investigation_id, key));
CREATE TABLE IF NOT EXISTS aliases(
  id INTEGER PRIMARY KEY, entity_id INTEGER NOT NULL REFERENCES entities(id) ON DELETE CASCADE,
  alias TEXT NOT NULL, UNIQUE(entity_id, alias));
CREATE TABLE IF NOT EXISTS relations(
  id INTEGER PRIMARY KEY, investigation_id INTEGER NOT NULL REFERENCES investigations(id) ON DELETE CASCADE,
  subject_id INTEGER NOT NULL REFERENCES entities(id) ON DELETE CASCADE, predicate TEXT,
  object_id INTEGER NOT NULL REFERENCES entities(id) ON DELETE CASCADE,
  zeitbezug TEXT, status TEXT, user_decision TEXT NULL, step_id INTEGER);
CREATE TABLE IF NOT EXISTS evidence(
  id INTEGER PRIMARY KEY, relation_id INTEGER NOT NULL REFERENCES relations(id) ON DELETE CASCADE,
  chunk_id INTEGER NOT NULL REFERENCES chunks(id) ON DELETE CASCADE, quote TEXT, gate_status TEXT);
CREATE TABLE IF NOT EXISTS questions(
  id INTEGER PRIMARY KEY, investigation_id INTEGER NOT NULL REFERENCES investigations(id) ON DELETE CASCADE,
  question TEXT, mode TEXT, answer TEXT, context_ids TEXT, model TEXT, tokens_in INTEGER,
  tokens_out INTEGER, cost_usd REAL, latency_s REAL, created_at TEXT, paths_json TEXT);
CREATE TABLE IF NOT EXISTS llm_calls(
  id INTEGER PRIMARY KEY, investigation_id INTEGER, question_id INTEGER, purpose TEXT, model TEXT,
  input_tokens INTEGER, cached_tokens INTEGER, output_tokens INTEGER, cost_usd REAL, latency_s REAL,
  ok INTEGER, error TEXT, created_at TEXT);
CREATE INDEX IF NOT EXISTS ix_chunks_inv ON chunks(investigation_id);
CREATE INDEX IF NOT EXISTS ix_rel_inv ON relations(investigation_id);
CREATE INDEX IF NOT EXISTS ix_ev_rel ON evidence(relation_id);
CREATE INDEX IF NOT EXISTS ix_steps_inv ON research_steps(investigation_id);
"""

# Spalten, die ältere Datenbanken noch nicht haben (2026-10-05, Phase A)
_NEW_COLUMNS = (
    ("investigations", "entities_resolved", "INTEGER DEFAULT 0"),
    ("investigations", "last_extend_error", "TEXT"),
    ("investigations", "extending", "INTEGER DEFAULT 0"),
    ("entities", "step_id", "INTEGER"),
    ("relations", "step_id", "INTEGER"),
    ("questions", "paths_json", "TEXT"),
    ("relations", "verify_verdict", "TEXT"),  # 2026-10-05: Gate 2 (app/verify.py)
    ("relations", "verify_issue", "TEXT"),
    ("relations", "verify_note", "TEXT"),
    ("investigations", "depth", "INTEGER DEFAULT 1"),  # 2026-10-06 (B1): gründliche Recherche
    ("investigations", "round", "INTEGER DEFAULT 1"),
    ("research_steps", "question_embedding", "BLOB"),  # 2026-10-05 (R2): Embedding der Frage je Schritt
)
STEP_COLS = "id, investigation_id, question, created_at, n_sources_ok, n_new_relations, cost_usd, kind"
_STEPS_MISSING = "SELECT 1 FROM investigations i WHERE NOT EXISTS (SELECT 1 FROM research_steps s WHERE s.investigation_id=i.id) LIMIT 1"


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def connect(db_path: str | None = None) -> sqlite3.Connection:
    path = Path(db_path or get_settings().db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(str(path), timeout=30)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys=ON")
    con.execute("PRAGMA journal_mode=WAL")
    return con


def _migrate(con: sqlite3.Connection) -> None:
    """ALTER TABLE für fehlende Spalten, Startschritt für Untersuchungen ohne Schritte.
    Schreibt nur, wenn nötig, damit Statusabfragen keine Schreibsperre anfordern."""
    for table, col, ddl in _NEW_COLUMNS:
        have = {r["name"] for r in con.execute(f"PRAGMA table_info({table})")}
        if col not in have:
            con.execute(f"ALTER TABLE {table} ADD COLUMN {col} {ddl}")
    if con.execute(_STEPS_MISSING).fetchone():
        con.execute(
            "INSERT INTO research_steps(investigation_id,question,created_at,n_sources_ok,n_new_relations,cost_usd,kind) "
            "SELECT i.id, i.question, i.created_at, json_extract(i.stats_json,'$.n_sources_ok'), "
            "(SELECT COUNT(*) FROM relations r WHERE r.investigation_id=i.id), i.cost_usd, 'start' "
            "FROM investigations i WHERE NOT EXISTS (SELECT 1 FROM research_steps s WHERE s.investigation_id=i.id)")
    con.commit()


def init_db(db_path: str | None = None) -> None:
    con = connect(db_path)
    try:
        con.executescript(SCHEMA)
        con.commit()
        _migrate(con)
    finally:
        con.close()


def _open(db_path: str | None = None) -> sqlite3.Connection:
    init_db(db_path)
    return connect(db_path)


def _vec_to_blob(v) -> bytes | None:
    return None if v is None else np.asarray(v, dtype=np.float32).tobytes()


def _blob_to_vec(b) -> np.ndarray | None:
    return None if b is None else np.frombuffer(b, dtype=np.float32).copy()


def create_investigation(question: str, n_sources: int, db_path: str | None = None, depth: int = 1) -> int:
    con = _open(db_path)
    try:
        with con:
            now = _now()
            cur = con.execute(
                "INSERT INTO investigations(question,n_sources,status,step,created_at,depth,round) "
                "VALUES(?,?,?,?,?,?,1)",
                (question, n_sources, "laeuft", "Start", now, depth),
            )
            con.execute("INSERT INTO research_steps(investigation_id,question,created_at,kind) VALUES(?,?,?,'start')",
                        (cur.lastrowid, question, now))
        return int(cur.lastrowid)
    finally:
        con.close()


def update_progress(inv_id: int, step: str, db_path: str | None = None) -> None:
    con = _open(db_path)
    try:
        con.execute("UPDATE investigations SET step=? WHERE id=?", (step, inv_id))
        con.commit()
    finally:
        con.close()


def set_round(inv_id: int, rnd: int, db_path: str | None = None) -> None:
    con = _open(db_path)
    try:
        con.execute("UPDATE investigations SET round=? WHERE id=?", (rnd, inv_id))
        con.commit()
    finally:
        con.close()


def add_note(inv_id: int, note: str, db_path: str | None = None) -> None:
    """Hängt eine Notiz an stats_json.notes."""
    con = _open(db_path)
    try:
        with con:
            row = con.execute("SELECT stats_json FROM investigations WHERE id=?", (inv_id,)).fetchone()
            if row is None:
                return
            stats = json.loads(row["stats_json"] or "null") or {}
            stats["notes"] = (stats.get("notes") or []) + [note]
            con.execute("UPDATE investigations SET stats_json=? WHERE id=?",
                        (json.dumps(stats, ensure_ascii=False), inv_id))
    finally:
        con.close()


def delete_investigation(inv_id: int, db_path: str | None = None) -> str:
    """Löscht eine Untersuchung samt abhängiger Zeilen (CASCADE). llm_calls bleiben (Gesamtkosten),
    verlieren aber den Bezug. Rückgabe: "ok", "nicht_gefunden" oder "laeuft"."""
    con = _open(db_path)
    try:
        with con:
            row = con.execute("SELECT status, extending FROM investigations WHERE id=?", (inv_id,)).fetchone()
            if row is None:
                return "nicht_gefunden"
            if row["status"] == "laeuft" or row["extending"]:
                return "laeuft"
            # atomar: nur löschen, wenn sie in diesem Moment nicht läuft (Review 06.10.)
            cur = con.execute("DELETE FROM investigations WHERE id=? AND status<>'laeuft' AND COALESCE(extending,0)=0",
                              (inv_id,))
            if cur.rowcount == 0:
                return "laeuft"
            con.execute("UPDATE llm_calls SET investigation_id=NULL, question_id=NULL WHERE investigation_id=?",
                        (inv_id,))
        return "ok"
    finally:
        con.close()


def set_extend_error(inv_id: int, note: str, db_path: str | None = None) -> None:
    con = _open(db_path)
    try:
        with con:
            con.execute("UPDATE investigations SET last_extend_error=? WHERE id=?", (note[:1000], inv_id))
    finally:
        con.close()


def drop_step(step_id: int, db_path: str | None = None) -> None:
    con = _open(db_path)
    try:
        with con:
            con.execute("DELETE FROM research_steps WHERE id=? AND kind='extend' AND n_sources_ok IS NULL", (step_id,))
    finally:
        con.close()


def finalize_step(inv_id: int, step_id: int, extra_cost: float = 0.0, db_path: str | None = None) -> None:
    """Wie finish_extend, aber ohne den Status der Untersuchung zu ändern (Tiefenrecherche)."""
    con = _open(db_path)
    try:
        with con:
            n_new = con.execute("SELECT COUNT(*) FROM relations WHERE investigation_id=? AND step_id=?",
                                (inv_id, step_id)).fetchone()[0]
            con.execute("UPDATE research_steps SET n_new_relations=?, cost_usd=COALESCE(cost_usd,0)+? WHERE id=?",
                        (n_new, extra_cost, step_id))
    finally:
        con.close()


def mark_failed(inv_id: int, error: str, db_path: str | None = None) -> None:
    con = _open(db_path)
    try:
        con.execute(
            "UPDATE investigations SET status='fehler', error=?, finished_at=? WHERE id=?",
            (str(error)[:1000], _now(), inv_id),
        )
        con.commit()
    finally:
        con.close()


def fail_stale_running(db_path: str | None = None) -> int:
    """Beim Start: Untersuchungen, die noch als laufend stehen, gelten als abgebrochen."""
    con = _open(db_path)
    try:
        with con:
            # Eine abgebrochene Erweiterung darf die bestehende Untersuchung nicht zerstören:
            # Status zurück auf fertig, Fehler nur im eigenen Feld, halber Schritt entfällt.
            ext = [r["id"] for r in con.execute("SELECT id FROM investigations WHERE status='laeuft' AND extending=1")]
            for i in ext:
                con.execute("DELETE FROM research_steps WHERE investigation_id=? AND kind='extend' "
                            "AND n_sources_ok IS NULL", (i,))
                con.execute("UPDATE investigations SET status='fertig', step='Fertig', extending=0, "
                            "last_extend_error='Abgebrochen (Server-Neustart)' WHERE id=?", (i,))
            # Tiefenrecherche nach Runde 1 abgebrochen: Daten sind brauchbar, Status fertig mit Hinweis,
            # halbe Erweiterungsschritte der abgebrochenen Runde entfallen
            con.execute("DELETE FROM research_steps WHERE kind='extend' AND n_sources_ok IS NULL AND investigation_id IN "
                        "(SELECT id FROM investigations WHERE status='laeuft' AND COALESCE(round,1)>1)")
            con.execute("UPDATE investigations SET status='fertig', step='Fertig', "
                        "last_extend_error='Tiefenrecherche abgebrochen (Server-Neustart)' "
                        "WHERE status='laeuft' AND COALESCE(round,1)>1")
            cur = con.execute(
                "UPDATE investigations SET status='fehler', error='Abgebrochen (Server-Neustart)', finished_at=? "
                "WHERE status='laeuft'", (_now(),))
        return cur.rowcount
    finally:
        con.close()


def log_calls(calls, investigation_id: int | None = None, question_id: int | None = None,
              db_path: str | None = None, con: sqlite3.Connection | None = None) -> None:
    own = con is None
    con = con or _open(db_path)
    try:
        con.executemany(
            "INSERT INTO llm_calls(investigation_id,question_id,purpose,model,input_tokens,cached_tokens,"
            "output_tokens,cost_usd,latency_s,ok,error,created_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
            [
                (investigation_id, question_id, c.purpose, c.model, c.input_tokens, c.cached_tokens,
                 c.output_tokens, c.cost_usd, c.latency_s, 1 if c.ok else 0, c.error, _now())
                for c in calls
            ],
        )
        if own:
            con.commit()
    finally:
        if own:
            con.close()


def save_result(inv_id: int, result, db_path: str | None = None, write_calls: bool = True,
                mark_done: bool = True) -> None:
    """Schreibt ein InvestigationResult. Quellen-/Chunk-Indizes werden auf DB-IDs abgebildet.

    write_calls=False, wenn die Aufrufe schon einzeln protokolliert wurden (CostTracker.on_call).
    mark_done=False: Status bleibt laeuft (danach folgt noch die Namensauflösung, dann mark_done)."""
    con = _open(db_path)
    try:
        with con:
            step_id = _start_step(con, inv_id)
            src_ids: list[int] = []
            for s in result.sources:
                cur = con.execute(
                    "INSERT INTO sources(investigation_id,url,title,fetched_at,ok,error,text) VALUES(?,?,?,?,?,?,?)",
                    (inv_id, s.url, s.title, s.fetched_at, 1 if s.ok else 0, s.error, s.text),
                )
                src_ids.append(int(cur.lastrowid))
            chunk_ids: list[int] = []
            for c in result.chunks:
                cur = con.execute(
                    "INSERT INTO chunks(investigation_id,source_id,idx,text,embedding,extracted) VALUES(?,?,?,?,?,?)",
                    (inv_id, src_ids[c.source_idx], c.idx, c.text, _vec_to_blob(c.embedding), 1 if c.extracted else 0),
                )
                chunk_ids.append(int(cur.lastrowid))
            ent_ids: dict[str, int] = {}
            for e in result.entities:
                cur = con.execute(
                    "INSERT INTO entities(investigation_id,key,name,type,step_id) VALUES(?,?,?,?,?)",
                    (inv_id, e.key, e.name, e.type, step_id),
                )
                ent_ids[e.key] = int(cur.lastrowid)
                for a in dict.fromkeys(e.aliases):
                    con.execute("INSERT OR IGNORE INTO aliases(entity_id,alias) VALUES(?,?)", (ent_ids[e.key], a))
            for r in result.relations:
                cur = con.execute(
                    "INSERT INTO relations(investigation_id,subject_id,predicate,object_id,zeitbezug,status,step_id) "
                    "VALUES(?,?,?,?,?,?,?)",
                    (inv_id, ent_ids[r.subject_key], r.predicate, ent_ids[r.object_key], r.zeitbezug, r.status,
                     step_id),
                )
                rid = int(cur.lastrowid)
                for ev in r.evidences:
                    con.execute(
                        "INSERT INTO evidence(relation_id,chunk_id,quote,gate_status) VALUES(?,?,?,?)",
                        (rid, chunk_ids[ev.chunk_index], ev.quote, ev.gate_status),
                    )
            if write_calls:
                log_calls(result.calls, investigation_id=inv_id, con=con)
            st = result.stats or {}
            tok = st.get("tokens", {})
            con.execute(
                "UPDATE investigations SET status=?, step='Fertig', finished_at=?, cost_usd=?, tokens_in=?, "
                "tokens_out=?, runtime_s=?, prompt_version=?, stats_json=?, error=NULL WHERE id=?",
                ("fertig" if mark_done else "laeuft", _now(), st.get("cost_usd"), tok.get("input"), tok.get("output"), st.get("runtime_s"),
                 st.get("prompt_version"), json.dumps({**st, "notes": result.notes}, ensure_ascii=False), inv_id),
            )
            con.execute("UPDATE research_steps SET n_sources_ok=?, n_new_relations=?, cost_usd=? WHERE id=?",
                        (st.get("n_sources_ok") or 0, len(result.relations), st.get("cost_usd"), step_id))
            recompute_stats(inv_id, con=con)
    finally:
        con.close()


def list_investigations(db_path: str | None = None) -> list[dict]:
    con = _open(db_path)
    try:
        rows = con.execute(
            "SELECT i.*, (SELECT COUNT(*) FROM relations r WHERE r.investigation_id=i.id) AS n_relations "
            "FROM investigations i ORDER BY i.id DESC"
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        con.close()


_EMBED_FAIL: dict[tuple[str, int], float] = {}  # (Datenbank, Untersuchung) -> Zeit des letzten Fehlschlags
_EMBED_RETRY_S = 60.0


# Berechnete, aber wegen Schreibsperre noch nicht gespeicherte Fragen-Vektoren: (Datenbank, Untersuchung) ->
# ([(Schritt-ID, Vektor)], Aufrufe). Beim nächsten Öffnen wird das Speichern erneut versucht, ohne neuen API-Aufruf.
_EMBED_PENDING: dict[tuple[str, int], tuple[list[tuple[int, np.ndarray]], list]] = {}
EMBED_WRITE_WAIT_MS = 1000  # so lange wartet das Öffnen höchstens auf eine Schreibsperre (vorher 30 s)


def _store_step_vectors(con: sqlite3.Connection, inv_id: int, pairs: list[tuple[int, np.ndarray]], calls: list) -> bool:
    """Speichert Vektoren und Aufrufprotokoll mit kurzer Wartezeit. False (und Rücksetzen), wenn gesperrt."""
    con.execute(f"PRAGMA busy_timeout={EMBED_WRITE_WAIT_MS}")
    try:
        if calls:
            log_calls(calls, investigation_id=inv_id, con=con)
        for sid, v in pairs:
            con.execute("UPDATE research_steps SET question_embedding=? WHERE id=?", (_vec_to_blob(v), sid))
        con.commit()
        return True
    except sqlite3.Error:
        try:
            con.rollback()
        except sqlite3.Error:
            pass
        return False
    finally:
        try:
            con.execute("PRAGMA busy_timeout=30000")
        except sqlite3.Error:
            pass


def _step_vectors(con: sqlite3.Connection, inv_id: int, db_key: str) -> list[np.ndarray]:
    """Embeddings der Fragen aller Rechercheschritte. Fehlende werden einmal berechnet (ein Aufruf, ca. 0,0001 USD),
    gespeichert und als Aufruf `question_embed` protokolliert. Ohne Key oder bei Fehler: nur die vorhandenen,
    nie eine Ausnahme (Fehlschlag wird 60 s lang nicht wiederholt). Das Speichern wartet höchstens
    EMBED_WRITE_WAIT_MS auf eine Schreibsperre; bei Sperre gelten die Vektoren nur im Speicher (_EMBED_PENDING)
    und das Öffnen läuft ohne Verzögerung weiter (2026-10-06, vorher bis zu 30 s)."""
    import time

    rows = con.execute("SELECT id, question, question_embedding FROM research_steps WHERE investigation_id=? "
                       "ORDER BY id", (inv_id,)).fetchall()
    vecs = [_blob_to_vec(r["question_embedding"]) for r in rows if r["question_embedding"]]
    missing = [r for r in rows if not r["question_embedding"] and (r["question"] or "").strip()]
    key = (db_key, inv_id)
    # RELEVANCE_LAZY_EMBED=0 schaltet das Nachrechnen ab (E2E-Tests); sonst kurzer Versuch mit 8 s Grenze,
    # damit das Öffnen einer Untersuchung nie minutenlang an einem langsamen API-Aufruf hängt (05.10.)
    import os
    if os.environ.get("RELEVANCE_LAZY_EMBED", "1") == "0":
        return vecs
    pend = _EMBED_PENDING.get(key)
    if pend and missing:
        have = {sid for sid, _ in pend[0]}
        if _store_step_vectors(con, inv_id, pend[0], pend[1]):
            _EMBED_PENDING.pop(key, None)
        vecs.extend(v for sid, v in pend[0])
        missing = [r for r in missing if r["id"] not in have]
    if missing and time.time() - _EMBED_FAIL.get(key, 0.0) > _EMBED_RETRY_S:
        try:
            from . import llm

            tracker = llm.CostTracker(0.02)
            new = llm.embed(tracker, get_settings().embed_model, [r["question"] for r in missing], "question_embed",
                            timeout=8)
            pairs = [(r["id"], np.asarray(v, dtype=np.float32)) for r, v in zip(missing, new)]
            vecs.extend(v for _, v in pairs)
            _EMBED_FAIL.pop(key, None)
            if not _store_step_vectors(con, inv_id, pairs, list(tracker.calls)):
                old = _EMBED_PENDING.get(key, ([], []))
                _EMBED_PENDING[key] = (old[0] + pairs, old[1] + list(tracker.calls))
        except Exception:  # Relevanz ist optional: ohne Key, Netz oder Budget bleibt sie leer
            _EMBED_FAIL[key] = time.time()
    return vecs


def _add_graph_info(con: sqlite3.Connection, inv_id: int, db_key: str, inv_question: str, entities: list[dict],
                    relations: list[dict], steps: list[dict], with_relevance: bool) -> None:
    """Ergänzt in_question, relevance (R2) und summary (R4) an Entitäten und Relationen (in place).
    with_relevance=False überspringt alles (2026-10-06): Pfade, Vorschläge, Bericht, Antworten und CLI brauchen
    nur Entitäten und Relationen; Vorschläge berechnen in_question selbst."""
    if not with_relevance:
        return
    from . import graphinfo

    texts = [inv_question, *(st.get("question") for st in steps)]
    inq = graphinfo.entity_in_question([t for t in texts if t], entities)
    qvecs = _step_vectors(con, inv_id, db_key) if relations else []
    chunk_vecs: dict[int, np.ndarray] = {}
    if qvecs:
        for r in con.execute("SELECT DISTINCT c.id, c.embedding FROM evidence ev JOIN chunks c ON c.id=ev.chunk_id "
                             "JOIN relations r ON r.id=ev.relation_id WHERE r.investigation_id=? "
                             "AND c.embedding IS NOT NULL", (inv_id,)):
            chunk_vecs[r["id"]] = _blob_to_vec(r["embedding"])
    for r in relations:
        r["relevance"] = graphinfo.relation_relevance([ev["chunk_id"] for ev in r["evidences"]], chunk_vecs, qvecs)             if qvecs else None
    for e in entities:
        e["in_question"] = e["id"] in inq
    rel = graphinfo.entity_relevance_all(entities, relations)
    summaries = graphinfo.entity_summaries(entities, relations)
    for e in entities:
        e["relevance"] = rel[e["id"]]
        e["summary"] = summaries.get(e["id"], {})


def load_investigation(inv_id: int, db_path: str | None = None, with_relevance: bool = True) -> dict:
    """with_relevance=False: weder Relevanz (kein API-Aufruf) noch in_question noch summary berechnen, die Felder fehlen."""
    con = _open(db_path)
    try:
        inv = con.execute("SELECT * FROM investigations WHERE id=?", (inv_id,)).fetchone()
        if inv is None:
            raise KeyError(f"Untersuchung {inv_id} nicht gefunden")
        inv_d = dict(inv)
        inv_d["stats"] = json.loads(inv_d.pop("stats_json") or "null")
        sources = [dict(r) for r in con.execute(
            "SELECT s.id,s.investigation_id,s.url,s.title,s.fetched_at,s.ok,s.error, "
            "(SELECT COUNT(*) FROM evidence ev JOIN chunks c ON c.id=ev.chunk_id WHERE c.source_id=s.id) AS n_evidences, "
            "(SELECT COUNT(DISTINCT ev.relation_id) FROM evidence ev JOIN chunks c ON c.id=ev.chunk_id "
            "WHERE c.source_id=s.id) AS n_relations "  # 2026-10-05: für die Quellenübersicht
            "FROM sources s WHERE s.investigation_id=? ORDER BY s.id",
            (inv_id,))]
        alias_map: dict[int, list[str]] = {}
        for r in con.execute(
            "SELECT a.entity_id, a.alias FROM aliases a JOIN entities e ON e.id=a.entity_id "
            "WHERE e.investigation_id=? ORDER BY a.id", (inv_id,)):
            alias_map.setdefault(r["entity_id"], []).append(r["alias"])
        entities = []
        for r in con.execute("SELECT * FROM entities WHERE investigation_id=? ORDER BY id", (inv_id,)):
            d = dict(r)
            d["aliases"] = alias_map.get(d["id"], [])
            entities.append(d)
        ev_map: dict[int, list[dict]] = {}
        for r in con.execute(
            "SELECT ev.id, ev.relation_id, ev.chunk_id, ev.quote, ev.gate_status, s.url AS source_url, "
            "s.title AS source_title, s.fetched_at AS source_fetched_at "
            "FROM evidence ev JOIN chunks c ON c.id=ev.chunk_id JOIN sources s ON s.id=c.source_id "
            "JOIN relations r ON r.id=ev.relation_id WHERE r.investigation_id=? ORDER BY ev.id", (inv_id,)):
            ev_map.setdefault(r["relation_id"], []).append(dict(r))
        relations = []
        for r in con.execute(
            "SELECT r.*, se.name AS subject_name, oe.name AS object_name FROM relations r "
            "JOIN entities se ON se.id=r.subject_id JOIN entities oe ON oe.id=r.object_id "
            "WHERE r.investigation_id=? ORDER BY r.id", (inv_id,)):
            d = dict(r)
            d["evidences"] = ev_map.get(d["id"], [])
            relations.append(d)
        questions = []
        for r in con.execute("SELECT * FROM questions WHERE investigation_id=? ORDER BY id", (inv_id,)):
            d = dict(r)
            d["context_ids"] = json.loads(d["context_ids"] or "[]")
            d["paths"] = json.loads(d.pop("paths_json", None) or "[]")
            questions.append(d)
        steps = [dict(r) for r in con.execute(
            f"SELECT {STEP_COLS} FROM research_steps WHERE investigation_id=? ORDER BY id", (inv_id,))]
        _add_graph_info(con, inv_id, str(db_path or get_settings().db_path), inv_d["question"], entities, relations,
                        steps, with_relevance)
        from .conflicts import find_conflicts
        conflicts = [{"a": a, "b": b, "grund": g} for a, b, g in find_conflicts(relations)]
        return {"investigation": inv_d, "sources": sources, "entities": entities,
                "relations": relations, "questions": questions, "conflicts": conflicts, "steps": steps}
    finally:
        con.close()


DECISIONS = ("bestaetigt", "verworfen")


def set_decision(relation_id: int, decision: str | None, db_path: str | None = None) -> bool:
    """Setzt user_decision (bestaetigt, verworfen oder None). False, wenn die Relation fehlt."""
    if decision is not None and decision not in DECISIONS:
        raise ValueError(f"Unbekannte Entscheidung: {decision}")
    con = _open(db_path)
    try:
        cur = con.execute("UPDATE relations SET user_decision=? WHERE id=?", (decision, relation_id))
        con.commit()
        return cur.rowcount > 0
    finally:
        con.close()


def load_chunks(inv_id: int, db_path: str | None = None) -> tuple[list[int], list[str], np.ndarray]:
    """Nur Abschnitte mit Embedding. Matrix hat Form (n, dim)."""
    con = _open(db_path)
    try:
        rows = con.execute(
            "SELECT id,text,embedding FROM chunks WHERE investigation_id=? AND embedding IS NOT NULL ORDER BY id",
            (inv_id,)).fetchall()
    finally:
        con.close()
    if not rows:
        return [], [], np.zeros((0, 0), dtype=np.float32)
    ids = [r["id"] for r in rows]
    texts = [r["text"] for r in rows]
    mat = np.stack([_blob_to_vec(r["embedding"]) for r in rows]).astype(np.float32)
    return ids, texts, mat


def investigation_cost(inv_id: int, db_path: str | None = None) -> float:
    """Bisherige Kosten einer Untersuchung laut Aufrufprotokoll (wird je Aufruf sofort geschrieben)."""
    con = _open(db_path)
    try:
        row = con.execute("SELECT COALESCE(SUM(cost_usd),0) AS c FROM llm_calls WHERE investigation_id=?",
                          (inv_id,)).fetchone()
        return float(row["c"]) if row else 0.0
    finally:
        con.close()


def total_cost_usd(db_path: str | None = None) -> float:
    con = _open(db_path)
    try:
        return float(con.execute("SELECT COALESCE(SUM(cost_usd),0) FROM llm_calls").fetchone()[0])
    finally:
        con.close()


def costs_breakdown(db_path: str | None = None) -> list[dict]:
    con = _open(db_path)
    try:
        return [dict(r) for r in con.execute(
            "SELECT purpose, model, COUNT(*) AS n, SUM(input_tokens) AS tokens_in, SUM(output_tokens) AS tokens_out, "
            "SUM(cost_usd) AS cost_usd FROM llm_calls GROUP BY purpose, model ORDER BY cost_usd DESC")]
    finally:
        con.close()


def save_question(inv_id: int, question: str, mode: str, answer: str, context_ids: list[str], model: str,
                  tokens_in: int, tokens_out: int, cost_usd: float, latency_s: float,
                  db_path: str | None = None, paths: list[list[int]] | None = None) -> int:
    con = _open(db_path)
    try:
        cur = con.execute(
            "INSERT INTO questions(investigation_id,question,mode,answer,context_ids,model,tokens_in,tokens_out,"
            "cost_usd,latency_s,created_at,paths_json) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
            (inv_id, question, mode, answer, json.dumps(context_ids), model, tokens_in, tokens_out,
             cost_usd, latency_s, _now(), json.dumps(paths) if paths else None))
        con.commit()
        return int(cur.lastrowid)
    finally:
        con.close()


# ---- Export / Import ----

def _rows(con, sql, args):
    return [dict(r) for r in con.execute(sql, args)]


def export_investigation(inv_id: int, db_path: str | None = None) -> dict:
    con = _open(db_path)
    try:
        inv = con.execute("SELECT * FROM investigations WHERE id=?", (inv_id,)).fetchone()
        if inv is None:
            raise KeyError(f"Untersuchung {inv_id} nicht gefunden")
        chunks = _rows(con, "SELECT * FROM chunks WHERE investigation_id=? ORDER BY id", (inv_id,))
        for c in chunks:
            c["embedding"] = base64.b64encode(c["embedding"]).decode("ascii") if c["embedding"] else None
        return {
            "version": EXPORT_VERSION,
            "investigation": dict(inv),
            "sources": _rows(con, "SELECT * FROM sources WHERE investigation_id=? ORDER BY id", (inv_id,)),
            "chunks": chunks,
            "entities": _rows(con, "SELECT * FROM entities WHERE investigation_id=? ORDER BY id", (inv_id,)),
            "aliases": _rows(con, "SELECT a.* FROM aliases a JOIN entities e ON e.id=a.entity_id "
                                  "WHERE e.investigation_id=? ORDER BY a.id", (inv_id,)),
            "relations": _rows(con, "SELECT * FROM relations WHERE investigation_id=? ORDER BY id", (inv_id,)),
            "steps": _rows(con, f"SELECT {STEP_COLS} FROM research_steps WHERE investigation_id=? ORDER BY id",
                           (inv_id,)),
            "evidence": _rows(con, "SELECT ev.* FROM evidence ev JOIN relations r ON r.id=ev.relation_id "
                                   "WHERE r.investigation_id=? ORDER BY ev.id", (inv_id,)),
            "questions": _rows(con, "SELECT * FROM questions WHERE investigation_id=? ORDER BY id", (inv_id,)),
            "llm_calls": _rows(con, "SELECT * FROM llm_calls WHERE investigation_id=? ORDER BY id", (inv_id,)),
        }
    finally:
        con.close()


def _remap_paths(raw: str | None, rmap: dict[int, int]) -> str | None:
    if not raw:
        return None
    return json.dumps([[rmap.get(int(x), int(x)) for x in path] for path in json.loads(raw)])


def _remap_context(raw: str | None, rmap: dict[int, int], cmap: dict[int, int]) -> str:
    out = []
    for cid in json.loads(raw or "[]"):
        kind, num = cid[0], int(cid[1:])
        m = rmap if kind == "K" else cmap
        out.append(f"{kind}{m.get(num, num)}")
    return json.dumps(out)


INVESTIGATION_COLS = ("question", "n_sources", "status", "step", "created_at", "finished_at", "cost_usd",
                      "tokens_in", "tokens_out", "runtime_s", "prompt_version", "error", "stats_json",
                      "entities_resolved", "last_extend_error")


def _check_embeddings(chunks: list[dict]) -> None:
    dims = set()
    for c in chunks:
        if c.get("embedding"):
            raw = base64.b64decode(c["embedding"])
            if len(raw) % 4:
                raise ValueError("Embedding hat ungültige Länge")
            dims.add(len(raw))
    if len(dims) > 1:
        raise ValueError("Embeddings haben unterschiedliche Dimensionen")


def import_investigation(data: dict, db_path: str | None = None) -> int:
    if data.get("version") != EXPORT_VERSION:
        raise ValueError(f"Unbekannte Export-Version: {data.get('version')}")
    _check_embeddings(data["chunks"])
    con = _open(db_path)
    try:
        with con:
            inv = dict(data["investigation"])
            cols = [c for c in INVESTIGATION_COLS if c in inv]  # nur bekannte Spalten, nie Schlüssel aus der Datei
            cur = con.execute(
                f"INSERT INTO investigations({','.join(cols)}) VALUES({','.join('?' * len(cols))})",
                [inv[c] for c in cols])
            new_inv = int(cur.lastrowid)
            # Schritte: ältere Exporte haben keine, dann ein Startschritt aus der Frage
            stmap: dict[int, int] = {}
            for st in data.get("steps") or []:
                cur = con.execute(
                    "INSERT INTO research_steps(investigation_id,question,created_at,n_sources_ok,n_new_relations,"
                    "cost_usd,kind) VALUES(?,?,?,?,?,?,?)",
                    (new_inv, st.get("question"), st.get("created_at"), st.get("n_sources_ok"),
                     st.get("n_new_relations"), st.get("cost_usd"), st.get("kind") or "start"))
                stmap[st["id"]] = int(cur.lastrowid)
            if not stmap:
                con.execute(
                    "INSERT INTO research_steps(investigation_id,question,created_at,n_sources_ok,n_new_relations,"
                    "cost_usd,kind) VALUES(?,?,?,?,?,?,'start')",
                    (new_inv, inv.get("question"), inv.get("created_at"),
                     (json.loads(inv.get("stats_json") or "null") or {}).get("n_sources_ok"),
                     len(data["relations"]), inv.get("cost_usd")))
            smap: dict[int, int] = {}
            for s in data["sources"]:
                cur = con.execute(
                    "INSERT INTO sources(investigation_id,url,title,fetched_at,ok,error,text) VALUES(?,?,?,?,?,?,?)",
                    (new_inv, s["url"], s["title"], s["fetched_at"], s["ok"], s["error"], s["text"]))
                smap[s["id"]] = int(cur.lastrowid)
            cmap: dict[int, int] = {}
            for c in data["chunks"]:
                emb = base64.b64decode(c["embedding"]) if c.get("embedding") else None
                cur = con.execute(
                    "INSERT INTO chunks(investigation_id,source_id,idx,text,embedding,extracted) VALUES(?,?,?,?,?,?)",
                    (new_inv, smap[c["source_id"]], c["idx"], c["text"], emb, c["extracted"]))
                cmap[c["id"]] = int(cur.lastrowid)
            emap: dict[int, int] = {}
            for e in data["entities"]:
                cur = con.execute("INSERT INTO entities(investigation_id,key,name,type,step_id) VALUES(?,?,?,?,?)",
                                  (new_inv, e["key"], e["name"], e["type"], stmap.get(e.get("step_id"))))
                emap[e["id"]] = int(cur.lastrowid)
            for a in data["aliases"]:
                con.execute("INSERT OR IGNORE INTO aliases(entity_id,alias) VALUES(?,?)",
                            (emap[a["entity_id"]], a["alias"]))
            rmap: dict[int, int] = {}
            for r in data["relations"]:
                cur = con.execute(
                    "INSERT INTO relations(investigation_id,subject_id,predicate,object_id,zeitbezug,status,"
                    "user_decision,step_id,verify_verdict,verify_issue,verify_note) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                    (new_inv, emap[r["subject_id"]], r["predicate"], emap[r["object_id"]], r["zeitbezug"],
                     r["status"], r.get("user_decision"), stmap.get(r.get("step_id")),
                     r.get("verify_verdict"), r.get("verify_issue"), r.get("verify_note")))
                rmap[r["id"]] = int(cur.lastrowid)
            for ev in data["evidence"]:
                con.execute("INSERT INTO evidence(relation_id,chunk_id,quote,gate_status) VALUES(?,?,?,?)",
                            (rmap[ev["relation_id"]], cmap[ev["chunk_id"]], ev["quote"], ev["gate_status"]))
            qmap: dict[int, int] = {}
            for q in data.get("questions", []):
                cur = con.execute(
                    "INSERT INTO questions(investigation_id,question,mode,answer,context_ids,model,tokens_in,"
                    "tokens_out,cost_usd,latency_s,created_at,paths_json) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                    (new_inv, q["question"], q["mode"], q["answer"], _remap_context(q["context_ids"], rmap, cmap),
                     q["model"], q["tokens_in"], q["tokens_out"], q["cost_usd"], q["latency_s"], q["created_at"],
                     _remap_paths(q.get("paths_json"), rmap)))
                qmap[q["id"]] = int(cur.lastrowid)
            # Kosten der Originalläufe fallen in dieser Datenbank nicht an: importierte Aufrufe mit 0 USD,
            # damit der Gesamtzähler nicht doppelt zählt.
            for c in data.get("llm_calls", []):
                con.execute(
                    "INSERT INTO llm_calls(investigation_id,question_id,purpose,model,input_tokens,cached_tokens,"
                    "output_tokens,cost_usd,latency_s,ok,error,created_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                    (new_inv, qmap.get(c["question_id"]), c["purpose"], c["model"], c["input_tokens"],
                     c["cached_tokens"], c["output_tokens"], 0.0, c["latency_s"], c["ok"], c["error"],
                     c["created_at"]))
        return new_inv
    finally:
        con.close()


def chunk_sources(inv_id: int, db_path: str | None = None) -> dict[int, tuple[str, str]]:
    """chunk_id -> (Titel, URL)."""
    con = _open(db_path)
    try:
        return {r["id"]: (r["title"] or "", r["url"] or "") for r in con.execute(
            "SELECT c.id, s.title, s.url FROM chunks c JOIN sources s ON s.id=c.source_id "
            "WHERE c.investigation_id=?", (inv_id,))}
    finally:
        con.close()


def get_chunk(chunk_id: int, db_path: str | None = None) -> dict | None:
    con = _open(db_path)
    try:
        r = con.execute(
            "SELECT c.id, c.text, s.url AS source_url, s.title AS source_title FROM chunks c "
            "JOIN sources s ON s.id=c.source_id WHERE c.id=?", (chunk_id,)).fetchone()
        return dict(r) if r else None
    finally:
        con.close()


# ---- Schritte, Kennzahlen, Erweiterung (Phase A, 2026-10-05) ----

GATE_RANK = {"unbelegt": 0, "belegt_unscharf": 1, "belegt": 2}


def best_status(statuses) -> str:
    return max(statuses, key=lambda s: GATE_RANK.get(s, 0))


def merge_zeitbezug(values) -> str:
    """aktuell schlägt unklar, historisch bleibt nur, wenn alle historisch sind."""
    vals = [v for v in values if v]
    if "aktuell" in vals:
        return "aktuell"
    if vals and all(v == "historisch" for v in vals):
        return "historisch"
    return "unklar"


def _start_step(con: sqlite3.Connection, inv_id: int) -> int:
    row = con.execute("SELECT id FROM research_steps WHERE investigation_id=? AND kind='start' ORDER BY id LIMIT 1",
                      (inv_id,)).fetchone()
    if row:
        return int(row["id"])
    q = con.execute("SELECT question, created_at FROM investigations WHERE id=?", (inv_id,)).fetchone()
    cur = con.execute("INSERT INTO research_steps(investigation_id,question,created_at,kind) VALUES(?,?,?,'start')",
                      (inv_id, q["question"], q["created_at"]))
    return int(cur.lastrowid)


def graph_metrics(relations: list[dict]) -> dict:
    """Zusammenhangskomponenten über belegt/belegt_unscharf-Kanten (ungerichtet, verworfene ignoriert).
    Gezählt werden nur Entitäten mit mindestens einer solchen Kante."""
    parent: dict[int, int] = {}

    def find(x: int) -> int:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for r in relations:
        if r.get("status") not in ("belegt", "belegt_unscharf") or r.get("user_decision") == "verworfen":
            continue
        a, b = r["subject_id"], r["object_id"]
        for n in (a, b):
            parent.setdefault(n, n)
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[ra] = rb
    sizes: dict[int, int] = {}
    for n in parent:
        root = find(n)
        sizes[root] = sizes.get(root, 0) + 1
    n_conn = len(parent)
    return {
        "n_components": len(sizes),
        "largest_component_share": round(max(sizes.values()) / n_conn, 3) if n_conn else None,
        "n_connected_entities": n_conn,
    }


def recompute_stats(inv_id: int, db_path: str | None = None, con: sqlite3.Connection | None = None) -> dict:
    """Berechnet die graphabhängigen Kennzahlen neu und mischt sie in stats_json (Rest bleibt erhalten)."""
    own = con is None
    con = con or _open(db_path)
    try:
        rels = [dict(r) for r in con.execute(
            "SELECT id, subject_id, object_id, status, user_decision FROM relations WHERE investigation_id=?",
            (inv_id,))]
        gs = [r["gate_status"] for r in con.execute(
            "SELECT ev.gate_status FROM evidence ev JOIN relations r ON r.id=ev.relation_id "
            "WHERE r.investigation_id=?", (inv_id,))]
        n_b, n_u, n_x = (gs.count(k) for k in ("belegt", "belegt_unscharf", "unbelegt"))
        new = {
            "n_relations": len(rels), "n_belegt": n_b, "n_unscharf": n_u, "n_unbelegt": n_x,
            "gate_quote": round((n_b + n_u) / len(gs), 3) if gs else None,
            "n_entities": con.execute("SELECT COUNT(*) FROM entities WHERE investigation_id=?",
                                      (inv_id,)).fetchone()[0],
            **graph_metrics(rels),
        }
        row = con.execute("SELECT stats_json FROM investigations WHERE id=?", (inv_id,)).fetchone()
        if row is None:
            raise KeyError(f"Untersuchung {inv_id} nicht gefunden")
        stats = json.loads(row["stats_json"] or "null") or {}
        stats.update(new)
        con.execute("UPDATE investigations SET stats_json=? WHERE id=?",
                    (json.dumps(stats, ensure_ascii=False), inv_id))
        if own:
            con.commit()
        return stats
    finally:
        if own:
            con.close()


def create_step(inv_id: int, question: str, kind: str = "extend", db_path: str | None = None) -> int:
    con = _open(db_path)
    try:
        with con:
            cur = con.execute("INSERT INTO research_steps(investigation_id,question,created_at,kind) VALUES(?,?,?,?)",
                              (inv_id, question, _now(), kind))
        return int(cur.lastrowid)
    finally:
        con.close()


def begin_extend(inv_id: int, question: str, db_path: str | None = None) -> int | None:
    """Setzt eine fertige Untersuchung auf laufend und legt den Schritt an. None, wenn sie nicht fertig ist."""
    con = _open(db_path)
    try:
        with con:
            cur = con.execute(
                "UPDATE investigations SET status='laeuft', step='Erweiterung startet', extending=1, "
                "last_extend_error=NULL WHERE id=? AND status='fertig'", (inv_id,))
            if cur.rowcount == 0:
                return None
            cur = con.execute("INSERT INTO research_steps(investigation_id,question,created_at,kind) VALUES(?,?,?,'extend')",
                              (inv_id, question, _now()))
        return int(cur.lastrowid)
    finally:
        con.close()


def fail_extend(inv_id: int, step_id: int, error: str, db_path: str | None = None) -> None:
    """Erweiterung gescheitert: bestehende Daten bleiben, Status wieder fertig, Fehler im eigenen Feld."""
    con = _open(db_path)
    try:
        with con:
            con.execute("DELETE FROM research_steps WHERE id=? AND kind='extend' AND n_sources_ok IS NULL", (step_id,))
            con.execute("UPDATE investigations SET status='fertig', step='Fertig', extending=0, last_extend_error=? "
                        "WHERE id=?", (str(error)[:1000], inv_id))
    finally:
        con.close()


def finish_extend(inv_id: int, step_id: int, extra_cost: float = 0.0, db_path: str | None = None) -> None:
    """Nach append_result und Auflösung: Kosten des Auflösens addieren, Schritt neu zählen, Status fertig."""
    con = _open(db_path)
    try:
        with con:
            n_new = con.execute("SELECT COUNT(*) FROM relations WHERE investigation_id=? AND step_id=?",
                                (inv_id, step_id)).fetchone()[0]
            con.execute("UPDATE research_steps SET n_new_relations=?, cost_usd=COALESCE(cost_usd,0)+? WHERE id=?",
                        (n_new, extra_cost, step_id))
            con.execute("UPDATE investigations SET status='fertig', step='Fertig', extending=0, "
                        "last_extend_error=NULL, error=NULL WHERE id=?", (inv_id,))
    finally:
        con.close()


def source_urls(inv_id: int, db_path: str | None = None) -> set[str]:
    con = _open(db_path)
    try:
        return {r["url"] for r in con.execute("SELECT url FROM sources WHERE investigation_id=?", (inv_id,))}
    finally:
        con.close()


def add_cost(con: sqlite3.Connection, inv_id: int, cost: float, tokens_in: int = 0, tokens_out: int = 0) -> None:
    """Addiert Kosten zusätzlicher Aufrufe (z. B. Auflösung) auf die Untersuchung und in stats_json."""
    con.execute("UPDATE investigations SET cost_usd=COALESCE(cost_usd,0)+?, tokens_in=COALESCE(tokens_in,0)+?, "
                "tokens_out=COALESCE(tokens_out,0)+? WHERE id=?", (cost, tokens_in, tokens_out, inv_id))
    row = con.execute("SELECT stats_json FROM investigations WHERE id=?", (inv_id,)).fetchone()
    stats = json.loads(row["stats_json"] or "null") or {}
    stats["cost_usd"] = round((stats.get("cost_usd") or 0) + cost, 6)
    tok = stats.setdefault("tokens", {})
    tok["input"] = (tok.get("input") or 0) + tokens_in
    tok["output"] = (tok.get("output") or 0) + tokens_out
    con.execute("UPDATE investigations SET stats_json=? WHERE id=?", (json.dumps(stats, ensure_ascii=False), inv_id))


def append_result(inv_id: int, result, step_id: int, db_path: str | None = None, write_calls: bool = False) -> dict:
    """Hängt ein InvestigationResult an eine bestehende Untersuchung an (Erweiterung).

    Quellen mit bekannter URL entfallen samt Abschnitten und deren Belegen. Entitäten werden über Schlüssel,
    sonst über normalisierte Namen/Aliase auf vorhandene abgebildet (Upsert, Aliase ergänzt). Relationen mit
    gleichem (Subjekt, Prädikat, Objekt) bekommen die neuen Belege, sonst entsteht eine neue Relation mit step_id.
    Alles in einer Transaktion: bei einem Fehler bleibt die Untersuchung unverändert.
    write_calls=False, wenn die Aufrufe schon über CostTracker.on_call protokolliert sind (keine Doppelzählung)."""
    from .normalize import normalize_entity

    con = _open(db_path)
    try:
        with con:
            known_urls = {r["url"] for r in con.execute("SELECT url FROM sources WHERE investigation_id=?", (inv_id,))}
            src_ids: dict[int, int | None] = {}
            n_src_new = n_src_skip = n_ok = 0
            for i, s in enumerate(result.sources):
                if s.url in known_urls:
                    src_ids[i] = None
                    n_src_skip += 1
                    continue
                known_urls.add(s.url)
                cur = con.execute(
                    "INSERT INTO sources(investigation_id,url,title,fetched_at,ok,error,text) VALUES(?,?,?,?,?,?,?)",
                    (inv_id, s.url, s.title, s.fetched_at, 1 if s.ok else 0, s.error, s.text))
                src_ids[i] = int(cur.lastrowid)
                n_src_new += 1
                n_ok += 1 if s.ok else 0
            chunk_ids: dict[int, int | None] = {}
            n_chunks = n_extracted = 0
            for i, c in enumerate(result.chunks):
                sid = src_ids.get(c.source_idx)
                if sid is None:
                    chunk_ids[i] = None
                    continue
                cur = con.execute(
                    "INSERT INTO chunks(investigation_id,source_id,idx,text,embedding,extracted) VALUES(?,?,?,?,?,?)",
                    (inv_id, sid, c.idx, c.text, _vec_to_blob(c.embedding), 1 if c.extracted else 0))
                chunk_ids[i] = int(cur.lastrowid)
                n_chunks += 1
                n_extracted += 1 if c.extracted else 0
            # Entitäten: vorhandene Schlüssel und normalisierte Namen/Aliase
            by_key: dict[str, int] = {}
            by_form: dict[str, int] = {}
            types: dict[int, str] = {}
            for r in con.execute("SELECT id,key,name,type FROM entities WHERE investigation_id=?", (inv_id,)):
                by_key[r["key"]] = r["id"]
                by_form.setdefault(normalize_entity(r["name"] or ""), r["id"])
                types[r["id"]] = r["type"]
            for r in con.execute("SELECT a.entity_id, a.alias FROM aliases a JOIN entities e ON e.id=a.entity_id "
                                 "WHERE e.investigation_id=?", (inv_id,)):
                by_form.setdefault(normalize_entity(r["alias"]), r["entity_id"])
            ent_ids: dict[str, int] = {}
            n_new_ent = 0
            for e in result.entities:
                eid = by_key.get(e.key)
                if eid is None:
                    for form in (normalize_entity(x) for x in [e.name, *e.aliases]):
                        if form in by_form:
                            eid = by_form[form]
                            break
                if eid is None:
                    cur = con.execute("INSERT INTO entities(investigation_id,key,name,type,step_id) VALUES(?,?,?,?,?)",
                                      (inv_id, e.key, e.name, e.type, step_id))
                    eid = int(cur.lastrowid)
                    by_key[e.key] = eid
                    types[eid] = e.type
                    n_new_ent += 1
                elif types.get(eid) == "organisation" and e.type != "organisation":
                    con.execute("UPDATE entities SET type=? WHERE id=?", (e.type, eid))  # Platzhaltertyp ersetzen
                    types[eid] = e.type
                ent_ids[e.key] = eid
                for a in dict.fromkeys([*e.aliases, e.name]):
                    con.execute("INSERT OR IGNORE INTO aliases(entity_id,alias) VALUES(?,?)", (eid, a))
                    by_form.setdefault(normalize_entity(a), eid)
            # Relationen
            existing: dict[tuple[int, str, int], tuple[int, str, str]] = {
                (r["subject_id"], r["predicate"], r["object_id"]): (r["id"], r["status"], r["zeitbezug"])
                for r in con.execute("SELECT id,subject_id,predicate,object_id,status,zeitbezug FROM relations "
                                     "WHERE investigation_id=?", (inv_id,))}
            n_new_rel = 0
            for r in result.relations:
                evs = [(chunk_ids.get(ev.chunk_index), ev) for ev in r.evidences]
                evs = [(cid, ev) for cid, ev in evs if cid is not None]
                if not evs:
                    continue  # alle Belege stammen aus übersprungenen Quellen
                key = (ent_ids[r.subject_key], r.predicate, ent_ids[r.object_key])
                status = best_status([ev.gate_status for _, ev in evs])
                if key in existing:
                    rid, old_status, old_zeit = existing[key]
                    new_status, new_zeit = best_status([old_status, status]), merge_zeitbezug([old_zeit, r.zeitbezug])
                    con.execute("UPDATE relations SET status=?, zeitbezug=? WHERE id=?", (new_status, new_zeit, rid))
                    existing[key] = (rid, new_status, new_zeit)
                else:
                    cur = con.execute(
                        "INSERT INTO relations(investigation_id,subject_id,predicate,object_id,zeitbezug,status,step_id) "
                        "VALUES(?,?,?,?,?,?,?)",
                        (inv_id, key[0], r.predicate, key[2], r.zeitbezug, status, step_id))
                    rid = int(cur.lastrowid)
                    existing[key] = (rid, status, r.zeitbezug)
                    n_new_rel += 1
                for cid, ev in evs:
                    con.execute("INSERT INTO evidence(relation_id,chunk_id,quote,gate_status) VALUES(?,?,?,?)",
                                (rid, cid, ev.quote, ev.gate_status))
            if write_calls:
                log_calls(result.calls, investigation_id=inv_id, con=con)
            # Kosten, Laufzeit, Zähler addieren
            st = result.stats or {}
            tok = st.get("tokens", {})
            row = con.execute("SELECT stats_json FROM investigations WHERE id=?", (inv_id,)).fetchone()
            stats = json.loads(row["stats_json"] or "null") or {}
            stats["cost_usd"] = round((stats.get("cost_usd") or 0) + (st.get("cost_usd") or 0), 6)
            stats["runtime_s"] = round((stats.get("runtime_s") or 0) + (st.get("runtime_s") or 0), 1)
            t = stats.setdefault("tokens", {})
            for k in ("input", "cached", "output"):
                t[k] = (t.get(k) or 0) + (tok.get(k) or 0)
            stats["n_sources_ok"] = (stats.get("n_sources_ok") or 0) + n_ok
            stats["n_chunks"] = (stats.get("n_chunks") or 0) + n_chunks
            stats["n_chunks_extracted"] = (stats.get("n_chunks_extracted") or 0) + n_extracted
            stats["escalations"] = (stats.get("escalations") or 0) + (st.get("escalations") or 0)
            notes = stats.get("notes") or []
            stats["notes"] = notes + [f"Erweiterung (Schritt {step_id}): {n}" for n in result.notes]
            con.execute("UPDATE investigations SET cost_usd=COALESCE(cost_usd,0)+?, tokens_in=COALESCE(tokens_in,0)+?, "
                        "tokens_out=COALESCE(tokens_out,0)+?, runtime_s=COALESCE(runtime_s,0)+?, stats_json=?, "
                        "entities_resolved=0 WHERE id=?",
                        (st.get("cost_usd") or 0, tok.get("input") or 0, tok.get("output") or 0,
                         st.get("runtime_s") or 0, json.dumps(stats, ensure_ascii=False), inv_id))
            con.execute("UPDATE research_steps SET n_sources_ok=?, n_new_relations=?, cost_usd=? WHERE id=?",
                        (n_ok, n_new_rel, st.get("cost_usd") or 0, step_id))
            recompute_stats(inv_id, con=con)
        return {"n_sources_new": n_src_new, "n_sources_skipped": n_src_skip, "n_chunks": n_chunks,
                "n_new_entities": n_new_ent, "n_new_relations": n_new_rel}
    finally:
        con.close()


def mark_done(inv_id: int, db_path: str | None = None) -> None:
    con = _open(db_path)
    try:
        with con:
            con.execute("UPDATE investigations SET status='fertig', step='Fertig', error=NULL WHERE id=?", (inv_id,))
    finally:
        con.close()
