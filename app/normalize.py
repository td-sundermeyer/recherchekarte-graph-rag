from __future__ import annotations

import re
import unicodedata

LEGAL_FORMS = {
    "ag", "gmbh", "se", "inc", "corp", "corporation", "co", "ltd", "group", "holdings",
    "kgaa", "plc", "llc", "sa", "nv", "limited", "company",
    # 2026-10-05: Karte zerfiel in Inseln ("Volkswagen Aktiengesellschaft" und "Volkswagen-Konzern"
    # bekamen andere Schlüssel als "Volkswagen"). Bindestriche werden schon zu Leerzeichen,
    # Punkt-Abkürzungen (s.a., n.v., k.k., s.p.a.) werden vorher zusammengezogen.
    "aktiengesellschaft", "gesellschaft", "mbh", "kg", "konzern", "holding", "incorporated",
    "ab", "asa", "oyj", "spa", "bv", "kk",
}

_PUNCT = re.compile(r"[^\w\s]|_", re.UNICODE)
_WS = re.compile(r"\s+")


_PARENS = re.compile(r"\([^)]*\)")
_POSS = re.compile(r"(?<=\w)['’]s(?!\w)")  # Toyota's -> Toyota, aber nicht O'Sullivan
_DOTTED = re.compile(r"(?:[^\W\d_]\.){2,}")  # s.a., n.v., k.k., s.p.a.


def normalize_entity(name: str, strip_parens: bool = True) -> str:
    """Schlüssel für Entitäten. Klammerzusätze wie "(TSM)" oder "(China)" fallen weg.
    Für Fließtext (Gate) strip_parens=False, damit Namen in Klammern auffindbar bleiben."""
    base = unicodedata.normalize("NFKC", name).lower().strip()
    if strip_parens:
        base = _PARENS.sub(" ", base).strip() or base
    base = _POSS.sub("", base)
    base = _DOTTED.sub(lambda m: m.group().replace(".", ""), base)
    cleaned = _WS.sub(" ", _PUNCT.sub(" ", base)).strip()
    words = [w for w in cleaned.split(" ") if w and w not in LEGAL_FORMS]
    if len(words) > 1 and words[0] == "the":  # "the EXIST program" = "EXIST program"
        words = words[1:]
    return " ".join(words) if words else base


_ABBR = re.compile(r"\(\s*([A-Z0-9]{2,6})\s*\)")
_ABBR_STOP = {"usa", "us", "uk", "eu", "uae", "ceo", "cfo", "cto"}


def abbreviation_in_parens(name: str) -> str | None:
    """Klammer-Abkürzung eines Namens, klein geschrieben: "Bayerische Motoren Werke AG (BMW)" -> "bmw".
    Nur 2 bis 6 Großbuchstaben/Ziffern mit mindestens einem Buchstaben. "(China)", "(2024)",
    "(TYO:6758)" und Rechtsformen wie "(AG)" liefern None."""
    found = _ABBR.findall(unicodedata.normalize("NFKC", name))
    if not found:
        return None
    abbr = found[-1].lower()
    if not any(ch.isalpha() for ch in abbr) or abbr in LEGAL_FORMS or abbr in _ABBR_STOP:
        return None
    return abbr


_TRANS = str.maketrans({
    "„": '"', "“": '"', "”": '"', "«": '"', "»": '"',
    "‚": "'", "‘": "'", "’": "'",
    "–": "-", "—": "-", "‐": "-", "‑": "-", "−": "-",
})


def normalize_text(s: str) -> str:
    s = unicodedata.normalize("NFKC", s).translate(_TRANS)
    return _WS.sub(" ", s).strip().lower()
