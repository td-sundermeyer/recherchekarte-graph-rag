r"""Teil B: Modellvergleich Extraktion (nano gegen mini, gleicher Prompt, ohne Eskalation).
Aufruf: .venv\Scripts\python -m scripts.model_compare   (schreibt scripts/model_compare_result.json)"""
from __future__ import annotations

import json
import random
import sys
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app import db, extract, llm  # noqa: E402
from app.config import get_settings  # noqa: E402
from app.normalize import normalize_entity  # noqa: E402

SEED = 42
INVS = (8, 14, 17)
PER_INV = 4
MODELS = ("gpt-5.4-nano", "gpt-5.4-mini")
LIMIT_USD = 0.045
OUT = ROOT / "scripts" / "model_compare_result.json"


def triple(r) -> tuple[str, str, str]:
    return (normalize_entity(r.subject), r.predicate, normalize_entity(r.object))


def sample_chunks() -> list[dict]:
    rng = random.Random(SEED)
    con = db.connect()
    out = []
    try:
        for inv in INVS:
            q = con.execute("SELECT question FROM investigations WHERE id=?", (inv,)).fetchone()[0]
            rows = con.execute(
                "SELECT c.id, c.text, s.title, s.url FROM chunks c JOIN sources s ON s.id=c.source_id "
                "WHERE c.investigation_id=? AND c.extracted=1 ORDER BY c.id", (inv,)).fetchall()
            for r in rng.sample(rows, min(PER_INV, len(rows))):
                out.append(dict(inv=inv, question=q, chunk_id=r[0], text=r[1], title=r[2], url=r[3]))
    finally:
        con.close()
    return out


def main() -> None:
    s = get_settings()
    chunks = sample_chunks()
    tracker = llm.CostTracker(limit_usd=LIMIT_USD)
    res: dict[str, list] = {m: [] for m in MODELS}
    done = 0
    try:
        for c in chunks:
            src = SimpleNamespace(title=c["title"], url=c["url"])
            for m in MODELS:
                n0 = len(tracker.calls)
                ex = extract._run(tracker, s, m, c["question"], src, c["text"])
                call = tracker.calls[n0]
                res[m].append(dict(chunk_id=c["chunk_id"], ok=ex is not None, cost=call.cost_usd,
                                   latency=call.latency_s,
                                   relations=[vars(r) for r in ex.relations] if ex else []))
            done += 1
            print("Abschnitt", done, f"{tracker.total_usd:.4f}", flush=True)
    except llm.BudgetExceeded as e:
        print("Budget erreicht:", e)
    db.log_calls(tracker.calls)
    # nur Abschnitte werten, die beide Modelle durchlaufen haben
    n = min(len(v) for v in res.values())
    summary = {}
    for m in MODELS:
        rows = res[m][:n]
        rels = [r for x in rows for r in x["relations"]]
        cnt = {k: sum(1 for r in rels if r["gate_status"] == k) for k in ("belegt", "belegt_unscharf", "unbelegt")}
        summary[m] = dict(chunks=n, failed=sum(1 for x in rows if not x["ok"]), relations=len(rels), **cnt,
                          gate_quote=(len(rels) - cnt["unbelegt"]) / len(rels) if rels else None,
                          cost=sum(x["cost"] for x in rows), latency_avg=sum(x["latency"] for x in rows) / max(n, 1))
    def tset(m):
        return {(normalize_entity(r["subject"]), r["predicate"], normalize_entity(r["object"]))
                for x in res[m][:n] for r in x["relations"]}
    a, b = tset(MODELS[0]), tset(MODELS[1])
    summary["overlap"] = dict(nano_only=len(a - b), mini_only=len(b - a), both=len(a & b), union=len(a | b))
    # gleiche Tripel, nur Gate-belegte
    def good(m):
        return {(normalize_entity(r["subject"]), r["predicate"], normalize_entity(r["object"]))
                for x in res[m][:n] for r in x["relations"] if r["gate_status"] != "unbelegt"}
    ga, gb = good(MODELS[0]), good(MODELS[1])
    summary["overlap_gate_ok"] = dict(nano_only=len(ga - gb), mini_only=len(gb - ga), both=len(ga & gb), union=len(ga | gb))
    OUT.write_text(json.dumps(dict(summary=summary, raw=res), ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(summary, indent=1))
    print(f"Kosten {tracker.total_usd:.4f} USD, {len(tracker.calls)} Calls")


if __name__ == "__main__":
    main()
