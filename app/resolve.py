"""Entitätsauflösung: dieselbe Organisation unter mehreren Namen zu einem Knoten zusammenführen.

Entscheidung 2026-10-05: Die Karte zerfiel in Inseln, weil "Volkswagen Aktiengesellschaft", "Volkswagen",
"Volkswagen-Konzern" und "VW" getrennte Knoten waren. Erst deterministisch (Schlüssel, Klammer-Abkürzung,
Aliase), dann ein LLM-Aufruf für Kürzel und Sprachvarianten. Alles in einer Transaktion.
"""
from __future__ import annotations

import logging

from . import db, llm
from .config import Settings, get_settings
from .normalize import LEGAL_FORMS, abbreviation_in_parens, normalize_entity
from .prompts import RESOLVE_SCHEMA, RESOLVE_SYSTEM

log = logging.getLogger("recherchekarte")

# Typ der Zielentität: spezifisch schlägt allgemein, "organisation" ist nur Platzhalter
TYPE_RANK = {"unternehmen": 5, "marke": 4, "produkt": 3, "technologie": 3, "organisation": 2, "person_sonstiges": 1}
MAX_BLOCK = 300  # Namen je LLM-Aufruf
MAX_GROUP = 12  # größere LLM-Gruppen gelten als Fehlgriff und werden verworfen
RESOLVE_BUDGET_USD = 0.05
ORG_LIKE = {"unternehmen", "marke", "organisation"}


# 2026-10-06 (R-V3): Beschreibungswörter, die einen Namen nicht zu einer anderen Einheit machen. "PowerCo battery
# subsidiary" ist PowerCo, "Valencia plant" ist "Valencia". Ortsnamen und Firmenzusätze (Salzgitter, Energy, China)
# stehen bewusst nicht hier: "PowerCo Salzgitter" (Werk) bleibt getrennt von PowerCo.
DESCRIPTOR_WORDS = {"plant", "factory", "venture", "joint", "subsidiary", "battery", "site", "facility"}
MIN_BASE_CHARS = 5


class _UF:
    def __init__(self, n: int):
        self.p = list(range(n))

    def find(self, x: int) -> int:
        while self.p[x] != x:
            self.p[x] = self.p[self.p[x]]
            x = self.p[x]
        return x

    def union(self, a: int, b: int) -> None:
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.p[max(ra, rb)] = min(ra, rb)

    def groups(self) -> list[list[int]]:
        out: dict[int, list[int]] = {}
        for i in range(len(self.p)):
            out.setdefault(self.find(i), []).append(i)
        return [g for g in out.values() if len(g) > 1]


def _forms(e: dict) -> set[str]:
    out = set()
    for n in [e["name"], *e.get("aliases", [])]:
        f = normalize_entity(n or "")
        if len(f) >= 2 and f not in LEGAL_FORMS:
            out.add(f)
    return out


def _descriptor_pairs(ents: list[dict], strong: dict[str, list[int]]) -> list[tuple[int, int]]:
    """Paare (kurz, lang): Der lange Name besteht aus dem kurzen (mindestens MIN_BASE_CHARS Zeichen, am Anfang)
    plus nur Beschreibungswörtern, beide haben denselben Typ. Der kurze Name muss selbst als Entität vorkommen."""
    out: list[tuple[int, int]] = []
    for g, long_idx in strong.items():
        toks = g.split(" ")
        for k in range(1, len(toks)):
            base = " ".join(toks[:k])
            if len(base) < MIN_BASE_CHARS or base not in strong or not set(toks[k:]) <= DESCRIPTOR_WORDS:
                continue
            for i in strong[base]:
                out.extend((i, j) for j in long_idx if ents[i]["type"] == ents[j]["type"])
    return out


