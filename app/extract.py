from __future__ import annotations

from dataclasses import dataclass, field

from . import llm
from .config import Settings
from .fetch import Source
from .gate import gate
from .normalize import normalize_entity
from .prompts import EXTRACT_SYSTEM, EXTRACT_USER_TEMPLATE, EXTRACTION_SCHEMA, GAP_HINT_TEMPLATE

GATE_RANK = {"unbelegt": 0, "belegt_unscharf": 1, "belegt": 2}


@dataclass
class ExtractedRelation:
    subject: str
    predicate: str
    object: str
    quote: str
    zeitbezug: str
    gate_status: str


@dataclass
class ChunkExtraction:
    entities: list[dict] = field(default_factory=list)
    relations: list[ExtractedRelation] = field(default_factory=list)
    model_used: str = ""
    escalated: bool = False


def _build(data: dict, chunk: str) -> ChunkExtraction:
    entities = [dict(e) for e in data.get("entities", [])]
    known = {normalize_entity(e["name"]) for e in entities}
    relations: list[ExtractedRelation] = []
    for r in data.get("relations", []):
        # Fehlt subject/object in entities, wird die Entität mit Typ "organisation" ergänzt
        # (der Typ ist in der Relation nicht bekannt, "organisation" ist die neutralste Annahme).
        for nm in (r["subject"], r["object"]):
            k = normalize_entity(nm)
            if k not in known:
                entities.append({"name": nm, "type": "organisation", "fallback": True})
                known.add(k)
        status = gate(r["quote"], chunk, [r["subject"]], [r["object"]])
        relations.append(
            ExtractedRelation(r["subject"], r["predicate"], r["object"], r["quote"], r["zeitbezug"], status)
        )
    return ChunkExtraction(entities=entities, relations=relations)


def _gate_quote(rels: list[ExtractedRelation]) -> float:
    if not rels:
        return 1.0
    return sum(1 for r in rels if r.gate_status != "unbelegt") / len(rels)


def _n_ok(rels: list[ExtractedRelation]) -> int:
    return sum(1 for r in rels if r.gate_status != "unbelegt")


def _run(tracker, settings: Settings, model, question, source: Source, chunk: str, hint: str = ""):
    user = EXTRACT_USER_TEMPLATE.format(
        question=question, title=source.title or "", url=source.url, chunk=chunk
    ) + hint
    data, _ = llm.structured(
        tracker, model, EXTRACT_SYSTEM, user, EXTRACTION_SCHEMA, "extraction",
        settings.extract_reasoning_effort, "extract",
    )
    if data is None:
        return None
    ex = _build(data, chunk)
    ex.model_used = model
    return ex


def extract_chunk(tracker, settings: Settings, question: str, source: Source, chunk_text: str) -> ChunkExtraction:
    """BudgetExceeded wird nicht gefangen, sondern an die Pipeline durchgereicht."""
    first = _run(tracker, settings, settings.extract_model, question, source, chunk_text)
    if first is not None and not (first.relations and _gate_quote(first.relations) < 0.5):
        return first
    second = _run(tracker, settings, settings.escalate_model, question, source, chunk_text)
    if second is None:
        if first is not None:
            first.escalated = True
            return first
        return ChunkExtraction(model_used=settings.escalate_model, escalated=True)
    second.escalated = True
    if first is None or _n_ok(second.relations) >= _n_ok(first.relations):
        return second
    first.escalated = True
    return first


def extract_gap(tracker, settings: Settings, question: str, source: Source, chunk_text: str,
                names: list[str]) -> ChunkExtraction | None:
    """Lückenprüfung (2026-10-05): Abschnitt erneut mit dem Eskalationsmodell, mit Hinweis auf die Entitäten,
    zwischen denen eine Relation fehlt. None bei Fehler. BudgetExceeded wird durchgereicht."""
    hint = GAP_HINT_TEMPLATE.format(names=", ".join(names))
    return _run(tracker, settings, settings.escalate_model, question, source, chunk_text, hint)
