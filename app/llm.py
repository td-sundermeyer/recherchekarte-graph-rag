"""OpenAI-Aufrufe mit Kostenprotokoll und Budgetgrenze."""
from __future__ import annotations

import json
import re
import threading
import time
from dataclasses import dataclass, field
from typing import Callable

import numpy as np

from .config import get_openai_key
from .pricing import cost_usd, max_cost_usd


class BudgetExceeded(Exception):
    pass


_KEY_PATTERN = re.compile(r"sk-[A-Za-z0-9_\-*.]+")


def safe_error(e: BaseException, limit: int = 200) -> str:
    """Klassenname und gekürzte Meldung, Key-Fragmente (sk-...) werden maskiert."""
    msg = _KEY_PATTERN.sub("sk-***", f"{type(e).__name__}: {e}")
    return msg[:limit]


def _price(model: str, inp: int, cached: int, out: int, call: "LLMCall") -> float:
    """Unbekanntes Modell: nicht gratis verbuchen, sondern mit dem teuersten bekannten Preis."""
    try:
        return cost_usd(model, inp, cached, out)
    except ValueError:
        call.error = f"Unbekanntes Modell {model[:60]}, höchster Preis angesetzt"
        return max_cost_usd(inp, cached, out)


@dataclass
class LLMCall:
    purpose: str
    model: str
    input_tokens: int = 0
    cached_tokens: int = 0
    output_tokens: int = 0
    cost_usd: float = 0.0
    latency_s: float = 0.0
    ok: bool = True
    error: str | None = None


@dataclass
class CostTracker:
    limit_usd: float
    calls: list[LLMCall] = field(default_factory=list)
    on_call: "Callable[[LLMCall], None] | None" = field(default=None, repr=False)
    _lock: threading.Lock = field(default_factory=threading.Lock, repr=False)

    @property
    def total_usd(self) -> float:
        return sum(c.cost_usd for c in self.calls)

    def check(self) -> None:
        if self.total_usd >= self.limit_usd:
            raise BudgetExceeded(
                f"Budget {self.limit_usd:.2f} USD erreicht (bisher {self.total_usd:.4f} USD)"
            )

    def add(self, call: LLMCall) -> None:
        with self._lock:
            self.calls.append(call)
            if self.on_call is not None:
                try:
                    self.on_call(call)  # Kosten sofort protokollieren
                except Exception:
                    pass

    def tokens(self) -> dict[str, int]:
        return {
            "input": sum(c.input_tokens for c in self.calls),
            "cached": sum(c.cached_tokens for c in self.calls),
            "output": sum(c.output_tokens for c in self.calls),
        }


_client = None
_client_lock = threading.Lock()


def get_client():
    global _client
    with _client_lock:
        if _client is None:
            from openai import OpenAI

            key = get_openai_key()
            if not key:
                raise RuntimeError("OPENAI_API_KEY nicht gefunden (Umgebung oder Windows-Benutzerumgebung)")
            _client = OpenAI(api_key=key, max_retries=2, timeout=60)
        return _client


def _usage(response) -> tuple[int, int, int]:
    u = getattr(response, "usage", None)
    inp = getattr(u, "input_tokens", 0) or 0
    out = getattr(u, "output_tokens", 0) or 0
    details = getattr(u, "input_tokens_details", None)
    cached = getattr(details, "cached_tokens", 0) or 0
    return inp, cached, out


def _responses_call(tracker: CostTracker, model, system, user, reasoning_effort, purpose, text_format):
    tracker.check()  # BudgetExceeded vor dem Aufruf
    call = LLMCall(purpose=purpose, model=model)
    t0 = time.time()
    out_text = None
    try:
        kwargs = dict(
            model=model,
            input=[{"role": "system", "content": system}, {"role": "user", "content": user}],
        )
        if text_format is not None:
            kwargs["text"] = {"format": text_format}
        if reasoning_effort:
            kwargs["reasoning"] = {"effort": reasoning_effort}
        response = get_client().responses.create(**kwargs)
        out_text = response.output_text
        call.input_tokens, call.cached_tokens, call.output_tokens = _usage(response)
        call.cost_usd = _price(model, call.input_tokens, call.cached_tokens, call.output_tokens, call)
    except Exception as e:  # protokollieren, Aufrufer entscheidet
        call.ok = False
        call.error = safe_error(e)
    call.latency_s = time.time() - t0
    return out_text, call


def structured(tracker, model, system, user, schema, schema_name, reasoning_effort, purpose):
    fmt = {"type": "json_schema", "name": schema_name, "schema": schema, "strict": True}
    out, call = _responses_call(tracker, model, system, user, reasoning_effort, purpose, fmt)
    data = None
    if call.ok:
        try:
            data = json.loads(out)
        except (json.JSONDecodeError, TypeError) as e:
            call.ok = False
            call.error = safe_error(e)
    tracker.add(call)
    return data, call


def text(tracker, model, system, user, reasoning_effort, purpose):
    out, call = _responses_call(tracker, model, system, user, reasoning_effort, purpose, None)
    tracker.add(call)
    return out or "", call


def embed(tracker, model, texts, purpose, timeout: float | None = None) -> np.ndarray:
    """timeout gesetzt: kurzer Einzelversuch ohne Wiederholung (für Aufrufe in Seitenanfragen, 05.10.)."""
    vecs: list[list[float]] = []
    for i in range(0, len(texts), 100):
        tracker.check()
        batch = texts[i : i + 100]
        call = LLMCall(purpose=purpose, model=model)
        t0 = time.time()
        try:
            client = get_client() if timeout is None else get_client().with_options(timeout=timeout, max_retries=0)
            resp = client.embeddings.create(model=model, input=batch)
            vecs.extend(d.embedding for d in resp.data)
            call.input_tokens = getattr(getattr(resp, "usage", None), "prompt_tokens", 0) or 0
            call.cost_usd = _price(model, call.input_tokens, 0, 0, call)
        except Exception as e:
            call.ok = False
            call.error = safe_error(e)
            call.latency_s = time.time() - t0
            tracker.add(call)
            raise
        call.latency_s = time.time() - t0
        tracker.add(call)
    if not vecs:
        return np.zeros((0, 0), dtype=np.float32)
    arr = np.asarray(vecs, dtype=np.float32)
    norms = np.linalg.norm(arr, axis=1, keepdims=True)
    norms[norms == 0] = 1.0
    return arr / norms
