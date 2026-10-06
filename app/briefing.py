"""Lagebild (2026-10-06): Analysten-Zusammenfassung einer ganzen Karte mit Belegpflicht.

Deterministisch vorbereitet (Akteure nach Grad, gemeinsame Partner, beste Kanten), das Antwortmodell formuliert.
Aussagen ohne gültigen Kantenverweis verwirft der Code. Ergebnis wird je Kartenstand zwischengespeichert."""
from __future__ import annotations

import hashlib
import json
import re
from itertools import combinations

from . import db, llm
from .answer import check_total_budget
from .config import Settings, get_settings
from .prompts import BRIEFING_PROMPT_VERSION, BRIEFING_SCHEMA, BRIEFING_SYSTEM
from .retrieval import PRED_TEXT, ZEIT_TEXT

MAX_EDGES = 60
MAX_ACTORS = 10
FIRM_TYPES = {"unternehmen", "marke", "organisation"}

_TABLE = """CREATE TABLE IF NOT EXISTS briefings(
  investigation_id INTEGER PRIMARY KEY REFERENCES investigations(id) ON DELETE CASCADE,
  signature TEXT, created_at TEXT, cost_usd REAL, json TEXT)"""


def usable(relations: list[dict]) -> list[dict]:
    """Belegt oder unscharf, nicht verworfen, nicht von Gate 2 als 'trägt nicht' eingestuft (außer bestätigt)."""
    out = []
    for r in relations:
        if r.get("user_decision") == "verworfen" or r["status"] not in ("belegt", "belegt_unscharf"):
            continue
        if r.get("verify_verdict") == "traegt_nicht" and r.get("user_decision") != "bestaetigt":
            continue
        if r["subject_id"] == r["object_id"]:
            continue
        out.append(r)
    return out


def _n_domains(r: dict) -> int:
    doms = set()
    for e in r.get("evidences") or []:
        u = (e.get("source_url") or "").split("//")[-1].split("/")[0].removeprefix("www.")
        if u:
            doms.add(u)
    return max(1, len(doms))


def _score(r: dict) -> tuple:
    v = {"traegt": 2, "teilweise": 1}.get(r.get("verify_verdict") or "", 1)
    return (r.get("user_decision") == "bestaetigt", v, r["status"] == "belegt", _n_domains(r))


def signature(relations: list[dict], model: str = "") -> str:
    """Ändert sich, sobald Kanten, Namen, Urteile, Entscheidungen, Belege, Prompt-Version oder Modell sich ändern
    (Review 06.10.: Zusammenführung benennt um und biegt Kanten um, ohne den Status zu ändern)."""
    key = sorted((r["id"], r["subject_id"], r["object_id"], r.get("subject_name") or "", r.get("object_name") or "",
                  r["predicate"], r.get("zeitbezug") or "", r["status"], r.get("verify_verdict") or "",
                  r.get("user_decision") or "", len(r.get("evidences") or [])) for r in relations)
    raw = json.dumps([BRIEFING_PROMPT_VERSION, model, key], ensure_ascii=False)
    return hashlib.sha1(raw.encode()).hexdigest()[:16]


def _one_line(text: str) -> str:
    return re.sub(r"\s+", " ", text or "").strip()


_WORD = re.compile(r"[\wÄÖÜäöüß&]+")


def _tokens(name: str) -> set[str]:
    return {w.lower() for w in _WORD.findall(name or "") if len(w) >= 3}


def _mentions(text: str, name: str) -> bool:
    """Kommt die Firma (ein markantes Wort ihres Namens) im Satz vor? Groß/klein egal."""
    words = {w.lower() for w in _WORD.findall(text or "")}
    toks = _tokens(name) or {(name or "").lower()}
    return bool(toks & words)


