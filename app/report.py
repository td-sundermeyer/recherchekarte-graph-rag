"""Bericht als Markdown (2026-10-05): rein aus der Datenbank, ohne LLM. Reine Funktion auf dem Ergebnis
von db.load_investigation."""
from __future__ import annotations

import re
from urllib.parse import urlparse

from .prompts import ANSWER_PROMPT_VERSION

PREDICATE_NAMES = {
    "liefert_an": "liefert an",
    "besitzt_beteiligung": "Beteiligung",
    "kooperiert_mit": "kooperiert mit",
    "gehoert_zu": "gehört zu",
    "nutzt_technologie": "nutzt Technologie",
    "produziert": "produziert",
    "konkurriert_mit": "konkurriert mit",
    "sonstiges": "sonstige Beziehung",
}
STATUS_NAMES = {"belegt": "belegt", "belegt_unscharf": "unscharf belegt", "unbelegt": "unbelegt"}
STATUS_RANK = {"belegt": 2, "belegt_unscharf": 1, "unbelegt": 0}
MODE_NAMES = {"rag": "RAG (Textsuche)", "graph": "Graph (Beziehungskarte)"}
MAX_QUOTE = 240


def _day(ts: str | None) -> str:
    return (ts or "")[:10] or "unbekannt"


def _one_line(text: str | None) -> str:
    return re.sub(r"\s+", " ", text or "").strip()


def _clip(text: str, n: int) -> str:
    return text if len(text) <= n else text[: n - 1].rstrip() + "…"


def _link_text(text: str) -> str:
    return _one_line(text).replace("[", "(").replace("]", ")")


def _domain(url: str) -> str:
    host = urlparse(url or "").netloc.lower()
    return host[4:] if host.startswith("www.") else host or "unbekannt"


def _de_float(x: float, digits: int = 2) -> str:
    return f"{x:.{digits}f}".replace(".", ",")


def _duration(sec: float | None) -> str:
    if not sec:
        return "unbekannt"
    sec = float(sec)
    return f"{sec:.0f} s" if sec < 90 else f"{int(sec // 60)} min {int(sec % 60)} s"


def _active(rel: dict) -> bool:
    return rel.get("user_decision") != "verworfen"


def top_actors(relations: list[dict], n: int = 8) -> list[tuple[str, int]]:
    """Top n Entitäten nach Grad über belegte und unscharf belegte Kanten (ohne verworfene)."""
    deg: dict[int, int] = {}
    names: dict[int, str] = {}
    for r in relations:
        if r["status"] not in ("belegt", "belegt_unscharf") or not _active(r):
            continue
        for i, nm in ((r["subject_id"], r["subject_name"]), (r["object_id"], r["object_name"])):
            deg[i] = deg.get(i, 0) + 1
            names[i] = nm
    ranked = sorted(deg, key=lambda i: (-deg[i], names[i].lower()))[:n]
    return [(names[i], deg[i]) for i in ranked]


def _best_evidence(rel: dict) -> dict | None:
    evs = rel.get("evidences") or []
    if not evs:
        return None
    return max(evs, key=lambda e: STATUS_RANK.get(e.get("gate_status"), 0))


def _relation_line(rel: dict) -> str:
    status = STATUS_NAMES.get(rel["status"], rel["status"])
    if rel.get("user_decision") == "bestaetigt":
        status += ", von Dorian bestätigt"
    zeit = rel.get("zeitbezug") or "unklar"
    head = f"- **{rel['subject_name']} → {rel['object_name']}** ({status}, {zeit})"
    ev = _best_evidence(rel)
    if ev is None:
        return head
    quote = _clip(_one_line(ev.get("quote")), MAX_QUOTE)
    title = _link_text(ev.get("source_title") or "") or "ohne Titel"
    link = f"[Quelle: {_domain(ev.get('source_url'))}, {title}]({ev.get('source_url')})"
    more = len(rel["evidences"]) - 1
    tail = f" (+{more} weitere Belege)" if more > 0 else ""
    return f"{head}: „{quote}“ {link}, abgerufen am {_day(ev.get('source_fetched_at'))}{tail}"


def _briefing_section(b: dict) -> list[str]:
    def refs(edges: list[int]) -> str:
        return " (Belege: " + ", ".join(f"K{e}" for e in edges) + ")" if edges else ""
    L = ["## Lagebild", "", f"**{_one_line(b.get('headline'))}**", ""]
    if b.get("findings"):
        L += ["### Kernaussagen", ""]
        L += [f"- {_one_line(f['text'])}{refs(f.get('edges') or [])}" for f in b["findings"]]
        L.append("")
    if b.get("players"):
        L += ["### Schlüsselakteure", ""]
        L += [f"- {_one_line(p['name'])}: {_one_line(p['role'])}" for p in b["players"]]
        L.append("")
    if b.get("connections"):
        L += ["### Versteckte Verbindungen", ""]
        L += [f"- {_one_line(c['text'])}{refs(c.get('edges') or [])}" for c in b["connections"]]
        L.append("")
    if b.get("gaps"):
        L += ["### Lücken", ""]
        L += [f"- {_one_line(g)}" for g in b["gaps"]]
        L.append("")
    L += [f"*Lagebild vom {_day(b.get('created_at'))}, Modell {b.get('model') or 'unbekannt'}. {b.get('n_usable', 0)} von "
          f"{b.get('n_total', 0)} Kanten belastbar. K12 steht für Kante 12 der Karte.*", ""]
    return L


