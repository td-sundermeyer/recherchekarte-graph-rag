"""Evidenz-Gate: reine Funktionen."""
from __future__ import annotations

import re

from rapidfuzz import fuzz

from .normalize import normalize_entity, normalize_text

FUZZY_THRESHOLD = 90


def _name_in_chunk(name: str, c_text: str, c_entity: str) -> bool:
    n = normalize_text(name)
    if n and re.search(rf"(?<!\w){re.escape(n)}(?!\w)", c_text):
        return True
    key = normalize_entity(name)
    if not key:
        return False
    return f" {key} " in f" {c_entity} "


def gate(quote: str, chunk_text: str, subject_names: list[str], object_names: list[str]) -> str:
    q = normalize_text(quote or "")
    if not q:
        return "unbelegt"
    c = normalize_text(chunk_text or "")
    if q in c:
        status = "belegt"
    elif fuzz.partial_ratio(q, c) >= FUZZY_THRESHOLD:
        status = "belegt_unscharf"
    else:
        return "unbelegt"
    c_entity = normalize_entity(chunk_text or "", strip_parens=False)
    for names in (subject_names, object_names):
        if not any(_name_in_chunk(n, c, c_entity) for n in names):
            return "unbelegt"
    # Verschärfung nach erstem Lauf (04.10.): Stehen die Entitäten nur im Abschnitt,
    # nicht im Zitat selbst, trägt das Zitat die Beziehung nicht allein. Höchstens unscharf.
    q_entity = normalize_entity(quote, strip_parens=False)
    for names in (subject_names, object_names):
        if not any(_name_in_chunk(n, q, q_entity) for n in names):
            return "belegt_unscharf"
    return status