def prepare(data: dict) -> dict:
    """Kontext ohne LLM: Akteure, gemeinsame Partner, ausgewählte Kanten. Gibt auch die erlaubten IDs zurück."""
    ents = {e["id"]: e for e in data["entities"]}
    rels = usable(data["relations"])
    deg: dict[int, int] = {}
    nbrs: dict[int, dict[int, list[int]]] = {}
    for r in rels:
        s, o = r["subject_id"], r["object_id"]
        for a, b in ((s, o), (o, s)):
            deg[a] = deg.get(a, 0) + 1
            nbrs.setdefault(a, {}).setdefault(b, []).append(r["id"])
    firms = [i for i in deg if (ents.get(i) or {}).get("type") in FIRM_TYPES] or list(deg)
    actors = sorted(firms, key=lambda i: (-deg[i], ents[i]["name"].lower()))[:MAX_ACTORS]

    # gemeinsame Partner zwischen Akteuren ohne direkte Kante (die "versteckten" Verbindungen)
    shared = []
    for a, b in combinations(actors, 2):
        if b in nbrs.get(a, {}):
            continue
        common = set(nbrs.get(a, {})) & set(nbrs.get(b, {}))
        if common:
            via = sorted(common, key=lambda c: (-deg.get(c, 0), ents[c]["name"].lower()))[:3]
            eids = sorted({x for c in via for x in nbrs[a][c] + nbrs[b][c]})
            shared.append({"a": a, "b": b, "via": via, "edges": eids})
    shared.sort(key=lambda x: (-len(x["via"]), -deg[x["a"]] - deg[x["b"]]))
    shared = shared[:8]

    # Kanten: erst die der gemeinsamen Partner und der Akteure, dann nach Güte
    must = {e for x in shared for e in x["edges"]}
    ranked = sorted(rels, key=lambda r: (r["id"] not in must,
                                         -(r["subject_id"] in actors) - (r["object_id"] in actors),
                                         tuple(-int(v) for v in _score(r)), r["id"]))
    chosen = ranked[:MAX_EDGES]
    allowed = {r["id"] for r in chosen}
    shared = [x for x in shared if set(x["edges"]) <= allowed]

    def edge_line(r: dict) -> str:
        weak = " | teilweise" if r.get("verify_verdict") == "teilweise" else ""
        zeit = ZEIT_TEXT.get(r.get("zeitbezug") or "unklar", "")
        n = _n_domains(r)
        return (f"[K{r['id']}] {_one_line(r['subject_name'])} {PRED_TEXT.get(r['predicate'], r['predicate'])} "
                f"{_one_line(r['object_name'])}"
                f" | {zeit} | {n} {'Quelle' if n == 1 else 'Quellen'}{weak}")

    lines = [f"Forschungsfrage: {data['investigation']['question']}", "",
             "Akteure mit den meisten belegten Verbindungen:"]
    lines += [f"- {_one_line(ents[i]['name'])} ({deg[i]} Verbindungen)" for i in actors]
    if shared:
        lines += ["", "Gemeinsame Partner (keine direkte Kante zwischen den beiden):"]
        for x in shared:
            via = ", ".join(_one_line(ents[c]["name"]) for c in x["via"])
            refs = ", ".join(f"K{e}" for e in x["edges"])
            lines.append(f"- {_one_line(ents[x['a']]['name'])} und {_one_line(ents[x['b']]['name'])} über {via} ({refs})")
    lines += ["", f"Kanten ({len(chosen)} von {len(rels)} belastbaren):"]
    lines += [edge_line(r) for r in chosen]
    return {"text": "\n".join(lines), "allowed": allowed, "actor_names": [ents[i]["name"] for i in actors],
            "edge_names": {r["id"]: (r["subject_name"], r["object_name"]) for r in chosen},
            "shared_edges": {e for x in shared for e in x["edges"]},
            "n_usable": len(rels), "n_total": len(data["relations"]),
            "entity_by_name": {ents[i]["name"].lower(): i for i in deg}}


