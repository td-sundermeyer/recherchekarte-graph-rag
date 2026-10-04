"""OpenAI-Aufrufe mit Kostenprotokoll und Budgetgrenze."""
from __future__ import annotations

import json
import threading
import time
from dataclasses import dataclass, field

import numpy as np

from .config import get_openai_key
from .pricing import cost_usd


class BudgetExceeded(Exception):
    pass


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
        call.cost_usd = cost_usd(model, call.input_tokens, call.cached_tokens, call.output_tokens)
    except Exception as e:  # protokollieren, Aufrufer entscheidet
        call.ok = False
        call.error = f"{type(e).__name__}: {e}"[:300]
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
            call.error = f"JSON: {e}"[:300]
    tracker.add(call)
    return data, call


def text(tracker, model, system, user, reasoning_effort, purpose):
    out, call = _responses_call(tracker, model, system, user, reasoning_effort, purpose, None)
    tracker.add(call)
    return out or "", call


def embed(tracker, model, texts, purpose) -> np.ndarray:
    vecs: list[list[float]] = []
    for i in range(0, len(texts), 100):
        tracker.check()
        batch = texts[i : i + 100]
        call = LLMCall(purpose=purpose, model=model)
        t0 = time.time()
        try:
            resp = get_client().embeddings.create(model=model, input=batch)
            vecs.extend(d.embedding for d in resp.data)
            call.input_tokens = getattr(getattr(resp, "usage", None), "prompt_tokens", 0) or 0
            call.cost_usd = cost_usd(model, call.input_tokens, 0, 0)
        except Exception as e:
            call.ok = False
            call.error = f"{type(e).__name__}: {e}"[:300]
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
