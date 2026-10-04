r"""Teil A: semantische Stichprobe. KI-Richter prüft, ob das Zitat die Kante inhaltlich trägt.
Aufruf: .venv\Scripts\python -m scripts.judge   (schreibt scripts/judge_result.json)"""
from __future__ import annotations

import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app import db, llm  # noqa: E402
from app.config import get_settings  # noqa: E402

SEED = 42
INVS = (8, 14, 17)
PER_INV = (13, 13, 14)
LIMIT_USD = 0.05
OUT = ROOT / "scripts" / "judge_result.json"

PREDICATE_DEFS = """- gehoert_zu: subject is a subsidiary, division or brand of object. Subject is always the SMALLER unit (never the parent as subject).
- besitzt_beteiligung: subject holds a stake in or acquired object.
- liefert_an: subject supplies or produces something FOR object.
- kooperiert_mit: subject has a joint venture, partnership or cooperation with object.
- nutzt_technologie: subject uses the technology object.
- produziert: subject produces the product or technology object (object is a product or technology, never a company).
- konkurriert_mit: the text says subject competes with object.
- sonstiges: another explicit, concrete relationship verb.
zeitbezug: aktuell = relationship exists now (a past start date is still aktuell unless the text says it ended); historisch = the text says it ended, was cancelled, sold or abandoned; unklar = no indication."""

JUDGE_SYSTEM = f"""You are a strict reviewer of a relationship graph. You get ONE quote from a source text and a claimed edge (subject, predicate, object, zeitbezug).
Judge only from the quote, with no world knowledge: does the quote itself support the edge?
Predicate definitions used by the graph:
{PREDICATE_DEFS}

Output:
- traegt: "ja" (quote clearly supports predicate, direction and time reference), "teilweise" (relationship exists but predicate is too strong/vague, or one aspect is doubtful), "nein" (quote does not support it).
- fehler: "keiner" if traegt is ja, otherwise the main error: falsches_praedikat, falsche_richtung, falscher_zeitbezug, entitaet_falsch (a name is wrong or only matched by accident), nicht_belegt (quote says nothing about this relationship).
- begruendung: one short sentence in German."""

SCHEMA = {
    "type": "object", "additionalProperties": False,
    "required": ["traegt", "fehler", "begruendung"],
    "properties": {
        "traegt": {"type": "string", "enum": ["ja", "teilweise", "nein"]},
        "fehler": {"type": "string", "enum": ["keiner", "falsches_praedikat", "falsche_richtung",
                                              "falscher_zeitbezug", "entitaet_falsch", "nicht_belegt"]},
        "begruendung": {"type": "string"},
    },
}


def sample_edges() -> list[dict]:
    rng = random.Random(SEED)
    con = db.connect()
    out: list[dict] = []
    try:
        for inv, n in zip(INVS, PER_INV):
            rows = con.execute(
                "SELECT r.id, es.name, r.predicate, eo.name, r.zeitbezug, r.status, "
                "ev.quote, ev.gate_status "
                "FROM relations r JOIN entities es ON es.id=r.subject_id JOIN entities eo ON eo.id=r.object_id "
                "JOIN evidence ev ON ev.relation_id=r.id "
                "WHERE r.investigation_id=? AND r.status IN ('belegt','belegt_unscharf') ORDER BY r.id, ev.id",
                (inv,),
            ).fetchall()
            best: dict[int, tuple] = {}
            for row in rows:  # bestes Zitat: belegt vor belegt_unscharf
                cur = best.get(row[0])
                if cur is None or (row[7] == "belegt" and cur[7] != "belegt"):
                    best[row[0]] = tuple(row)
            ids = sorted(best)
            pick = rng.sample(ids, min(n, len(ids)))
            for rid in pick:
                r = best[rid]
                out.append(dict(inv=inv, relation_id=r[0], subject=r[1], predicate=r[2], object=r[3],
                                zeitbezug=r[4], status=r[5], quote=r[6]))
    finally:
        con.close()
    return out


def main() -> None:
    s = get_settings()
    edges = sample_edges()
    tracker = llm.CostTracker(limit_usd=LIMIT_USD)
    for i, e in enumerate(edges, 1):
        user = (f"Quote:\n<<<\n{e['quote']}\n>>>\n\nClaimed edge:\nsubject: {e['subject']}\n"
                f"predicate: {e['predicate']}\nobject: {e['object']}\nzeitbezug: {e['zeitbezug']}")
        try:
            data, call = llm.structured(tracker, s.answer_model, JUDGE_SYSTEM, user, SCHEMA, "judge",
                                        "medium", "judge")
        except llm.BudgetExceeded as ex:
            print("Budget erreicht:", ex)
            break
        e["urteil"] = data
        print(i, e["inv"], e["predicate"], "->", (data or {}).get("traegt"), f"{tracker.total_usd:.4f}", flush=True)
    db.log_calls(tracker.calls)
    OUT.write_text(json.dumps(edges, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Kosten {tracker.total_usd:.4f} USD, {len(tracker.calls)} Calls")


if __name__ == "__main__":
    main()
