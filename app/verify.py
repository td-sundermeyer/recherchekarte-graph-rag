"""Gate 2: inhaltliche Prüfung der Kanten mit einem günstigen Modell (nano), 2026-10-05.

Zusätzliches Merkmal, ändert den Status nicht (das Gate bleibt deterministisch)."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor

from . import db, llm
from .config import Settings, get_settings
from .prompts import VERIFY_BATCH, VERIFY_SCHEMA, VERIFY_SYSTEM

MAX_WORKERS = 4
VERDICTS = ("traegt", "teilweise", "traegt_nicht")


def format_batch(edges: list[dict]) -> str:
    parts = []
    for e in edges:
        parts.append(f"[id {e['id']}]\nQuote:\n<<<\n{e['quote']}\n>>>\nClaimed edge: subject: {e['subject']} | "
                     f"predicate: {e['predicate']} | object: {e['object']} | zeitbezug: {e['zeitbezug']}")
    return "\n\n".join(parts)


def verify_edges(tracker: llm.CostTracker, model: str, edges: list[dict], effort: str = "low",
                 batch_size: int = VERIFY_BATCH) -> dict[int, dict]:
    """edges: Liste mit id, subject, predicate, object, zeitbezug, quote. Gibt {id: Urteil} zurück.
    Fehlgeschlagene oder fehlende Urteile fehlen im Ergebnis. Budgetende beendet die Schleife still."""
    chunks = [edges[i:i + batch_size] for i in range(0, len(edges), batch_size)]

    def run(chunk: list[dict]) -> dict[int, dict] | None:
        # Fehler eines Batches dürfen die bereits bezahlten Urteile der anderen nicht verwerfen (Review 06.10.)
        try:
            data, _ = llm.structured(tracker, model, VERIFY_SYSTEM, format_batch(chunk), VERIFY_SCHEMA,
                                     "verify", effort, "verify")
        except llm.BudgetExceeded:
            return None
        except Exception:
            return None
        if not isinstance(data, dict):
            return None
        ids = {e["id"] for e in chunk}
        res: dict[int, dict] = {}
        for r in data.get("results") or []:
            if isinstance(r, dict) and r.get("id") in ids and r.get("verdict") in VERDICTS and r["id"] not in res:
                res[r["id"]] = r
        return res

    out: dict[int, dict] = {}
    if not chunks:
        return out
    # Batches parallel (höchstens 4), Ergebnisse in Batch-Reihenfolge zusammengeführt. Budgetende lässt Batches still aus.
    with ThreadPoolExecutor(max_workers=min(MAX_WORKERS, len(chunks))) as pool:
        for res in pool.map(run, chunks):
            if res:
                for k, v in res.items():
                    out.setdefault(k, v)
    return out


def pending_edges(inv_id: int, only_missing: bool = True, db_path: str | None = None) -> list[dict]:
    """Belegte und unscharfe Kanten (verworfene Entscheidungen ausgelassen), bestes Zitat je Kante."""
    con = db.connect(db_path)
    try:
        rows = con.execute(
            "SELECT r.id, es.name AS subject, r.predicate, eo.name AS object, r.zeitbezug, ev.quote, ev.gate_status "
            "FROM relations r JOIN entities es ON es.id=r.subject_id JOIN entities eo ON eo.id=r.object_id "
            "JOIN evidence ev ON ev.relation_id=r.id "
            "WHERE r.investigation_id=? AND r.status IN ('belegt','belegt_unscharf') "
            "AND COALESCE(r.user_decision,'')<>'verworfen' "
            + ("AND r.verify_verdict IS NULL " if only_missing else "") + "ORDER BY r.id, ev.id", (inv_id,)).fetchall()
    finally:
        con.close()
    best: dict[int, dict] = {}
    for r in rows:
        cur = best.get(r["id"])
        if cur is None or (r["gate_status"] == "belegt" and cur["gate_status"] != "belegt"):
            best[r["id"]] = dict(r)
    return [best[k] for k in sorted(best)]


def verify_investigation(inv_id: int, settings: Settings | None = None, only_missing: bool = True,
                         db_path: str | None = None) -> dict:
    """Prüft alle Kanten ohne Urteil und schreibt verify_*. Eigener Kostenzähler, Aufrufe werden protokolliert
    und die Kosten auf die Untersuchung addiert. Gibt Verteilung und Kosten zurück."""
    settings = settings or get_settings()
    db.init_db(db_path)
    from .answer import check_total_budget
    check_total_budget(settings)  # auch in Pipeline und Tiefenrunden (Review 06.10.)
    edges = pending_edges(inv_id, only_missing, db_path)
    tracker = llm.CostTracker(settings.max_cost_per_investigation_usd,
                              on_call=lambda c: db.log_calls([c], investigation_id=inv_id, db_path=db_path))
    res = verify_edges(tracker, settings.verify_model, edges, settings.verify_reasoning_effort) if edges else {}
    con = db.connect(db_path)
    try:
        for rid, r in res.items():
            con.execute("UPDATE relations SET verify_verdict=?, verify_issue=?, verify_note=? WHERE id=?",
                        (r["verdict"], r.get("issue") or "keins", (r.get("note") or "")[:300], rid))
        if tracker.calls:
            tk = tracker.tokens()
            db.add_cost(con, inv_id, tracker.total_usd, tk["input"], tk["output"])
        con.commit()
    finally:
        con.close()
    dist = {v: 0 for v in VERDICTS}
    for r in res.values():
        dist[r["verdict"]] += 1
    return {"checked": len(res), "pending": len(edges), "failed": len(edges) - len(res),
            "distribution": dist, "cost_usd": tracker.total_usd,
            "budget_hit": tracker.total_usd >= tracker.limit_usd * 0.98 if tracker.limit_usd else False}


def verify_safely(inv_id: int, settings: Settings | None = None, db_path: str | None = None) -> dict | None:
    """Wie verify_investigation, aber ohne Ausnahme und nur bei VERIFY=1."""
    settings = settings or get_settings()
    if not settings.verify:
        return None
    try:
        return verify_investigation(inv_id, settings, db_path=db_path)
    except Exception:
        return None
