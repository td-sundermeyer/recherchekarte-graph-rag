r"""Baseline: Was sagt ein Sprachmodell OHNE Recherche zu den Fragen der Batterie-Batterie V2,
und wie viel davon deckt sich mit den belegten Kanten der Untersuchung 28?
Aufruf: .venv\Scripts\python -m scripts.baseline   (schreibt scripts/baseline_result.json, Kosten ca. 1 bis 2 Cent)
Ohne API-Aufruf neu auswerten: --reuse (liest Antworten und Aussagen aus der JSON-Datei)."""
from __future__ import annotations

import json
import random
import re
import sys
from pathlib import Path

import httpx
from rapidfuzz import fuzz

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app import db, llm  # noqa: E402
from app.config import get_settings  # noqa: E402
from app.normalize import abbreviation_in_parens, normalize_entity  # noqa: E402
from app.prompts import PREDICATES  # noqa: E402

INV = 28
LIMIT_USD = 0.05
SEED = 42
N_URL_CHECK = 5
OUT = ROOT / "scripts" / "baseline_result.json"
QUESTIONS = ROOT / "scripts" / "questions_batterie_v2.json"

SYS_PLAIN = "Beantworte die Frage zu Unternehmensbeziehungen knapp in Stichpunkten auf Deutsch."
SYS_URL = SYS_PLAIN + " Nenne für jede Aussage eine Quelle mit URL."

PRED_DEFS = """- gehoert_zu: subject is a subsidiary, division or brand of object (subject is the smaller unit).
- besitzt_beteiligung: subject holds a stake in or acquired object.
- liefert_an: subject supplies or produces something FOR object (subject is the supplier).
- kooperiert_mit: subject has a joint venture, partnership or cooperation with object.
- nutzt_technologie: subject uses the technology object.
- produziert: subject produces the product or technology object.
- konkurriert_mit: subject competes with object.
- sonstiges: another explicit, concrete relationship."""

SPLIT_SYSTEM = f"""Split the answer into single relationship statements between two named entities (companies, brands, organisations).
Only statements that name two entities and a relationship. Skip vague statements, general market remarks and numbers without a second entity.
Use the entity names as written in the answer (short form, e.g. "BMW", "CATL"). One statement per pair and relationship.
If the question asks about a relationship and the answer says there is NO relationship, skip it.
predicates:
{PRED_DEFS}
zeitbezug: aktuell = exists now; historisch = the answer says it ended, was in the past ("früher", "bis 2020"); unklar = no indication."""

SPLIT_SCHEMA = {
    "type": "object", "additionalProperties": False, "required": ["statements"],
    "properties": {"statements": {"type": "array", "items": {
        "type": "object", "additionalProperties": False,
        "required": ["subject", "predicate", "object", "zeitbezug"],
        "properties": {
            "subject": {"type": "string"},
            "predicate": {"type": "string", "enum": PREDICATES},
            "object": {"type": "string"},
            "zeitbezug": {"type": "string", "enum": ["aktuell", "historisch", "unklar"]},
        }}}},
}

DIRECTED = {"liefert_an", "besitzt_beteiligung", "gehoert_zu"}
RELATED = {
    frozenset({"liefert_an", "kooperiert_mit"}), frozenset({"liefert_an", "produziert"}),
    frozenset({"besitzt_beteiligung", "kooperiert_mit"}), frozenset({"besitzt_beteiligung", "gehoert_zu"}),
    frozenset({"kooperiert_mit", "sonstiges"}), frozenset({"liefert_an", "sonstiges"}),
    frozenset({"besitzt_beteiligung", "sonstiges"}), frozenset({"gehoert_zu", "sonstiges"}),
}

CAT_OK, CAT_FUZZY, CAT_CONTRA, CAT_NONE = "gedeckt", "unscharf", "widerspricht", "unpruefbar"


def keys_for(ent: dict) -> set[str]:
    ks = set()
    for n in [ent["name"], *ent.get("aliases", [])]:
        k = normalize_entity(n)
        if k:
            ks.add(k)
        ab = abbreviation_in_parens(n)
        if ab:
            ks.add(ab)
    return ks


def same_entity(name: str, ks: set[str]) -> bool:
    k = normalize_entity(name)
    if not k:
        return False
    if k in ks:
        return True
    return len(k) >= 5 and any(len(x) >= 5 and fuzz.ratio(k, x) >= 92 for x in ks)