def deterministic_groups(ents: list[dict]) -> list[list[int]]:
    """Gruppen von Indizes in ents. Gleicher Schlüssel oder Alias (normalisiert), Klammer-Abkürzung
    nur gegen die Namensformen anderer Entitäten (zwei fremde "(ABC)" verschmelzen nicht miteinander)."""
    uf = _UF(len(ents))
    strong: dict[str, list[int]] = {}
    forms = [_forms(e) for e in ents]
    for i, fs in enumerate(forms):
        for f in fs:
            strong.setdefault(f, []).append(i)
    for idxs in strong.values():
        for j in idxs[1:]:
            uf.union(idxs[0], j)
    for i, j in _descriptor_pairs(ents, strong):
        uf.union(i, j)
    for i, e in enumerate(ents):
        for n in [e["name"], *e.get("aliases", [])]:
            ab = abbreviation_in_parens(n or "")
            if ab and ab in strong:
                for j in strong[ab]:
                    uf.union(i, j)
    return uf.groups()


def _display(name: str) -> str:
    """Name ohne Klammerzusatz, soweit etwas übrig bleibt."""
    import re
    base = re.sub(r"\s*\([^)]*\)", "", name or "").strip()
    return base or (name or "").strip()


def pick_name(members: list[dict]) -> str:
    """Kürzester sinnvoller Name (mindestens 3 Zeichen, ohne Klammerzusatz). Gleichstand: meiste Kanten."""
    cands = [(_display(m["name"]), m.get("n_edges", 0)) for m in members]
    ok = [c for c in cands if len(c[0]) >= 3] or cands
    return min(ok, key=lambda c: (len(c[0]), -c[1]))[0]


def pick_type(members: list[dict]) -> str:
    return max((m["type"] for m in members), key=lambda t: TYPE_RANK.get(t, 0))


def _earliest_step(vals: list[int | None]) -> int | None:
    return None if any(v is None for v in vals) else min(vals)


def _tokens(name: str) -> list[str]:
    return normalize_entity(name or "").split(" ")


def _diverge(a: list[str], b: list[str]) -> bool:
    """Gleicher erster Begriff, aber keiner der beiden ist Anfang des anderen: Geschwister wie "LG Chem" und
    "LG Energy Solution" (verschiedene Firmen), im Gegensatz zu "Mercedes" und "Mercedes Benz"."""
    n = min(len(a), len(b))
    return len(a) > 1 and len(b) > 1 and a[0] == b[0] and a[:n] != b[:n]


def guard_llm_group(names: list[str], universe: list[str]) -> list[str] | None:
    """Prüft eine LLM-Gruppe (2026-10-06, R-V3, Fund: Lauf fasste "LG", "LG Chem" und "LG Energy Solution"
    zusammen). 1) Ein einzelner Begriff, der in der Liste Erstwort mehrerer verschiedener Geschwister ist
    ("LG" neben LG Chem und LG Energy Solution), ist mehrdeutig und fliegt aus der Gruppe. 2) Bleiben Geschwister
    in der Gruppe, wird die ganze Gruppe verworfen (None). Sonst die bereinigte Namensliste (mindestens 2)."""
    toks = [_tokens(n) for n in universe]

    def ambiguous(t: list[str]) -> bool:
        sibs = [x for x in toks if len(x) > 1 and x[0] == t[0]]
        return any(_diverge(x, y) for i, x in enumerate(sibs) for y in sibs[i + 1:])

    kept = [n for n in names if len(_tokens(n)) > 1 or not ambiguous(_tokens(n))]
    # 3) Name = anderer Name der Gruppe plus ein Begriff, der selbst eine Entität ist (meist ein Ort):
    # "PowerCo Salzgitter" neben "PowerCo" und "Salzgitter" ist ein Werk, keine Namensvariante.
    known = {" ".join(t) for t in toks}
    gt0 = {n: _tokens(n) for n in kept}
    kept = [n for n in kept
            if not any(len(o) < len(gt0[n]) and gt0[n][:len(o)] == o and " ".join(gt0[n][len(o):]) in known
                       for m, o in gt0.items() if m != n)]
    gt = [_tokens(n) for n in kept]
    if any(_diverge(a, b) for i, a in enumerate(gt) for b in gt[i + 1:]):
        return None
    return kept if len(kept) >= 2 else None


