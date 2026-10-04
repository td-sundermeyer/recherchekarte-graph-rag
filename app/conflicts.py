"""Mögliche Widersprüche zwischen Kanten. Reine Funktion, keine Datenbank."""
from __future__ import annotations

import re

GRUND_KONKURRENZ = "gehört zu und konkurriert mit zwischen denselben Knoten"
GRUND_ZYKLUS = "gehört zu in beide Richtungen"
GRUND_ZEIT = "gleiche Aussage, aber aktuell und historisch"


def find_conflicts(relations: list[dict]) -> list[tuple[int, int, str]]:
    """Gibt (rel_id_a, rel_id_b, grund) zurück, a < b. Verworfene Kanten zählen nicht."""
    rels = [r for r in relations if r.get("user_decision") != "verworfen"]
    out: list[tuple[int, int, str]] = []
    seen: set[tuple[int, int]] = set()

    def add(a: dict, b: dict, grund: str) -> None:
        key = (min(a["id"], b["id"]), max(a["id"], b["id"]))
        if key in seen:
            return
        seen.add(key)
        out.append((key[0], key[1], grund))

    for i, a in enumerate(rels):
        for b in rels[i + 1:]:
            pair_a = frozenset((a["subject_id"], a["object_id"]))
            if pair_a != frozenset((b["subject_id"], b["object_id"])) or len(pair_a) < 2:
                continue
            preds = {a["predicate"], b["predicate"]}
            same_dir = a["subject_id"] == b["subject_id"]
            if preds == {"gehoert_zu", "konkurriert_mit"}:
                add(a, b, GRUND_KONKURRENZ)
            elif a["predicate"] == b["predicate"] == "gehoert_zu" and not same_dir:
                add(a, b, GRUND_ZYKLUS)
            elif (a["predicate"] == b["predicate"] and same_dir
                  and {a.get("zeitbezug"), b.get("zeitbezug")} == {"aktuell", "historisch"}):
                add(a, b, GRUND_ZEIT)
    return sorted(out)
