"""CLI: python -m app.cli run|ask|list|export|import|costs|resolve|extend"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

from . import db


def _p(msg: str) -> None:
    print(msg, file=sys.stderr, flush=True)


def _cut(s: str, n: int) -> str:
    s = (s or "").replace("\n", " ")
    return s if len(s) <= n else s[: n - 3] + "..."


def cmd_run(a) -> int:
    from .answer import TotalBudgetExceeded
    from .pipeline import run_and_store

    urls = list(a.urls)
    if a.urls_file:
        for line in Path(a.urls_file).read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#"):
                urls.append(line)
    try:
        inv_id = run_and_store(a.question, n_sources=a.sources, urls=urls or None, progress=_p, depth=a.depth)
    except TotalBudgetExceeded as e:
        print(f"Abbruch: {e}", file=sys.stderr)
        return 2
    data = db.load_investigation(inv_id, with_relevance=False)
    print(f"\n{'Status':<16}{'Subjekt':<24}{'Prädikat':<20}{'Objekt':<24}Zitat")
    for r in data["relations"]:
        q = _cut(r["evidences"][0]["quote"], 90) if r["evidences"] else ""
        print(f"{r['status']:<16}{r['subject_name'][:22]:<24}{r['predicate']:<20}{r['object_name'][:22]:<24}{q}")
    inv = data["investigation"]
    print("\nKennzahlen")
    for k, v in (inv["stats"] or {}).items():
        if k != "notes":
            print(f"  {k}: {v}")
    for n in (inv["stats"] or {}).get("notes", []):
        print(f"  Hinweis: {n}")
    print(f"\nUntersuchung-ID: {inv_id}")

    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    path = out / f"{datetime.now():%Y%m%d_%H%M%S}.json"
    path.write_text(json.dumps(db.export_investigation(inv_id), ensure_ascii=False, indent=2), encoding="utf-8")
    _p(f"Ergebnis: {path}")
    return 0


def cmd_ask(a) -> int:
    from .answer import TotalBudgetExceeded, answer_question

    modes = ["rag", "graph"] if a.mode == "both" else [a.mode]
    for m in modes:
        try:
            r = answer_question(a.id, a.question, m)
        except TotalBudgetExceeded as e:
            print(f"Abbruch: {e}", file=sys.stderr)
            return 2
        print(f"\n=== Modus: {m} ===")
        print(r["answer"])
        note = "" if m == "rag" or r["graph_used"] else " (keine Entität in der Frage erkannt, nur Vektorteil)"
        print(f"\ncontext_ids ({len(r['context_ids'])}): {', '.join(r['context_ids'])}{note}")
        if r.get("paths"):
            print("Pfade (Relation-IDs): " + " | ".join("K" + "-K".join(str(x) for x in p) for p in r["paths"]))
        print(f"Kosten: {r['cost_usd']:.5f} USD, Latenz: {r['latency_s']:.1f} s, "
              f"Tokens: {r['tokens_in']} ein / {r['tokens_out']} aus")
    return 0


def cmd_list(a) -> int:
    rows = db.list_investigations()
    print(f"{'ID':<5}{'Datum':<17}{'Status':<9}{'Kanten':<8}{'Kosten':<10}Frage")
    for r in rows:
        cost = f"{r['cost_usd']:.4f}" if r["cost_usd"] is not None else "-"
        print(f"{r['id']:<5}{(r['created_at'] or '')[:16].replace('T', ' '):<17}{r['status']:<9}"
              f"{r['n_relations']:<8}{cost:<10}{_cut(r['question'], 60)}")
    return 0


def cmd_export(a) -> int:
    data = db.export_investigation(a.id)
    Path(a.file).write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    print(f"Exportiert nach {a.file}")
    return 0


def cmd_import(a) -> int:
    data = json.loads(Path(a.file).read_text(encoding="utf-8"))
    new_id = db.import_investigation(data)
    print(f"Importiert als Untersuchung {new_id}")
    if not data["investigation"].get("entities_resolved"):
        from .resolve import resolve_safely
        r = resolve_safely(new_id)
        if r:
            print(f"Namen zusammengeführt: {r['entities_before']} -> {r['entities_after']} Entitäten")
    return 0


def cmd_resolve(a) -> int:
    from .resolve import resolve_investigation

    if a.id == "all":
        ids = [r["id"] for r in db.list_investigations() if r["status"] == "fertig"]
    else:
        ids = [int(a.id)]
    total = 0.0
    for i in ids:
        r = resolve_investigation(i, use_llm=not a.no_llm)
        total += r["cost_usd"]
        print(f"Untersuchung {i}: {r['entities_before']} -> {r['entities_after']} Entitäten "
              f"({r['merges']} Merges, {r['self_loops_removed']} Selbstschleifen, "
              f"{r['duplicate_relations_merged']} doppelte Relationen), LLM {'ja' if r['llm_used'] else 'nein'}, "
              f"Kosten {r['cost_usd']:.5f} USD")
        if a.verbose:
            for g in sorted(r["groups"], key=lambda g: -len(g["members"]))[:a.top]:
                print(f"  [{g['source']}] {g['name']}: " + " | ".join(g["members"]))
    print(f"Gesamtkosten Auflösung: {total:.5f} USD")
    return 0


def cmd_verify(a) -> int:
    from .verify import verify_investigation

    if a.id == "all":
        ids = [r["id"] for r in db.list_investigations() if r["status"] == "fertig"]
    else:
        ids = [int(a.id)]
    total = 0.0
    for i in ids:
        r = verify_investigation(i, only_missing=not a.redo)
        total += r["cost_usd"]
        d = r["distribution"]
        print(f"Untersuchung {i}: {r['checked']} von {r['pending']} Kanten geprüft: trägt {d['traegt']}, "
              f"teilweise {d['teilweise']}, trägt nicht {d['traegt_nicht']}, fehlgeschlagen {r['failed']}, "
              f"Kosten {r['cost_usd']:.5f} USD")
    print(f"Gesamtkosten Prüfung: {total:.5f} USD")
    return 0


def cmd_extend(a) -> int:
    from .answer import TotalBudgetExceeded
    from .pipeline import extend_and_store

    step_id = db.begin_extend(a.id, a.question)
    if step_id is None:
        print("Untersuchung nicht gefunden oder nicht fertig.", file=sys.stderr)
        return 2
    before = db.load_investigation(a.id, with_relevance=False)
    try:
        info = extend_and_store(a.id, step_id, a.question, n_sources=a.sources, progress=_p)
    except TotalBudgetExceeded as e:
        print(f"Abbruch: {e}", file=sys.stderr)
        return 2
    after = db.load_investigation(a.id, with_relevance=False)
    print(f"\nErweitert (Schritt {step_id}): {info}")
    print(f"Kanten: {len(before['relations'])} -> {len(after['relations'])}, "
          f"Entitäten: {len(before['entities'])} -> {len(after['entities'])}")
    sb, sa = before["investigation"]["stats"] or {}, after["investigation"]["stats"] or {}
    for k in ("n_components", "largest_component_share"):
        print(f"{k}: {sb.get(k)} -> {sa.get(k)}")
    new_ents = [e["name"] for e in after["entities"] if e["step_id"] == step_id]
    print(f"Neue Knoten (step_id {step_id}): {len(new_ents)}: " + ", ".join(new_ents[:40]))
    return 0


def cmd_costs(a) -> int:
    rows = db.costs_breakdown()
    print(f"{'Zweck':<20}{'Modell':<26}{'Aufrufe':<9}{'Tokens ein':<12}{'Tokens aus':<12}USD")
    for r in rows:
        print(f"{r['purpose']:<20}{r['model']:<26}{r['n']:<9}{r['tokens_in'] or 0:<12}"
              f"{r['tokens_out'] or 0:<12}{r['cost_usd'] or 0:.5f}")
    print(f"\nGesamt: {db.total_cost_usd():.5f} USD")
    return 0


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except Exception:
            pass
    ap = argparse.ArgumentParser(prog="app.cli")
    sub = ap.add_subparsers(dest="cmd", required=True)

    r = sub.add_parser("run", help="Untersuchung starten und speichern")
    r.add_argument("question")
    r.add_argument("--sources", type=int, default=10)
    r.add_argument("--urls", nargs="*", default=[])
    r.add_argument("--urls-file")
    r.add_argument("--depth", type=int, choices=[1, 2, 3], default=1, help="1 schnell, 3 gründlich")
    r.add_argument("--out", default="runs/")
    r.set_defaults(fn=cmd_run)

    q = sub.add_parser("ask", help="Frage zu einer Untersuchung")
    q.add_argument("id", type=int)
    q.add_argument("question")
    q.add_argument("--mode", choices=["rag", "graph", "both"], default="both")
    q.set_defaults(fn=cmd_ask)

    sub.add_parser("list", help="Untersuchungen auflisten").set_defaults(fn=cmd_list)

    e = sub.add_parser("export")
    e.add_argument("id", type=int)
    e.add_argument("file")
    e.set_defaults(fn=cmd_export)

    i = sub.add_parser("import")
    i.add_argument("file")
    i.set_defaults(fn=cmd_import)

    sub.add_parser("costs", help="Gesamtkosten nach Zweck und Modell").set_defaults(fn=cmd_costs)

    rs = sub.add_parser("resolve", help="Entitäten zusammenführen (id oder all)")
    rs.add_argument("id")
    rs.add_argument("--no-llm", action="store_true", help="nur deterministisch")
    rs.add_argument("-v", "--verbose", action="store_true", help="größte Merge-Gruppen ausgeben")
    rs.add_argument("--top", type=int, default=15)
    rs.set_defaults(fn=cmd_resolve)

    vf = sub.add_parser("verify", help="Gate 2: Kanten inhaltlich prüfen (id oder all)")
    vf.add_argument("id")
    vf.add_argument("--redo", action="store_true", help="auch Kanten mit vorhandenem Urteil neu prüfen")
    vf.set_defaults(fn=cmd_verify)

    ex = sub.add_parser("extend", help="Untersuchung um eine weitere Frage erweitern")
    ex.add_argument("id", type=int)
    ex.add_argument("question")
    ex.add_argument("--sources", type=int, default=10)
    ex.set_defaults(fn=cmd_extend)

    a = ap.parse_args(argv)
    return a.fn(a)


if __name__ == "__main__":
    raise SystemExit(main())