def _llm_groups(tracker, settings: Settings, units: list[dict]) -> tuple[list[tuple[str, list[int]]], bool]:
    """units: dicts mit name, type. Rückgabe ([(canonical, [Unit-Indizes])], alle_Aufrufe_ok)."""
    by_name: dict[str, int] = {}
    for i, u in enumerate(units):
        by_name.setdefault(u["name"], i)
    order = sorted(by_name.values(), key=lambda i: (units[i]["type"] not in ORG_LIKE, units[i]["name"].lower()))
    blocks = [order[k:k + MAX_BLOCK] for k in range(0, len(order), MAX_BLOCK)] or [[]]
    out: list[tuple[str, list[int]]] = []
    all_ok = True
    used: set[int] = set()
    for block in blocks:
        if len(block) < 2:
            continue
        user = "Entities (name | type):\n" + "\n".join(f"- {units[i]['name']} | {units[i]['type']}" for i in block)
        try:
            data, call = llm.structured(tracker, settings.extract_model, RESOLVE_SYSTEM, user, RESOLVE_SCHEMA,
                                        "entity_groups", settings.extract_reasoning_effort, "resolve")
        except llm.BudgetExceeded:
            return out, False
        if not call.ok or not data:
            all_ok = False
            continue
        allowed = {units[i]["name"] for i in block}
        for g in data.get("groups", []):
            idx: list[int] = []
            for m in g.get("members", []):
                if m in allowed and by_name[m] not in used and by_name[m] not in idx:
                    idx.append(by_name[m])
            if len(idx) < 2 or len(idx) > MAX_GROUP:
                continue
            kept = guard_llm_group([units[i]["name"] for i in idx], [units[i]["name"] for i in block])
            if kept is None:
                log.info("LLM-Gruppe verworfen (verschiedene Firmen oder mehrdeutiger Name): %s",
                         [units[i]["name"] for i in idx])
                continue
            idx = [i for i in idx if units[i]["name"] in kept]
            used.update(idx)
            canonical = g.get("canonical") if g.get("canonical") in {units[i]["name"] for i in idx} else ""
            out.append((canonical, idx))
    return out, all_ok


