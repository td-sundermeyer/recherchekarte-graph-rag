"""Preise in USD pro 1 Mio. Tokens."""
from __future__ import annotations

import re

# Preise geprüft am 2026-10-04, developers.openai.com/api/docs/models/<modell> (Standard-Tier)
PRICES: dict[str, dict[str, float]] = {
    "gpt-5.4-nano": {"input": 0.20, "cached_input": 0.02, "output": 1.25},
    "gpt-5.4-mini": {"input": 0.75, "cached_input": 0.075, "output": 4.50},
    "text-embedding-3-small": {"input": 0.02, "cached_input": 0.0, "output": 0.0},
}

_DATE_SUFFIX = re.compile(r"-\d{4}-\d{2}-\d{2}$")


def base_model(model: str) -> str:
    return _DATE_SUFFIX.sub("", model)


def cost_usd(model: str, input_tokens: int, cached_tokens: int, output_tokens: int) -> float:
    base = base_model(model)
    if base not in PRICES:
        raise ValueError(f"Unbekanntes Modell für Preisberechnung: {model}")
    p = PRICES[base]
    cached = min(max(cached_tokens, 0), input_tokens)
    uncached = input_tokens - cached
    return (uncached * p["input"] + cached * p["cached_input"] + output_tokens * p["output"]) / 1_000_000


def max_cost_usd(input_tokens: int, cached_tokens: int, output_tokens: int) -> float:
    """Teuerster bekannter Preis, für unbekannte Modelle (lieber zu viel als gratis verbuchen)."""
    return max(cost_usd(m, input_tokens, cached_tokens, output_tokens) for m in PRICES)
