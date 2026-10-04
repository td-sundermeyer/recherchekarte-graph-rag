from __future__ import annotations

import re
import unicodedata

LEGAL_FORMS = {
    "ag", "gmbh", "se", "inc", "corp", "corporation", "co", "ltd", "group", "holdings",
    "kgaa", "plc", "llc", "sa", "nv", "limited", "company",
}

_PUNCT = re.compile(r"[^\w\s]|_", re.UNICODE)
_WS = re.compile(r"\s+")


_PARENS = re.compile(r"\([^)]*\)")


def normalize_entity(name: str, strip_parens: bool = True) -> str:
    """Schlüssel für Entitäten. Klammerzusätze wie "(TSM)" oder "(China)" fallen weg.
    Für Fließtext (Gate) strip_parens=False, damit Namen in Klammern auffindbar bleiben."""
    base = unicodedata.normalize("NFKC", name).lower().strip()
    if strip_parens:
        base = _PARENS.sub(" ", base).strip() or base
    cleaned = _WS.sub(" ", _PUNCT.sub(" ", base)).strip()
    words = [w for w in cleaned.split(" ") if w and w not in LEGAL_FORMS]
    return " ".join(words) if words else base


_TRANS = str.maketrans({
    "„": '"', "“": '"', "”": '"', "«": '"', "»": '"',
    "‚": "'", "‘": "'", "’": "'",
    "–": "-", "—": "-", "‐": "-", "‑": "-", "−": "-",
})


def normalize_text(s: str) -> str:
    s = unicodedata.normalize("NFKC", s).translate(_TRANS)
    return _WS.sub(" ", s).strip().lower()
