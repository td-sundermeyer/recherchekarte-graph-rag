r"""Teil C: Prompt V4 gegen V3 (Extraktion mit nano, gleiche 12 Abschnitte wie model_compare).
V3-Rohdaten werden aus model_compare_result.json übernommen (gleiches Modell, gleicher Prompt, gleiche
Abschnitte), um das Kostenlimit einzuhalten. V4 wird neu extrahiert. Bewertet wird vom Richter aus judge.py.
Aufruf: .venv\Scripts\python -m scripts.prompt_compare   (schreibt scripts/prompt_compare_result.json)"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app import db, extract, llm  # noqa: E402
from app.config import get_settings  # noqa: E402
from app.prompts import EXTRACT_SYSTEM_V4  # noqa: E402
from scripts import judge  # noqa: E402
from scripts.model_compare import sample_chunks  # noqa: E402

MODEL = "gpt-5.4-nano"
LIMIT_USD = 0.058
OUT = ROOT / "scripts" / "prompt_compare_result.json"
V3_SRC = ROOT / "scripts" / "model_compare_result.json"


def key(r: dict) -> tuple:
    return (r["subject"], r["predicate"], r["object"], r["zeitbezug"], r["quote"])


def judge_one(tracker, s, r: dict):
    user = (f"Quote:\n<<<\n{r['quote']}\n>>>\n\nClaimed edge:\nsubject: {r['subject']}\n"
            f"predicate: {r['predicate']}\nobject: {r['object']}\nzeitbezug: {r['zeitbezug']}")
    data, _ = llm.structured(tracker, s.answer_model, judge.JUDGE_SYSTEM, user, judge.SCHEMA, "judge",
                             "medium", "judge")
    return data


def main() -> None:
    s = get_settings()
    chunks = sample_chunks()
    v3 = json.loads(V3_SRC.read_text(encoding="utf-8"))["raw"][MODEL]
    assert [c["chunk_id"] for c in chunks] == [x["chunk_id"] for x in v3]
    tracker = llm.CostTracker(limit_usd=LIMIT_USD)
    raw = {"V3": v3, "V4": []}
    ext_cost = 0.0
    extract.EXTRACT_SYSTEM = EXTRACT_SYSTEM_V4
    try:
        for c in chunks:
            src = SimpleNamespace(title=c["title"], url=c["url"])
            n0 = len(tracker.calls)
            ex = extract._run(tracker, s, MODEL, c["question"], src, c["text"])
            call = tracker.calls[n0]
            ext_cost += call.cost_usd
            raw["V4"].append(dict(chunk_id=c["chunk_id"], ok=ex is not None, cost=call.cost_usd,
                                  relations=[vars(r) for r in ex.relations] if ex else []))
            print("Abschnitt", len(raw["V4"]), f"{tracker.total_usd:.4f}", flush=True)
    except llm.BudgetExceeded as e:
        print("Budget erreicht:", e)
    # vorhandene Urteile aus judge_result.json wiederverwenden (gleicher Richter, gleiche Kante)
    cache: dict[tuple, dict] = {}
    for e in json.loads(judge.OUT.read_text(encoding="utf-8")):
        if e.get("urteil"):
            cache[key(e)] = e["urteil"]
    judged: dict[tuple, dict] = {}
    todo = []
    for v in ("V3", "V4"):
        for x in raw[v]:
            for r in x["relations"]:
                if r["gate_status"] in ("belegt", "belegt_unscharf"):
                    k = key(r)
                    if k in cache:
                        judged[k] = cache[k]
                    elif k not in [t[0] for t in todo]:
                        todo.append((k, r))
    reused = len(judged)
    try:
        for k, r in todo:
            judged[k] = judge_one(tracker, s, r)
            print("Urteil", len(judged), f"{tracker.total_usd:.4f}", flush=True)
    except llm.BudgetExceeded as e:
        print("Budget erreicht beim Richter:", e)
    db.log_calls(tracker.calls)
    summary = {}
    for v in ("V3", "V4"):
        rels = [r for x in raw[v] for r in x["relations"]]
        ok = [r for r in rels if r["gate_status"] in ("belegt", "belegt_unscharf")]
        for r in ok:
            r["urteil"] = judged.get(key(r))
        urt = [r["urteil"]["traegt"] for r in ok if r["urteil"]]
        bel = [r["urteil"]["traegt"] for r in ok if r["gate_status"] == "belegt" and r["urteil"]]
        summary[v] = dict(
            relationen=len(rels), belegt=sum(r["gate_status"] == "belegt" for r in rels),
            unscharf=sum(r["gate_status"] == "belegt_unscharf" for r in rels),
            bewertet=len(urt), bewertet_belegt=len(bel),
            ja_unter_belegt=bel.count("ja"),
            ja=urt.count("ja"), teilweise=urt.count("teilweise"), nein=urt.count("nein"),
            extraktion_usd=(ext_cost if v == "V4" else sum(x["cost"] for x in raw[v])))
    summary["richter_usd"] = tracker.total_usd - ext_cost
    summary["urteile_neu"] = len(todo)
    summary["urteile_wiederverwendet"] = reused
    summary["gesamt_usd_dieser_lauf"] = tracker.total_usd
    OUT.write_text(json.dumps(dict(summary=summary, raw=raw), ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
