r"""Extraktion V3 gegen V5, nano gegen mini, auf denselben Abschnitten; Gate 2 (nano, medium) bewertet.
2026-10-06, Anlass: Küchen-Untersuchung live mit 30 von 59 Kanten "trägt nicht" (Begriffe statt Firmen,
Aufzählungen als Konkurrenz, Personen). Aufruf:
.venv\Scripts\python -m scripts.extract_compare "Frage" [n_quellen] [limit_usd]"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app import db, extract, llm, pipeline, verify  # noqa: E402
from app.config import get_settings  # noqa: E402
from app.prompts import EXTRACT_SYSTEM_V3, EXTRACT_SYSTEM_V5  # noqa: E402

COMPANY_TYPES = {"unternehmen", "marke", "organisation"}


def main() -> None:
    q = sys.argv[1]
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 15
    limit = float(sys.argv[3]) if len(sys.argv) > 3 else 0.15
    s = get_settings()
    tracker = llm.CostTracker(limit_usd=limit)
    res = pipeline.run_investigation(q, n_sources=n, settings=s, tracker=tracker)
    base_cost = tracker.total_usd
    chunks = [c for c in res.chunks if c.extracted]
    print(f"Basis: {len(res.sources)} Quellen, {len(chunks)} Abschnitte, {base_cost:.4f} USD", flush=True)
    variants = [("nano V3", s.extract_model, EXTRACT_SYSTEM_V3), ("nano V5", s.extract_model, EXTRACT_SYSTEM_V5),
                ("mini V3", s.escalate_model, EXTRACT_SYSTEM_V3), ("mini V5", s.escalate_model, EXTRACT_SYSTEM_V5)]
    only = [v.strip() for v in __import__("os").environ.get("VARIANTS", "").split(",") if v.strip()]
    if only:
        variants = [v for v in variants if v[0] in only]
    out = {"question": q, "summary": {}, "raw": {}}
    for name, model, prompt in variants:
        extract.EXTRACT_SYSTEM = prompt
        c0 = tracker.total_usd
        rels, types = [], {}
        try:
            for c in chunks:
                src = res.sources[c.source_idx]
                ex = extract._run(tracker, s, model, q, SimpleNamespace(title=src.title, url=src.url), c.text)
                if ex is None:
                    continue
                for e in ex.entities:
                    types[e["name"]] = e["type"]
                rels += [vars(r) for r in ex.relations]
        except llm.BudgetExceeded:
            print("Budget erreicht bei", name)
            break
        ext_cost = tracker.total_usd - c0
        ok = [dict(r, id=i) for i, r in enumerate(rels) if r["gate_status"] != "unbelegt"]
        c1 = tracker.total_usd
        verdicts = verify.verify_edges(tracker, s.verify_model, ok, s.verify_reasoning_effort)
        for r in ok:
            v = verdicts.get(r["id"]) or {}
            r["verdict"], r["issue"] = v.get("verdict"), v.get("issue")
        cnt = lambda k: sum(r["verdict"] == k for r in ok)  # noqa: E731
        firm = [r for r in ok if r["verdict"] == "traegt" and types.get(r["subject"]) in COMPANY_TYPES
                and types.get(r["object"]) in COMPANY_TYPES]
        out["summary"][name] = dict(relationen=len(rels), gate_ok=len(ok), traegt=cnt("traegt"),
                                    teilweise=cnt("teilweise"), traegt_nicht=cnt("traegt_nicht"),
                                    traegt_firma_firma=len(firm),
                                    extraktion_usd=round(ext_cost, 4), verify_usd=round(tracker.total_usd - c1, 4))
        out["raw"][name] = ok
        print(name, out["summary"][name], flush=True)
    out["basis_usd"] = round(base_cost, 4)
    out["gesamt_usd"] = round(tracker.total_usd, 4)
    db.log_calls(tracker.calls)
    p = ROOT / "scripts" / __import__("os").environ.get("OUT", "extract_compare_result.json")
    p.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(out["summary"], ensure_ascii=False, indent=1), "\ngesamt", out["gesamt_usd"])


if __name__ == "__main__":
    main()
