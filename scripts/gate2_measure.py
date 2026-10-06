r"""Gate 2 gegen den KI-Richter messen. Aufruf: .venv\Scripts\python -m scripts.gate2_measure [low|medium] ...
Schreibt scripts/gate2_result.json (je Aufwand ein Eintrag)."""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app import db, llm  # noqa: E402
from app.config import get_settings  # noqa: E402
from app.verify import verify_edges  # noqa: E402

OUT = ROOT / "scripts" / "gate2_result.json"


def main() -> None:
    efforts = sys.argv[1:] or ["low"]
    s = get_settings()
    edges = [e for e in json.loads((ROOT / "scripts" / "judge_result.json").read_text(encoding="utf-8"))
             if e.get("urteil")]
    items = [dict(id=e["relation_id"], subject=e["subject"], predicate=e["predicate"], object=e["object"],
                  zeitbezug=e["zeitbezug"], quote=e["quote"]) for e in edges]
    result = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
    for eff in efforts:
        tr = llm.CostTracker(limit_usd=0.04)
        res = verify_edges(tr, s.extract_model, items, eff)
        db.log_calls(tr.calls)
        rows = []
        for e in edges:
            r = res.get(e["relation_id"])
            rows.append(dict(relation_id=e["relation_id"], status=e["status"], judge=e["urteil"]["traegt"],
                             judge_fehler=e["urteil"]["fehler"], nano=r and r["verdict"], issue=r and r["issue"],
                             suggested=r and r["suggested_predicate"], note=r and r["note"]))
        result[eff] = dict(cost=tr.total_usd, calls=len(tr.calls), rows=rows)
        print(eff, f"{tr.total_usd:.5f} USD", len(res), "von", len(items))
        m = Counter((r["judge"], r["nano"]) for r in rows)
        for j in ("ja", "teilweise", "nein"):
            print(j, {v: m[(j, v)] for v in ("traegt", "teilweise", "traegt_nicht", None)})
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
