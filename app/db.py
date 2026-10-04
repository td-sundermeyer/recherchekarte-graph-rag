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
  runtime_s REAL, prompt_version TEXT, error TEXT, stats_json TEXT);
CREATE TABLE IF NOT EXISTS sources(
  id INTEGER PRIMARY KEY, investigation_id INTEGER NOT NULL REFERENCES investigations(id) ON DELETE CASCADE,
  url TEXT, title TEXT, fetched_at TEXT, ok INTEGER, error TEXT, text TEXT);
CREATE TABLE IF NOT EXISTS chunks(
  id INTEGER PRIMARY KEY, investigation_id INTEGER NOT NULL REFERENCES investigations(id) ON DELETE CASCADE,
  source_id INTEGER NOT NULL REFERENCES sources(id) ON DELETE CASCADE,
  idx INTEGER, text TEXT, embedding BLOB, extracted INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS entities(
  id INTEGER PRIMARY KEY, investigation_id INTEGER NOT NULL REFERENCES investigations(id) ON DELETE CASCADE,
  key TEXT NOT NULL, name TEXT, type TEXT, UNIQUE(investigation_id, key));
CREATE TABLE IF NOT EXISTS aliases(
  id INTEGER PRIMARY KEY, entity_id INTEGER NOT NULL REFERENCES entities(id) ON DELETE CASCADE,
  alias TEXT NOT NULL, UNIQUE(entity_id, alias));
CREATE TABLE IF NOT EXISTS relations(
  id INTEGER PRIMARY KEY, investigation_id INTEGER NOT NULL REFERENCES investigations(id) ON DELETE CASCADE,
  subject_id INTEGER NOT NULL REFERENCES entities(id) ON DELETE CASCADE, predicate TEXT,
  object_id INTEGER NOT NULL REFERENCES entities(id) ON DELETE CASCADE,
  zeitbezug TEXT, status TEXT, user_decision TEXT NULL);
CREATE TABLE IF NOT EXISTS evidence(
  id INTEGER PRIMARY KEY, relation_id INTEGER NOT NULL REFERENCES relations(id) ON DELETE CASCADE,
  chunk_id INTEGER NOT NULL REFERENCES chunks(id) ON DELETE CASCADE, quote TEXT, gate_status TEXT);
CREATE TABLE IF NOT EXISTS questions(
  id INTEGER PRIMARY KEY, investigation_id INTEGER NOT NULL REFERENCES investigations(id) ON DELETE CASCADE,
  question TEXT, mode TEXT, answer TEXT, context_ids TEXT, model TEXT, tokens_in INTEGER,
  tokens_out INTEGER, cost_usd REAL, latency_s REAL, created_at TEXT);
CREATE TABLE IF NOT EXISTS llm_calls(
  id INTEGER PRIMARY KEY, investigation_id INTEGER, question_id INTEGER, purpose TEXT, model TEXT,
  input_tokens INTEGER, cached_tokens INTEGER, output_tokens INTEGER, cost_usd REAL, latency_s REAL,
  ok INTEGER, error TEXT, created_at TEXT);
CREATE INDEX IF NOT EXISTS ix_chunks_inv ON chunks(investigation_id);
CREATE INDEX IF NOT EXISTS ix_rel_inv ON relations(investigation_id);
CREATE INDEX IF NOT EXISTS ix_ev_rel ON evidence(relation_id);
"""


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


def init_db(db_path: str | None = None) -> None:
    con = connect(db_path)
    try:
        con.executescript(SCHEMA)
        con.commit()
    finally:
        con.close()


def _open(db_path: str | None = None) -> sqlite3.Connection:
    init_db(db_path)
    return connect(db_path)


def _vec_to_blob(v) -> bytes | None:
    return None if v is None else np.asarray(v, dtype=np.float32).tobytes()


def _blob_to_vec(b) -> np.ndarray | None:
    return None if b is None else np.frombuffer(b, dtype=np.float32).copy()


def create_investigation(question: str, n_sources: int, db_path: str | None = None) -> int:
    con = _open(db_path)
    try:
        cur = con.execute(
            "INSERT INTO investigations(question,n_sources,status,step,created_at) VALUES(?,?,?,?,?)",
            (question, n_sources, "laeuft", "Start", _now()),
        )
        con.commit()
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
        cur = con.execute(
            "UPDATE investigations SET status='fehler', error='Abgebrochen (Server-Neustart)', finished_at=? "
            "WHERE status='laeuft'", (_now(),))
        con.commit()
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


def save_result(inv_id: int, result, db_path: str | None = None, write_calls: bool = True) -> None:
    """Schreibt ein InvestigationResult. Quellen-/Chunk-Indizes werden auf DB-IDs abgebildet.

    write_calls=False, wenn die Aufrufe schon einzeln protokolliert wurden (CostTracker.on_call)."""
    con = _open(db_path)
    try:
        with con:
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
                    "INSERT INTO entities(investigation_id,key,name,type) VALUES(?,?,?,?)",
                    (inv_id, e.key, e.name, e.type),
                )
                ent_ids[e.key] = int(cur.lastrowid)
                for a in dict.fromkeys(e.aliases):
                    con.execute("INSERT OR IGNORE INTO aliases(entity_id,alias) VALUES(?,?)", (ent_ids[e.key], a))
            for r in result.relations:
                cur = con.execute(
                    "INSERT INTO relations(investigation_id,subject_id,predicate,object_id,zeitbezug,status) "
                    "VALUES(?,?,?,?,?,?)",
                    (inv_id, ent_ids[r.subject_key], r.predicate, ent_ids[r.object_key], r.zeitbezug, r.status),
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
                "UPDATE investigations SET status='fertig', step='Fertig', finished_at=?, cost_usd=?, tokens_in=?, "
                "tokens_out=?, runtime_s=?, prompt_version=?, stats_json=?, error=NULL WHERE id=?",
                (_now(), st.get("cost_usd"), tok.get("input"), tok.get("output"), st.get("runtime_s"),
                 st.get("prompt_version"), json.dumps({**st, "notes": result.notes}, ensure_ascii=False), inv_id),
            )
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


def load_investigation(inv_id: int, db_path: str | None = None) -> dict:
    con = _open(db_path)
    try:
        inv = con.execute("SELECT * FROM investigations WHERE id=?", (inv_id,)).fetchone()
        if inv is None:
            raise KeyError(f"Untersuchung {inv_id} nicht gefunden")
        inv_d = dict(inv)
        inv_d["stats"] = json.loads(inv_d.pop("stats_json") or "null")
        sources = [dict(r) for r in con.execute(
            "SELECT id,investigation_id,url,title,fetched_at,ok,error FROM sources WHERE investigation_id=? ORDER BY id",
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
            questions.append(d)
        from .conflicts import find_conflicts
        conflicts = [{"a": a, "b": b, "grund": g} for a, b, g in find_conflicts(relations)]
        return {"investigation": inv_d, "sources": sources, "entities": entities,
                "relations": relations, "questions": questions, "conflicts": conflicts}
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
                  db_path: str | None = None) -> int:
    con = _open(db_path)
    try:
        cur = con.execute(
            "INSERT INTO questions(investigation_id,question,mode,answer,context_ids,model,tokens_in,tokens_out,"
            "cost_usd,latency_s,created_at) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
            (inv_id, question, mode, answer, json.dumps(context_ids), model, tokens_in, tokens_out,
             cost_usd, latency_s, _now()))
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
            "evidence": _rows(con, "SELECT ev.* FROM evidence ev JOIN relations r ON r.id=ev.relation_id "
                                   "WHERE r.investigation_id=? ORDER BY ev.id", (inv_id,)),
            "questions": _rows(con, "SELECT * FROM questions WHERE investigation_id=? ORDER BY id", (inv_id,)),
            "llm_calls": _rows(con, "SELECT * FROM llm_calls WHERE investigation_id=? ORDER BY id", (inv_id,)),
        }
    finally:
        con.close()


def _remap_context(raw: str | None, rmap: dict[int, int], cmap: dict[int, int]) -> str:
    out = []
    for cid in json.loads(raw or "[]"):
        kind, num = cid[0], int(cid[1:])
        m = rmap if kind == "K" else cmap
        out.append(f"{kind}{m.get(num, num)}")
    return json.dumps(out)


INVESTIGATION_COLS = ("question", "n_sources", "status", "step", "created_at", "finished_at", "cost_usd",
                      "tokens_in", "tokens_out", "runtime_s", "prompt_version", "error", "stats_json")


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
                cur = con.execute("INSERT INTO entities(investigation_id,key,name,type) VALUES(?,?,?,?)",
                                  (new_inv, e["key"], e["name"], e["type"]))
                emap[e["id"]] = int(cur.lastrowid)
            for a in data["aliases"]:
                con.execute("INSERT OR IGNORE INTO aliases(entity_id,alias) VALUES(?,?)",
                            (emap[a["entity_id"]], a["alias"]))
            rmap: dict[int, int] = {}
            for r in data["relations"]:
                cur = con.execute(
                    "INSERT INTO relations(investigation_id,subject_id,predicate,object_id,zeitbezug,status,"
                    "user_decision) VALUES(?,?,?,?,?,?,?)",
                    (new_inv, emap[r["subject_id"]], r["predicate"], emap[r["object_id"]], r["zeitbezug"],
                     r["status"], r.get("user_decision")))
                rmap[r["id"]] = int(cur.lastrowid)
            for ev in data["evidence"]:
                con.execute("INSERT INTO evidence(relation_id,chunk_id,quote,gate_status) VALUES(?,?,?,?)",
                            (rmap[ev["relation_id"]], cmap[ev["chunk_id"]], ev["quote"], ev["gate_status"]))
            qmap: dict[int, int] = {}
            for q in data.get("questions", []):
                cur = con.execute(
                    "INSERT INTO questions(investigation_id,question,mode,answer,context_ids,model,tokens_in,"
                    "tokens_out,cost_usd,latency_s,created_at) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                    (new_inv, q["question"], q["mode"], q["answer"], _remap_context(q["context_ids"], rmap, cmap),
                     q["model"], q["tokens_in"], q["tokens_out"], q["cost_usd"], q["latency_s"], q["created_at"]))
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
