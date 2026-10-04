"""Machbarkeitstest: python -m app.cli "Frage" --sources 10"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

from .pipeline import run_investigation


def _p(msg: str) -> None:
    print(msg, file=sys.stderr, flush=True)


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except Exception:
            pass
    ap = argparse.ArgumentParser(prog="app.cli")
    ap.add_argument("question")
    ap.add_argument("--sources", type=int, default=10)
    ap.add_argument("--urls", nargs="*", default=[])
    ap.add_argument("--urls-file")
    ap.add_argument("--out", default="runs/")
    a = ap.parse_args(argv)

    urls = list(a.urls)
    if a.urls_file:
        for line in Path(a.urls_file).read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#"):
                urls.append(line)

    res = run_investigation(a.question, n_sources=a.sources, urls=urls or None, progress=_p)

    names = {e.key: e.name for e in res.entities}
    print(f"\n{'Status':<16}{'Subjekt':<24}{'Prädikat':<20}{'Objekt':<24}Zitat")
    for r in res.relations:
        q = r.evidences[0].quote.replace("\n", " ")
        q = q if len(q) <= 90 else q[:87] + "..."
        print(
            f"{r.status:<16}{names[r.subject_key][:22]:<24}{r.predicate:<20}"
            f"{names[r.object_key][:22]:<24}{q}"
        )
    print("\nKennzahlen")
    for k, v in res.stats.items():
        print(f"  {k}: {v}")
    for n in res.notes:
        print(f"  Hinweis: {n}")

    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    path = out / f"{datetime.now():%Y%m%d_%H%M%S}.json"
    path.write_text(json.dumps(res.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8")
    _p(f"Ergebnis: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
