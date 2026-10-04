from __future__ import annotations

import re
import unicodedata

LEGAL_FORMS = {
    "ag", "gmbh", "se", "inc", "corp", "corporation", "co", "ltd", "group", "holdings",
    "kgaa", "plc", "llc", "sa", "nv",
}

_PUNCT = re.compile(r"[^\w\s]|_", re.UNICODE)
_WS = re.compile(r"\s+")


def normalize_entity(name: str) -> str:
    base = unicodedata.normalize("NFKC", name).lower().strip()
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
