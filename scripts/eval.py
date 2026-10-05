"""Vorläufige Auswertung RAG gegen Graph. Aufruf: python -m scripts.eval <investigation_id>
Schreibt docs/eval.md (überschreibt). Der Abschnitt Beobachtungen wird danach von Hand ergänzt."""
from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app import db  # noqa: E402
from app.answer import answer_question  # noqa: E402
from app.config import get_settings  # noqa: E402
from app.retrieval import _path_line  # noqa: E402

QUESTIONS: list[tuple[str, str]] = [
    ("Direkte Beziehung", "Welche Zellhersteller beliefern BMW?"),
    ("Mehrere Stationen", "Welche Autohersteller teilen sich einen Zulieferer?"),
    ("Keine belegte Beziehung", "Beliefert Svolt Tesla?"),
    ("Historisch gegen aktuell", "Was ist aus Northvolt geworden und für welche Autohersteller sollte Northvolt Zwei produzieren?"),
    ("Folgefrage auf den Bestand", "Welche Tochterfirmen von Autoherstellern produzieren selbst Batterien?"),
]
MODES = ("rag", "graph")
OUT = ROOT / "docs" / "eval.md"


def quote(text: str) -> str:
    return "\n".join("> " + line if line.strip() else ">" for line in text.strip().splitlines())


def main(inv_id: int, questions=None, out=None) -> None:
    questions = questions or QUESTIONS
    out = out or OUT
    s = get_settings()
    data = db.load_investigation(inv_id)
    inv = data["investigation"]
    st = inv.get("stats") or {}
    by_id = {r["id"]: r for r in data["relations"]}
    results = []
    for i, (typ, frage) in enumerate(questions, 1):
        row = {}
        for mode in MODES:
            row[mode] = answer_question(inv_id, frage, mode, s)
            print(f"Frage {i} {mode}: {row[mode]['cost_usd']*100:.3f} Cent", flush=True)
        results.append((i, typ, frage, row))

    L = ["# Auswertung RAG gegen Graph (vorläufig)", "",
         f"- Datum: {date.today().isoformat()}",
         f"- Untersuchung: {inv_id}",
         f"- Untersuchungsfrage: {inv['question']}",
         f"- Kennzahlen: {sum(1 for x in data['sources'] if x['ok'])} von {len(data['sources'])} Quellen gelesen, {st.get('n_chunks')} Abschnitte, "
         f"{len(data['entities'])} Entitäten, {st.get('n_relations')} Kanten "
         f"(belegt {st.get('n_belegt')}, unscharf {st.get('n_unscharf')}, unbelegt {st.get('n_unbelegt')}), "
         f"Gate-Zitatquote {st.get('gate_quote')}",
         f"- Modelle: Extraktion {s.extract_model}, Eskalation {s.escalate_model}, Antwort {s.answer_model}, Embedding {s.embed_model}",
         f"- Antwort-Prompt-Version: {results[0][3]['rag']['prompt_version']}",
         "- Status: vorläufig, Demo-Thema steht noch nicht fest. Spalte „Korrekt? (Dorian)“ füllt Dorian aus.", ""]
    for i, typ, frage, row in results:
        L += [f"## Frage {i}: {typ}", "", f"**Frage:** {frage}", ""]
        for mode in MODES:
            r = row[mode]
            L += [f"### {mode.upper() if mode == 'rag' else 'Graph'}", "", quote(r["answer"]), "",
                  f"- Kontexte: {len(r['context_ids'])}",
                  f"- context_ids: {', '.join(r['context_ids']) or 'keine'}",
                  f"- Pfade: {len(r.get('paths') or [])}",
                  f"- Tokens ein/aus: {r['tokens_in']} / {r['tokens_out']}",
                  f"- Kosten: {r['cost_usd']*100:.3f} Cent",
                  f"- Latenz: {r['latency_s']:.1f} s", ""]
            for n, p in enumerate(r.get("paths") or [], 1):
                L.insert(len(L) - 1, f"  - {_path_line(n, p, by_id, None)}")
    L += ["## Übersicht", "",
          "| Nr | Typ | Modus | #Kontexte | #Pfade | Tokens ein/aus | Cent | Latenz s | Korrekt? (Dorian) |",
          "|---|---|---|---|---|---|---|---|---|"]
    tot = {m: [0, 0, 0, 0.0, 0.0] for m in MODES}
    for i, typ, frage, row in results:
        for mode in MODES:
            r = row[mode]
            L.append(f"| {i} | {typ} | {mode} | {len(r['context_ids'])} | {len(r.get('paths') or [])} | {r['tokens_in']}/{r['tokens_out']} | "
                     f"{r['cost_usd']*100:.3f} | {r['latency_s']:.1f} | |")
            t = tot[mode]
            t[0] += len(r["context_ids"]); t[1] += r["tokens_in"]; t[2] += r["tokens_out"]
            t[3] += r["cost_usd"] * 100; t[4] += r["latency_s"]
    n = len(results)
    L += ["", "| Modus | Summe Cent | Mittel Kontexte | Mittel Tokens ein | Mittel Tokens aus | Mittel Cent | Mittel Latenz s |",
          "|---|---|---|---|---|---|---|"]
    for mode in MODES:
        t = tot[mode]
        L.append(f"| {mode} | {t[3]:.3f} | {t[0]/n:.1f} | {t[1]/n:.0f} | {t[2]/n:.0f} | {t[3]/n:.3f} | {t[4]/n:.1f} |")
    L += ["", f"Gesamtkosten dieses Laufs: {sum(t[3] for t in tot.values()):.3f} Cent", "",
          "## Beobachtungen (automatisch, vorläufig)", "", "(folgt)", ""]
    out.write_text("\n".join(L), encoding="utf-8")
    print("geschrieben:", out)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Auswertung RAG gegen Graph")
    ap.add_argument("investigation_id", type=int)
    ap.add_argument("--out", help="Ausgabedatei (Standard docs/eval.md)")
    ap.add_argument("--questions", help="JSON-Datei mit Liste von [typ, frage]")
    a = ap.parse_args()
    qs = None
    if a.questions:
        qs = [(t, f) for t, f in json.loads(Path(a.questions).read_text(encoding="utf-8"))]
    main(a.investigation_id, qs, Path(a.out) if a.out else None)