def classify(st: dict, graph: dict) -> dict:
    """Prüft eine Aussage gegen die Kanten. Gibt Kategorie plus beste passende Kante zurück."""
    ent_keys = {e["id"]: keys_for(e) for e in graph["entities"]}
    best = {"cat": CAT_NONE, "rel": None, "why": "keine Kante mit beiden Namen"}
    rank = {CAT_NONE: 0, CAT_FUZZY: 1, CAT_CONTRA: 2, CAT_OK: 3}
    for r in graph["relations"]:
        if r["status"] == "unbelegt":
            continue
        s_in = same_entity(st["subject"], ent_keys[r["subject_id"]])
        o_in = same_entity(st["object"], ent_keys[r["object_id"]])
        s_rev = same_entity(st["subject"], ent_keys[r["object_id"]])
        o_rev = same_entity(st["object"], ent_keys[r["subject_id"]])
        forward, reverse = s_in and o_in, s_rev and o_rev
        if not (forward or reverse):
            continue
        sp, rp = st["predicate"], r["predicate"]
        same_pred = sp == rp
        related = same_pred or frozenset({sp, rp}) in RELATED
        if not related:
            continue
        cat, why = None, ""
        if reverse and not forward and sp in DIRECTED and rp in DIRECTED and same_pred:
            cat, why = CAT_CONTRA, "Richtung umgekehrt (Beleg: Gegenteil)"
        elif reverse and not forward and sp in DIRECTED and rp in DIRECTED:
            continue
        else:
            zs, zr = st["zeitbezug"], r["zeitbezug"]
            if "unklar" not in (zs, zr) and zs != zr:
                cat, why = CAT_CONTRA, f"Zeitbezug: Modell {zs}, Beleg {zr}"
            elif same_pred and r["status"] == "belegt":
                cat, why = CAT_OK, "Kante belegt"
            else:
                cat, why = CAT_FUZZY, ("Kante unscharf belegt" if same_pred else f"verwandtes Prädikat ({rp})")
        if rank[cat] > rank[best["cat"]]:
            best = {"cat": cat, "why": why, "rel": {
                "id": r["id"], "subject": r["subject_name"], "predicate": rp, "object": r["object_name"],
                "zeitbezug": r["zeitbezug"], "status": r["status"],
                "quote": (r["evidences"][0]["quote"] if r["evidences"] else None),
                "url": (r["evidences"][0]["source_url"] if r["evidences"] else None)}}
    return best


def run_models(tracker) -> list[dict]:
    s = get_settings()
    questions = json.loads(QUESTIONS.read_text(encoding="utf-8"))
    items = []
    for i, (typ, q) in enumerate(questions, 1):
        item = {"nr": i, "typ": typ, "frage": q}
        for variant, system in (("plain", SYS_PLAIN), ("url", SYS_URL)):
            ans, call = llm.text(tracker, s.answer_model, system, q, s.answer_reasoning_effort, f"baseline_{variant}")
            item[variant] = {"antwort": ans, "ok": call.ok}
            data, call = llm.structured(
                tracker, s.extract_model, SPLIT_SYSTEM, f"Frage: {q}\n\nAntwort:\n{ans}", SPLIT_SCHEMA,
                "split", s.extract_reasoning_effort, f"baseline_split_{variant}")
            item[variant]["aussagen"] = (data or {}).get("statements", [])
            print(i, variant, len(item[variant]["aussagen"]), f"{tracker.total_usd:.4f}", flush=True)
        items.append(item)
    return items


def check_urls(items: list[dict]) -> dict:
    urls: list[str] = []
    for it in items:
        for u in re.findall(r"https?://[^\s)\]>\"']+", it["url"]["antwort"]):
            u = u.rstrip(".,;")
            if u not in urls:
                urls.append(u)
    sample = random.Random(SEED).sample(urls, min(N_URL_CHECK, len(urls)))
    results = []
    headers = {"User-Agent": "Mozilla/5.0 (Recherchekarte baseline check)"}
    with httpx.Client(timeout=8, follow_redirects=True, headers=headers) as c:
        for u in sample:
            status, err = None, None
            try:
                status = c.head(u).status_code
                if status >= 400:
                    status = c.get(u).status_code
            except Exception as e:
                err = type(e).__name__
            results.append({"url": u, "status": status, "fehler": err,
                            "erreichbar": status is not None and status < 400})
    return {"gesamt_urls": len(urls), "alle_urls": urls, "stichprobe": results}


def evaluate(items: list[dict]) -> None:
    graph = db.load_investigation(INV, with_relevance=False)
    for it in items:
        for variant in ("plain", "url"):
            for st in it[variant]["aussagen"]:
                st["check"] = classify(st, graph)


def main() -> None:
    reuse = "--reuse" in sys.argv
    if reuse:
        data = json.loads(OUT.read_text(encoding="utf-8"))
        items, urlcheck, cost = data["items"], data["urlcheck"], data["kosten_usd"]
    else:
        tracker = llm.CostTracker(limit_usd=LIMIT_USD)
        items = run_models(tracker)
        db.log_calls(tracker.calls, investigation_id=INV)
        cost = tracker.total_usd
        urlcheck = check_urls(items)
        print(f"Kosten {cost:.4f} USD, {len(tracker.calls)} Calls")
    evaluate(items)
    OUT.write_text(json.dumps({"kosten_usd": cost, "items": items, "urlcheck": urlcheck},
                              ensure_ascii=False, indent=1), encoding="utf-8")
    for variant in ("plain", "url"):
        tot = {CAT_OK: 0, CAT_FUZZY: 0, CAT_CONTRA: 0, CAT_NONE: 0}
        for it in items:
            row = {k: 0 for k in tot}
            for st in it[variant]["aussagen"]:
                row[st["check"]["cat"]] += 1
            for k in tot:
                tot[k] += row[k]
            print(variant, it["nr"], row)
        print(variant, "GESAMT", tot)


if __name__ == "__main__":
    main()
