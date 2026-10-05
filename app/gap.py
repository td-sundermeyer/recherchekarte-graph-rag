"""Lückenprüfung (2026-10-05): Auswahl der Abschnitte, in denen der Text vermutlich mehr Beziehungen
nennt, als die Extraktion gefunden hat. Reine Funktionen, kein API-Aufruf.

Problem: "CATL liefert an Tesla und GM" ergab keine Kante, obwohl beide Namen im Abschnitt stehen.
Kriterium: Mindestens zwei Fokus-Entitäten (in der Untersuchungsfrage genannt ODER unter den 10
meistvernetzten des bisherigen Laufs) kommen im Abschnitt vor, aber keine Relation zwischen ihnen
wurde dort extrahiert."""
from __future__ import annotations

import re
from itertools import combinations

from .extract import ChunkExtraction
from .gate import _name_in_chunk
from .normalize import normalize_entity, normalize_text

TOP_N_ENTITIES = 10
MAX_GAP_CHUNKS = 6
MAX_HINT_NAMES = 8


# Namen in der Frage, die nie als Entität extrahiert wurden (genau der Fall "GM fehlt"): Kürzel in
# Großbuchstaben (GM, BMW, VW) und Bindestrich-Namen (Mercedes-Benz). Gewöhnliche großgeschriebene Wörter
# (deutsche Substantive) bleiben außen vor, sie sind als Namen unzuverlässig. Entitäten, die extrahiert
# wurden, werden unabhängig davon über ihren Namen in der Frage gefunden.
_QUESTION_NAME = re.compile(r"(?<!\w)(?:[A-Z][A-Z0-9&]{1,}|[A-Z][a-z0-9]+(?:-[A-Z][a-z0-9]+)+)(?!\w)")


def question_names(question: str) -> list[str]:
    return list(dict.fromkeys(_QUESTION_NAME.findall(question or "")))


def _mentioned(names: list[str], c_text: str, c_entity: str) -> bool:
    return any(_name_in_chunk(n, c_text, c_entity) for n in names)


def focus_entities(question: str, extractions: dict[int, ChunkExtraction],
                   top_n: int = TOP_N_ENTITIES) -> dict[str, list[str]]:
    """Fokus-Entitäten als {Schlüssel: Namen}: in der Frage genannt oder unter den top_n nach Grad
    (verschiedene Nachbarn über Kanten, die nicht unbelegt sind)."""
    names: dict[str, list[str]] = {}
    neighbors: dict[str, set[str]] = {}
    for ce in extractions.values():
        for e in ce.entities:
            k = normalize_entity(e["name"])
            if k and e["name"] not in names.setdefault(k, []):
                names[k].append(e["name"])
        for r in ce.relations:
            for nm in (r.subject, r.object):
                k = normalize_entity(nm)
                if k and nm not in names.setdefault(k, []):
                    names[k].append(nm)
            if r.gate_status == "unbelegt":
                continue
            a, b = normalize_entity(r.subject), normalize_entity(r.object)
            if a and b and a != b:
                neighbors.setdefault(a, set()).add(b)
                neighbors.setdefault(b, set()).add(a)
    for nm in question_names(question):
        k = normalize_entity(nm)
        if k and nm not in names.setdefault(k, []):
            names[k].append(nm)
    q_text, q_entity = normalize_text(question), normalize_entity(question, strip_parens=False)
    focus = {k for k, ns in names.items() if _mentioned(ns, q_text, q_entity)}
    top = sorted(neighbors, key=lambda k: (-len(neighbors[k]), k))[:top_n]
    focus.update(top)
    return {k: names[k] for k in focus if k in names}


def select_gap_chunks(question: str, chunk_texts: dict[int, str], extractions: dict[int, ChunkExtraction],
                      max_chunks: int = MAX_GAP_CHUNKS, top_n: int = TOP_N_ENTITIES) -> list[tuple[int, list[str]]]:
    """Gibt [(Abschnittsindex, Namen für den Hinweis)] zurück, höchstens max_chunks, absteigend nach der
    Zahl fehlender Paare (bei Gleichstand kleinerer Index). Nur Abschnitte aus extractions."""
    focus = focus_entities(question, extractions, top_n)
    if len(focus) < 2:
        return []
    scored: list[tuple[int, int, list[str]]] = []
    for gi, ce in extractions.items():
        text = chunk_texts.get(gi)
        if not text:
            continue
        c_text, c_entity = normalize_text(text), normalize_entity(text, strip_parens=False)
        present = sorted(k for k, ns in focus.items() if _mentioned(ns, c_text, c_entity))
        if len(present) < 2:
            continue
        have = {frozenset((normalize_entity(r.subject), normalize_entity(r.object))) for r in ce.relations}
        missing = [(a, b) for a, b in combinations(present, 2) if frozenset((a, b)) not in have]
        if not missing:
            continue
        involved: list[str] = []
        for a, b in missing:
            for k in (a, b):
                if k not in involved:
                    involved.append(k)
        shown = [focus[k][0] for k in involved[:MAX_HINT_NAMES]]
        scored.append((len(missing), gi, shown))
    scored.sort(key=lambda t: (-t[0], t[1]))
    return [(gi, names) for _, gi, names in scored[:max_chunks]]