def clean(raw: dict, prep: dict) -> dict:
    """Belegpflicht durchsetzen: Verweise filtern, Aussagen ohne Beleg verwerfen, Akteure auf echte Namen prüfen."""
    allowed = prep["allowed"]
    names = prep.get("edge_names") or {}

    def cited(items: list[dict], limit: int, pool: set[int]) -> list[dict]:
        """Nur Verweise auf erlaubte Kanten, deren Subjekt oder Objekt im Satz vorkommt (Review 06.10.:
        sonst konnte eine Aussage beliebige Kanten zitieren). Ohne passenden Verweis fällt die Aussage weg."""
        out = []
        for it in items or []:
            text = (it.get("text") or "").strip()
            edges = [e for e in dict.fromkeys(it.get("edges") or []) if e in pool
                     and (e not in names or _mentions(text, names[e][0]) or _mentions(text, names[e][1]))]
            if edges and text:
                out.append({"text": text, "edges": edges})
        return out[:limit]

    players = []
    for p in raw.get("players") or []:
        eid = prep["entity_by_name"].get((p.get("name") or "").strip().lower())
        if eid is not None and (p.get("role") or "").strip():
            players.append({"name": p["name"].strip(), "entity_id": eid, "role": p["role"].strip()})
    findings = cited(raw.get("findings"), 5, allowed)
    connections = cited(raw.get("connections"), 3, prep.get("shared_edges", allowed))
    return {
        "headline": (raw.get("headline") or "").strip() if findings else "",
        "findings": findings,
        "players": players[:6],
        "connections": connections,
        "gaps": [g.strip() for g in raw.get("gaps") or [] if g and g.strip()][:3],
        "next_questions": [q.strip() for q in raw.get("next_questions") or [] if q and q.strip()][:3],
        "dropped": min(len(raw.get("findings") or []), 5) - len(findings)
                   + min(len(raw.get("connections") or []), 3) - len(connections),
    }


def _cached(con, inv_id: int, sig: str) -> dict | None:
    con.execute(_TABLE)
    row = con.execute("SELECT * FROM briefings WHERE investigation_id=?", (inv_id,)).fetchone()
    if row is None or row["signature"] != sig:
        return None
    out = json.loads(row["json"])
    out.update(cached=True, created_at=row["created_at"], cost_usd=row["cost_usd"])
    return out


def build_briefing(inv_id: int, settings: Settings | None = None, force: bool = False,
                   db_path: str | None = None) -> dict:
    """Lagebild für eine Untersuchung. KeyError, wenn sie fehlt; ValueError, wenn zu wenig belastbare Kanten."""
    settings = settings or get_settings()
    data = db.load_investigation(inv_id, db_path=db_path, with_relevance=False)
    sig = signature(data["relations"], settings.answer_model)
    con = db.connect(db_path)
    try:
        if not force:
            hit = _cached(con, inv_id, sig)
            if hit is not None:
                return hit
    finally:
        con.close()
    prep = prepare(data)
    if prep["n_usable"] < 3:
        raise ValueError("Für ein Lagebild braucht die Karte mindestens drei belastbare Kanten.")
    check_total_budget(settings)
    tracker = llm.CostTracker(settings.max_cost_per_question_usd,
                              on_call=lambda c: db.log_calls([c], investigation_id=inv_id, db_path=db_path))
    raw, call = llm.structured(tracker, settings.answer_model, BRIEFING_SYSTEM, prep["text"], BRIEFING_SCHEMA,
                               "briefing", settings.answer_reasoning_effort, "briefing")
    if raw is None:
        raise RuntimeError(f"Lagebild fehlgeschlagen: {call.error}")
    out = clean(raw, prep)
    if not out["findings"]:
        raise RuntimeError("Das Modell lieferte keine belegte Aussage. Bitte erneut versuchen.")
    out.update(n_usable=prep["n_usable"], n_total=prep["n_total"], prompt_version=BRIEFING_PROMPT_VERSION,
               model=settings.answer_model)
    con = db.connect(db_path)
    try:
        con.execute(_TABLE)
        now = db._now()
        con.execute("INSERT OR REPLACE INTO briefings(investigation_id, signature, created_at, cost_usd, json) "
                    "VALUES (?,?,?,?,?)", (inv_id, sig, now, tracker.total_usd, json.dumps(out, ensure_ascii=False)))
        tk = tracker.tokens()
        db.add_cost(con, inv_id, tracker.total_usd, tk["input"], tk["output"])
        con.commit()
    finally:
        con.close()
    out.update(cached=False, created_at=now, cost_usd=tracker.total_usd)
    return out