def build_report(data: dict, briefing: dict | None = None) -> str:
    inv = data["investigation"]
    st = inv.get("stats") or {}
    sources = data["sources"]
    rels = [r for r in data["relations"] if _active(r)]
    n_ok = sum(1 for s in sources if s["ok"])
    steps = data.get("steps") or []
    L: list[str] = [f"# {_one_line(inv['question'])}", ""]

    meta = [f"Datum: {_day(inv.get('created_at'))}",
            f"Quellen: {n_ok} von {len(sources)} gelesen",
            f"Kosten: {_de_float((inv.get('cost_usd') or 0) * 100)} Cent",
            f"Laufzeit: {_duration(inv.get('runtime_s'))}",
            f"Prompt-Versionen: Extraktion {inv.get('prompt_version') or st.get('prompt_version') or 'unbekannt'}, "
            f"Antworten {ANSWER_PROMPT_VERSION}"]
    L += ["*" + " · ".join(meta) + "*", ""]
    if steps:
        L += ["**Rechercheschritte:**", ""]
        for i, s in enumerate(steps, 1):
            kind = "Start" if s.get("kind") == "start" else "Erweiterung"
            L.append(f"{i}. {kind} ({_day(s.get('created_at'))}): {_one_line(s.get('question'))}")
        L.append("")

    if briefing and briefing.get("findings"):
        L += _briefing_section(briefing)

    by_status = {k: sum(1 for r in rels if r["status"] == k) for k in STATUS_NAMES}
    L += ["## Kennzahlen", "",
          f"- Kanten: {len(rels)} (belegt {by_status['belegt']}, unscharf belegt {by_status['belegt_unscharf']}, "
          f"unbelegt {by_status['unbelegt']})",
          f"- Entitäten: {len(data['entities'])}"]
    if st.get("n_components") is not None:
        share = st.get("largest_component_share")
        share_txt = f"{share * 100:.0f} %".replace(".", ",") if share is not None else "unbekannt"
        L.append(f"- Vernetzung: {st['n_components']} Zusammenhangskomponenten, größte mit {share_txt} "
                 f"der verbundenen Entitäten ({st.get('n_connected_entities', 0)} verbunden)")
    L.append("")

    L += ["## Zentrale Akteure", ""]
    actors = top_actors(data["relations"])
    if actors:
        L += [f"{i}. {nm} ({d} Kanten)" for i, (nm, d) in enumerate(actors, 1)]
    else:
        L.append("Keine belegten Kanten vorhanden.")
    L.append("")

    L += ["## Beziehungen", ""]
    if not rels:
        L += ["Keine Beziehungen gefunden.", ""]
    groups: dict[str, list[dict]] = {}
    for r in rels:
        groups.setdefault(r["predicate"], []).append(r)
    order = [p for p in PREDICATE_NAMES if p in groups] + sorted(p for p in groups if p not in PREDICATE_NAMES)
    for p in order:
        items = sorted(groups[p], key=lambda r: (-STATUS_RANK.get(r["status"], 0),
                                                  r["subject_name"].lower(), r["object_name"].lower()))
        L += [f"### {PREDICATE_NAMES.get(p, p)} ({len(items)})", ""]
        L += [_relation_line(r) for r in items]
        L.append("")

    L += ["## Fragen und Antworten", ""]
    qs = data.get("questions") or []
    if not qs:
        L += ["Noch keine Fragen an diese Untersuchung gestellt.", ""]
    for q in qs:
        L += [f"### {_one_line(q['question'])}", "",
              f"*Modus: {MODE_NAMES.get(q.get('mode'), q.get('mode'))} · {_day(q.get('created_at'))}*", "",
              (q.get("answer") or "").strip(), ""]

    L += ["## Quellen", ""]
    for i, s in enumerate(sources, 1):
        title = _link_text(s.get("title") or "") or _domain(s["url"])
        state = "geladen" if s["ok"] else f"nicht ladbar ({_one_line(s.get('error')) or 'Fehler'})"
        L.append(f"{i}. [{title}]({s['url']}), {state}, {s.get('n_evidences', 0)} Belege")
    L.append("")

    L += ["---", "",
          "*Methode: Beziehungen werden von einem Sprachmodell aus den Quellentexten extrahiert. Das Evidenz-Gate "
          "prüft mechanisch, ob das Zitat wörtlich im Quelltext steht („belegt“) oder nahezu wörtlich („unscharf "
          "belegt“) und ob beide Entitäten genannt werden. Es prüft nicht, ob das Zitat die Beziehung inhaltlich "
          "trägt. Verworfene Kanten sind weggelassen, „bestätigt“ markiert eine manuelle Bestätigung.*", ""]
    return "\n".join(L)