def resolve_investigation(inv_id: int, tracker: "llm.CostTracker | None" = None, use_llm: bool = True,
                          db_path: str | None = None, settings: Settings | None = None) -> dict:
    """Führt Entitäten einer Untersuchung zusammen. Gibt Statistik zurück (vorher/nachher, Merges, Kosten).

    entities_resolved wird 1, außer der LLM-Teil war gewollt und ist gescheitert (dann versucht es der
    Serverstart später noch einmal; das deterministische Ergebnis bleibt gespeichert)."""
    settings = settings or get_settings()
    con = db._open(db_path)
    try:
        if con.execute("SELECT 1 FROM investigations WHERE id=?", (inv_id,)).fetchone() is None:
            raise KeyError(f"Untersuchung {inv_id} nicht gefunden")
        ents = [dict(r) for r in con.execute(
            "SELECT id,key,name,type,step_id FROM entities WHERE investigation_id=? ORDER BY id", (inv_id,))]
        alias_map: dict[int, list[str]] = {}
        for r in con.execute("SELECT a.entity_id, a.alias FROM aliases a JOIN entities e ON e.id=a.entity_id "
                             "WHERE e.investigation_id=? ORDER BY a.id", (inv_id,)):
            alias_map.setdefault(r["entity_id"], []).append(r["alias"])
        n_edges: dict[int, int] = {}
        for r in con.execute("SELECT subject_id, object_id FROM relations WHERE investigation_id=?", (inv_id,)):
            for n in (r["subject_id"], r["object_id"]):
                n_edges[n] = n_edges.get(n, 0) + 1
        for e in ents:
            e["aliases"] = alias_map.get(e["id"], [])
            e["n_edges"] = n_edges.get(e["id"], 0)
    finally:
        con.close()
    n_before = len(ents)

    # a) deterministisch
    det = deterministic_groups(ents)
    in_det = {i for g in det for i in g}
    units: list[dict] = []  # Einheit = deterministische Gruppe oder Einzelentität (Indizes in ents)
    for g in det:
        mem = [ents[i] for i in g]
        units.append({"idx": g, "name": pick_name(mem), "type": pick_type(mem), "det": True})
    for i, e in enumerate(ents):
        if i not in in_det:
            units.append({"idx": [i], "name": _display(e["name"]), "type": e["type"], "det": False})

    # b) LLM
    own_tracker = tracker is None
    if own_tracker:
        tracker = llm.CostTracker(RESOLVE_BUDGET_USD,
                                  on_call=lambda c: db.log_calls([c], investigation_id=inv_id, db_path=db_path))
    start_calls = len(tracker.calls)
    llm_used = llm_ok = False
    llm_groups: list[tuple[str, list[int]]] = []
    if use_llm and len(units) > 1:
        try:
            if db.total_cost_usd(db_path) >= settings.max_total_cost_usd:
                log.warning("Gesamtbudget erreicht, Auflösung nur deterministisch")
            else:
                llm_used = True
                llm_groups, llm_ok = _llm_groups(tracker, settings, units)
        except Exception as e:  # LLM-Fehler darf die deterministische Auflösung nicht verhindern
            log.warning("Auflösung per LLM fehlgeschlagen: %s", llm.safe_error(e))
            llm_ok = False

    # Endgruppen: (Entitätsindizes, canonical, Quelle)
    merge_groups: list[tuple[list[int], str, str]] = []
    in_llm: set[int] = set()
    for canonical, uidx in llm_groups:
        in_llm.update(uidx)
        merge_groups.append(([i for u in uidx for i in units[u]["idx"]], canonical, "llm"))
    for u, unit in enumerate(units):
        if unit["det"] and u not in in_llm:
            merge_groups.append((unit["idx"], "", "det"))

    # c) und d) in einer Transaktion
    con = db._open(db_path)
    merges_info: list[dict] = []
    try:
        with con:
            by_id = {e["id"]: e for e in ents}
            for idxs, canonical, source in merge_groups:
                members = [ents[i] for i in idxs]
                target = max(members, key=lambda e: (e["n_edges"], -len(e["name"]), -e["id"]))
                name = canonical.strip() or pick_name(members)
                others = [m["id"] for m in members if m["id"] != target["id"]]
                all_aliases = dict.fromkeys(
                    [a for m in members for a in [m["name"], *m["aliases"]] if a] + [name])
                for a in all_aliases:
                    con.execute("INSERT OR IGNORE INTO aliases(entity_id,alias) VALUES(?,?)", (target["id"], a))
                marks = ",".join("?" * len(others))
                con.execute(f"UPDATE relations SET subject_id=? WHERE subject_id IN ({marks})", (target["id"], *others))
                con.execute(f"UPDATE relations SET object_id=? WHERE object_id IN ({marks})", (target["id"], *others))
                con.execute(f"DELETE FROM entities WHERE id IN ({marks})", others)
                con.execute("UPDATE entities SET name=?, type=?, step_id=? WHERE id=?",
                            (name, pick_type(members), _earliest_step([m["step_id"] for m in members]), target["id"]))
                merges_info.append({"name": name, "source": source, "members": [m["name"] for m in members]})
                by_id[target["id"]]["name"] = name
            n_loops = con.execute("DELETE FROM relations WHERE investigation_id=? AND subject_id=object_id",
                                  (inv_id,)).rowcount
            n_dups = _merge_duplicate_relations(con, inv_id)
            _reset_keys(con, inv_id)
            n_after = con.execute("SELECT COUNT(*) FROM entities WHERE investigation_id=?", (inv_id,)).fetchone()[0]
            calls = tracker.calls[start_calls:]
            cost = sum(c.cost_usd for c in calls)
            if calls:
                db.add_cost(con, inv_id, cost, sum(c.input_tokens for c in calls), sum(c.output_tokens for c in calls))
            db.recompute_stats(inv_id, con=con)
            flag = 0 if (use_llm and llm_used and not llm_ok) else 1
            con.execute("UPDATE investigations SET entities_resolved=? WHERE id=?", (flag, inv_id))
    finally:
        con.close()
    return {"entities_before": n_before, "entities_after": n_after, "merges": n_before - n_after,
            "groups": merges_info, "self_loops_removed": n_loops, "duplicate_relations_merged": n_dups,
            "llm_used": llm_used, "llm_ok": llm_ok, "cost_usd": round(cost, 6)}


def _merge_duplicate_relations(con, inv_id: int) -> int:
    """Relationen mit gleichem (Subjekt, Prädikat, Objekt) zusammenlegen. Gibt Zahl entfernter Relationen zurück."""
    rows = [dict(r) for r in con.execute(
        "SELECT id,subject_id,predicate,object_id,zeitbezug,status,user_decision,step_id FROM relations "
        "WHERE investigation_id=? ORDER BY id", (inv_id,))]
    groups: dict[tuple, list[dict]] = {}
    for r in rows:
        groups.setdefault((r["subject_id"], r["predicate"], r["object_id"]), []).append(r)
    removed = 0
    for grp in groups.values():
        if len(grp) < 2:
            continue
        keep, dups = grp[0], grp[1:]
        marks = ",".join("?" * len(dups))
        dup_ids = [d["id"] for d in dups]
        con.execute(f"UPDATE evidence SET relation_id=? WHERE relation_id IN ({marks})", (keep["id"], *dup_ids))
        con.execute(f"DELETE FROM relations WHERE id IN ({marks})", dup_ids)
        # gleiche Stelle (Abschnitt + Zitat) nur einmal, mit dem besten Gate-Status
        best: dict[tuple, dict] = {}
        for ev in (dict(r) for r in con.execute(
                "SELECT id,chunk_id,quote,gate_status FROM evidence WHERE relation_id=? ORDER BY id", (keep["id"],))):
            k = (ev["chunk_id"], ev["quote"])
            if k not in best or db.GATE_RANK.get(ev["gate_status"], 0) > db.GATE_RANK.get(best[k]["gate_status"], 0):
                if k in best:
                    con.execute("DELETE FROM evidence WHERE id=?", (best[k]["id"],))
                best[k] = ev
            else:
                con.execute("DELETE FROM evidence WHERE id=?", (ev["id"],))
        gates = [ev["gate_status"] for ev in best.values()]
        status = db.best_status(gates or [g["status"] for g in grp])
        decision = next((g["user_decision"] for g in grp if g["user_decision"]), None)
        con.execute("UPDATE relations SET status=?, zeitbezug=?, user_decision=?, step_id=? WHERE id=?",
                    (status, db.merge_zeitbezug([g["zeitbezug"] for g in grp]), decision,
                     _earliest_step([g["step_id"] for g in grp]), keep["id"]))
        removed += len(dups)
    return removed


def _reset_keys(con, inv_id: int) -> None:
    """Schlüssel aller Entitäten nach den neuen Regeln neu setzen (UNIQUE: erst Platzhalter, dann Zielwerte)."""
    rows = [dict(r) for r in con.execute("SELECT id,name FROM entities WHERE investigation_id=? ORDER BY id", (inv_id,))]
    con.execute("UPDATE entities SET key='~tmp~' || id WHERE investigation_id=?", (inv_id,))
    taken: set[str] = set()
    for r in rows:
        key = normalize_entity(r["name"] or "") or f"entity {r['id']}"
        if key in taken:
            key = f"{key} #{r['id']}"
        taken.add(key)
        con.execute("UPDATE entities SET key=? WHERE id=?", (key, r["id"]))


def resolve_safely(inv_id: int, db_path: str | None = None, settings: Settings | None = None) -> dict | None:
    """Für Import und Serverstart: mit LLM versuchen, bei Fehler nur deterministisch, nie eine Ausnahme."""
    try:
        return resolve_investigation(inv_id, use_llm=True, db_path=db_path, settings=settings)
    except Exception as e:
        log.warning("Auflösung %s fehlgeschlagen (%s), versuche deterministisch", inv_id, llm.safe_error(e))
    try:
        return resolve_investigation(inv_id, use_llm=False, db_path=db_path, settings=settings)
    except Exception as e:
        log.warning("Deterministische Auflösung %s fehlgeschlagen: %s", inv_id, llm.safe_error(e))
        return None


def unresolved_ids(db_path: str | None = None) -> list[int]:
    con = db._open(db_path)
    try:
        return [r["id"] for r in con.execute(
            "SELECT id FROM investigations WHERE status='fertig' AND COALESCE(entities_resolved,0)=0 ORDER BY id")]
    finally:
        con.close()
