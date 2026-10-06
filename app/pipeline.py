"""Pipeline: Frage -> Suche -> Laden -> Chunks -> Vorfilter -> Extraktion -> Zusammenführung."""
from __future__ import annotations

import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass, field
from typing import Callable

import numpy as np

from . import llm
from .chunking import chunk_text
from .config import Settings, get_settings
from .extract import GATE_RANK, ChunkExtraction, extract_chunk, extract_gap
from .gap import select_gap_chunks
from .fetch import Source, fetch_all
from .normalize import normalize_entity
from .prompts import PROMPT_VERSION
from .prompts import QUERY_SCHEMA, QUERY_SYSTEM
from .search import fallback_query, search_many, strip_added_names

ProgressFn = Callable[[str], None]

MIN_SELECTED = 3  # weniger Abschnitte nach dem Vorfilter: Rückfall auf die besten Abschnitte je Quelle


@dataclass
class Chunk:
    source_idx: int
    idx: int
    text: str
    embedding: np.ndarray | None = field(default=None, repr=False)
    extracted: bool = False


@dataclass
class Evidence:
    quote: str
    chunk_index: int  # globaler Index in InvestigationResult.chunks
    source_url: str
    gate_status: str


@dataclass
class Entity:
    key: str
    name: str
    type: str
    aliases: list[str] = field(default_factory=list)


@dataclass
class Relation:
    subject_key: str
    predicate: str
    object_key: str
    zeitbezug: str
    status: str
    evidences: list[Evidence] = field(default_factory=list)


@dataclass
class InvestigationResult:
    question: str
    sources: list[Source] = field(default_factory=list)
    chunks: list[Chunk] = field(default_factory=list)
    entities: list[Entity] = field(default_factory=list)
    relations: list[Relation] = field(default_factory=list)
    stats: dict = field(default_factory=dict)
    calls: list[llm.LLMCall] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "question": self.question,
            "sources": [asdict(s) for s in self.sources],
            "chunks": [
                {"source_idx": c.source_idx, "idx": c.idx, "text": c.text, "extracted": c.extracted}
                for c in self.chunks
            ],
            "entities": [asdict(e) for e in self.entities],
            "relations": [asdict(r) for r in self.relations],
            "stats": self.stats,
            "calls": [asdict(c) for c in self.calls],
            "notes": self.notes,
        }


def _noop(_: str) -> None:
    pass


def run_investigation(
    question: str,
    n_sources: int = 10,
    urls: list[str] | None = None,
    settings: Settings | None = None,
    progress: ProgressFn | None = None,
    investigation_id: int | None = None,
    tracker: "llm.CostTracker | None" = None,
    skip_urls: "set[str] | None" = None,
    context: str | None = None,
    step_prefix: str = "",
) -> InvestigationResult:
    """skip_urls: bereits bekannte URLs (Erweiterung), werden weder gesucht noch geladen.
    context: Ausgangsfrage der Untersuchung (Tiefenrecherche), nur für die Suchanfragen (Gegenstand übernehmen).
    step_prefix: Text vor jedem Fortschrittseintrag in der Datenbank ("Runde 2 von 3: ")."""
    settings = settings or get_settings()
    user_progress = progress or _noop
    if investigation_id is not None:
        from . import db

        def progress(msg: str) -> None:
            user_progress(msg)
            try:
                db.update_progress(investigation_id, step_prefix + msg)
            except Exception:  # Fortschritt darf den Lauf nie abbrechen
                pass
    else:
        progress = user_progress
    t0 = time.time()
    tracker = tracker or llm.CostTracker(settings.max_cost_per_investigation_usd)
    res = InvestigationResult(question=question)

    # 1. URLs: Liste zuerst, Suche füllt auf
    skip_urls = skip_urls or set()
    all_urls: list[str] = []
    for u in urls or []:
        if u not in all_urls and u not in skip_urls:
            all_urls.append(u)
    if len(all_urls) < n_sources:
        progress(f"Suche über SearXNG ({n_sources - len(all_urls)} Treffer gesucht)")
        queries: list[str] = []
        try:
            q_user = question if not context else (
                f"{question}\n\nBackground (the original research question; take the product or component it is "
                f"about into the queries, but search for the question above): {context}")
            name_basis = question if not context else f"{question} {context}"
            data, _ = llm.structured(tracker, settings.extract_model, QUERY_SYSTEM, q_user,
                                     QUERY_SCHEMA, "queries", settings.extract_reasoning_effort, "query")
            raw = [q for q in (data or {}).get("queries", []) if q.strip()][:4]
            queries = []
            for q in (strip_added_names(x, name_basis) for x in raw):
                if q and q.lower() not in (y.lower() for y in queries):  # doppelte Anfragen weglassen
                    queries.append(q)
            dropped = [x for x in raw if strip_added_names(x, name_basis) != x]
            if dropped:
                res.notes.append("Ergänzte Namen entfernt aus: " + " | ".join(dropped))
        except llm.BudgetExceeded:
            raise
        except Exception:
            queries = []
        if not queries:
            queries = [fallback_query(question)]
        res.notes.append("Suchanfragen: " + " | ".join(queries))
        progress("Suche: " + " | ".join(queries))
        # Doppelt so viele Kandidaten holen: Paywalls, 403 und reine JS-Seiten fallen beim Abruf weg,
        # Abruf kostet nichts, extrahiert wird nur aus den ersten n_sources ladbaren Quellen.
        candidates = 2 * n_sources
        for h in search_many(queries, candidates, settings):
            if h.url not in all_urls and h.url not in skip_urls and len(all_urls) < candidates:
                all_urls.append(h.url)
    progress(f"{len(all_urls)} URLs, lade Seiten")

    # 2. Laden
    fetched = fetch_all(all_urls, settings)
    # Reihenfolge der Suche beibehalten, nach n_sources ladbaren Quellen abschneiden
    res.sources, ok_seen = [], 0
    for src in fetched:
        if ok_seen >= n_sources:
            break
        res.sources.append(src)
        ok_seen += 1 if src.ok else 0
    ok_n = sum(1 for s in res.sources if s.ok)
    progress(f"{ok_n} von {len(res.sources)} Quellen geladen")
    if ok_n == 0:
        raise RuntimeError("Keine Quelle ladbar (Suche oder Abruf fehlgeschlagen)")

    # 3. Chunken
    for si, s in enumerate(res.sources):
        if not s.ok:
            continue
        pieces = chunk_text(s.text, settings.chunk_tokens, settings.chunk_overlap, settings.max_chunks_per_source)
        for i, t in enumerate(pieces):
            res.chunks.append(Chunk(source_idx=si, idx=i, text=t))
    progress(f"{len(res.chunks)} Chunks")

    # 4. Embedding und Vorfilter
    selected: list[int] = []
    budget_hit = False
    if res.chunks:
        try:
            vecs = llm.embed(tracker, settings.embed_model, [question] + [c.text for c in res.chunks], "embed")
            qv, cv = vecs[0], vecs[1:]
            for c, v in zip(res.chunks, cv):
                c.embedding = v
            by_source: dict[int, list[int]] = {}
            for gi, c in enumerate(res.chunks):
                by_source.setdefault(c.source_idx, []).append(gi)
            n_irrelevant = 0
            fallback_pick: list[int] = []
            for gis in by_source.values():
                sims = [(float(res.chunks[g].embedding @ qv), g) for g in gis]
                sims.sort(reverse=True)
                top = sims[: settings.prefilter_top_n]
                # 2026-10-05 (R1): Mindestähnlichkeit, Quellen ohne passenden Abschnitt entfallen ganz
                keep = [g for s_, g in top if s_ >= settings.prefilter_min_sim]
                if not keep:
                    n_irrelevant += 1
                fallback_pick.extend(g for _, g in top)
                selected.extend(keep)
            if len(selected) < MIN_SELECTED and fallback_pick:
                # 2026-10-06: Schwelle zu streng (z. B. fremdsprachige oder sehr kurze Frage): beste Abschnitte je Quelle
                selected = list(fallback_pick)
                n_irrelevant = 0
                res.notes.append("Schwelle unterschritten, beste Abschnitte genommen")
            selected.sort()
            if settings.prefilter_min_sim > 0 and n_irrelevant:
                res.notes.append(f"{n_irrelevant} Quellen ohne Bezug zur Frage übersprungen")
        except llm.BudgetExceeded as e:
            budget_hit = True
            res.notes.append(f"Budget beim Embedding erreicht: {e}")
    progress(f"{len(selected)} Chunks nach Vorfilter, starte Extraktion")

    # 5. Extraktion parallel
    results: dict[int, ChunkExtraction] = {}
    skipped_budget = 0

    def work(gi: int):
        c = res.chunks[gi]
        return gi, extract_chunk(tracker, settings, question, res.sources[c.source_idx], c.text)

    if selected and not budget_hit:
        # 2026-10-05: Workerzahl über EXTRACT_WORKERS (Default 8, vorher fest 4). CostTracker.add ist durch
        # eine Sperre geschützt, check() liest nur; bei 8 Workern kann die Grenze um höchstens 8 Aufrufe
        # (je unter 0,2 Cent) überschritten werden. Fortschritt wird nur im Hauptthread geschrieben.
        with ThreadPoolExecutor(max_workers=settings.extract_workers) as ex:
            futs = [ex.submit(work, gi) for gi in selected]
            done = 0
            for gi, f in zip(selected, futs):
                try:
                    _, ce = f.result()
                    results[gi] = ce
                    res.chunks[gi].extracted = True
                except llm.BudgetExceeded:
                    skipped_budget += 1
                except Exception as e:  # einzelner Chunk darf den Lauf nicht beenden
                    res.notes.append(f"Chunk {gi} Fehler: {llm.safe_error(e)}")
                done += 1
                if done % 5 == 0 or done == len(futs):
                    progress(f"Extraktion {done}/{len(futs)}")
    ex_calls = [c for c in tracker.calls if c.purpose == "extract"]
    if ex_calls and not any(c.ok for c in ex_calls):
        raise RuntimeError(f"Alle Extraktionsaufrufe fehlgeschlagen: {ex_calls[0].error}")
    if skipped_budget:
        budget_hit = True
        res.notes.append(f"Budgetgrenze erreicht, {skipped_budget} Chunks übersprungen")

    # 5b. Lückenprüfung (2026-10-05): Abschnitte, in denen Fokus-Entitäten vorkommen, aber keine Relation
    # zwischen ihnen extrahiert wurde, mit dem Eskalationsmodell und Hinweis erneut extrahieren.
    gap_results: dict[int, ChunkExtraction] = {}
    gap_selected: list[tuple[int, list[str]]] = []
    if settings.gap_check and results and not budget_hit:
        gap_selected = select_gap_chunks(question, {gi: res.chunks[gi].text for gi in results}, results)
        if gap_selected:
            progress(f"Lückenprüfung: {len(gap_selected)} Abschnitte")

            def gap_work(item: tuple[int, list[str]]):
                gi, names = item
                c = res.chunks[gi]
                return extract_gap(tracker, settings, question, res.sources[c.source_idx], c.text, names)

            with ThreadPoolExecutor(max_workers=min(settings.extract_workers, len(gap_selected))) as ex:
                gfuts = [ex.submit(gap_work, it) for it in gap_selected]
                for (gi, _), f in zip(gap_selected, gfuts):
                    try:
                        ce = f.result()
                        if ce is not None:
                            gap_results[gi] = ce
                    except llm.BudgetExceeded:
                        budget_hit = True
                        res.notes.append("Budgetgrenze in der Lückenprüfung erreicht")
                    except Exception as e:
                        res.notes.append(f"Lückenprüfung Chunk {gi} Fehler: {llm.safe_error(e)}")

    # 6. Zusammenführen
    ents: dict[str, Entity] = {}

    fallback_keys: set[str] = set()  # Typ stammt nur aus einer Relation (Platzhalter "organisation")

    def add_entity(name: str, typ: str, fallback: bool = False) -> str:
        k = normalize_entity(name)
        e = ents.get(k)
        if e is None:
            ents[k] = Entity(key=k, name=name, type=typ, aliases=[name])
            if fallback:
                fallback_keys.add(k)
        else:
            if name not in e.aliases:
                e.aliases.append(name)
            if k in fallback_keys and not fallback:
                e.type = typ
                fallback_keys.discard(k)
        return k

    rels: dict[tuple[str, str, str], Relation] = {}
    escalations = 0

    def merge(gi: int, ce: ChunkExtraction) -> None:
        for e in ce.entities:
            add_entity(e["name"], e["type"], e.get("fallback", False))
        for r in ce.relations:
            sk = add_entity(r.subject, "organisation", True)
            ok_ = add_entity(r.object, "organisation", True)
            key = (sk, r.predicate, ok_)
            rel = rels.get(key)
            if rel is None:
                rel = rels[key] = Relation(sk, r.predicate, ok_, r.zeitbezug, r.gate_status)
            if any(ev.chunk_index == gi and ev.quote == r.quote for ev in rel.evidences):
                continue  # gleiches Zitat aus demselben Abschnitt (Lückenprüfung) nicht doppelt
            rel.evidences.append(Evidence(r.quote, gi, res.sources[res.chunks[gi].source_idx].url, r.gate_status))
            if GATE_RANK[r.gate_status] > GATE_RANK[rel.status]:
                rel.status = r.gate_status

    for gi in sorted(results):
        if results[gi].escalated:
            escalations += 1
        merge(gi, results[gi])
    if settings.gap_check:
        ok_before = {k for k, r in rels.items() if r.status != "unbelegt"}
        for gi in sorted(gap_results):
            merge(gi, gap_results[gi])
        n_new = len({k for k, r in rels.items() if r.status != "unbelegt"} - ok_before)
        res.notes.append(f"Lückenprüfung: {len(gap_selected)} Abschnitte, +{n_new} Kanten")
    res.entities = list(ents.values())
    res.relations = sorted(rels.values(), key=lambda r: -GATE_RANK[r.status])

    evs = [e for r in res.relations for e in r.evidences]
    n_b = sum(1 for e in evs if e.gate_status == "belegt")
    n_u = sum(1 for e in evs if e.gate_status == "belegt_unscharf")
    n_x = sum(1 for e in evs if e.gate_status == "unbelegt")
    # 2026-10-06: eigener Schritt-Text fuer die Stationenleiste der Oberflaeche (Zitat-Gate-Ergebnis mit Zahlen)
    progress(f"Zitat-Gate: {n_b + n_u} von {len(evs)} Zitaten stehen in der Quelle")
    res.calls = list(tracker.calls)
    res.stats = {
        "n_sources_ok": ok_n,
        "n_chunks": len(res.chunks),
        "n_chunks_extracted": len(results),
        "n_relations": len(res.relations),
        "n_belegt": n_b,
        "n_unscharf": n_u,
        "n_unbelegt": n_x,
        "gate_quote": round((n_b + n_u) / len(evs), 3) if evs else None,
        "escalations": escalations,
        "cost_usd": round(tracker.total_usd, 6),
        "tokens": tracker.tokens(),
        "runtime_s": round(time.time() - t0, 1),
        "prompt_version": PROMPT_VERSION,
        "budget_exceeded": budget_hit,
    }
    return res


def run_and_store(question: str, n_sources: int = 10, urls: list[str] | None = None,
                  settings: Settings | None = None, progress: ProgressFn | None = None,
                  investigation_id: int | None = None, depth: int = 1) -> int:
    """Legt die Untersuchung an (oder nutzt investigation_id), führt sie aus und speichert. Gibt die ID zurück.

    depth > 1 (2026-10-06, B1): danach depth-1 Erweiterungsrunden (siehe deep_rounds)."""
    from . import db
    from .answer import check_total_budget

    settings = settings or get_settings()
    inv_id = investigation_id
    if inv_id is None:
        check_total_budget(settings)
        inv_id = db.create_investigation(question, n_sources, depth=depth)
    prefix = f"Runde 1 von {depth}: " if depth > 1 else ""
    # Jeder Aufruf wird sofort protokolliert, so gehen Kosten auch bei Abbruch nicht verloren.
    tracker = llm.CostTracker(settings.max_cost_per_investigation_usd,
                              on_call=lambda c: db.log_calls([c], investigation_id=inv_id))
    try:
        extra_kw = {"step_prefix": prefix} if prefix else {}
        res = run_investigation(question, n_sources, urls, settings, progress,
                                investigation_id=inv_id, tracker=tracker, **extra_kw)
        db.save_result(inv_id, res, write_calls=False, mark_done=False)
    except Exception as e:
        db.mark_failed(inv_id, llm.safe_error(e))
        raise
    # Namen zusammenführen: Fehler machen die fertige Untersuchung nicht kaputt
    from .resolve import resolve_safely
    (progress or _noop)("Namen zusammenführen")
    db.update_progress(inv_id, prefix + "Namen zusammenführen")
    try:
        resolve_safely(inv_id, settings=settings)
        if settings.verify:
            from .verify import verify_safely
            (progress or _noop)("Kanten prüfen")
            db.update_progress(inv_id, prefix + "Kanten prüfen")
            verify_safely(inv_id, settings=settings)
        if depth > 1:
            deep_rounds(inv_id, question, depth, settings=settings, progress=progress)
    finally:
        db.mark_done(inv_id)
    return inv_id


# ---- B1: gründliche Recherche ----

DEEP_QUESTIONS_PER_ROUND = 2
DEEP_SOURCES = 8
DEEP_TEMPLATE = "Welche Lieferanten, Kunden und Beteiligungen hat {name}?"
DEEP_STEP_TEMPLATE = "Lieferanten, Kunden und Beteiligungen von {name}"


def pick_targets(entities: list[dict], relations: list[dict], question: str, used: set[str],
                 n: int = DEEP_QUESTIONS_PER_ROUND) -> list[dict]:
    """Wählt Firmen (unternehmen/marke) für die nächste Erweiterungsrunde. Reine Funktion.

    Grad zählt über verlässliche Kanten (belegt/unscharf, nicht verworfen, Gate 2 nicht "traegt_nicht").
    Auswahl je Runde gemischt: zuerst eine in der Frage genannte Firma mit den wenigsten Kanten (Netz ausbauen),
    dann die Firma aus den 10 gradstärksten, die noch die wenigsten Kanten hat. Nie zweimal derselbe Name."""
    from .graphinfo import entity_in_question

    deg: dict[int, int] = {}
    for r in relations:
        if (r["status"] not in ("belegt", "belegt_unscharf") or r.get("user_decision") == "verworfen"
                or r.get("verify_verdict") == "traegt_nicht"):
            continue
        for k in (r["subject_id"], r["object_id"]):
            deg[k] = deg.get(k, 0) + 1
    inq = entity_in_question([question], entities)
    cands = [e for e in entities if e["type"] in ("unternehmen", "marke") and deg.get(e["id"], 0) >= 1
             and (e["name"] or "").strip().lower() not in used]
    picked: list[dict] = []

    def take(e: dict) -> None:
        picked.append(e)
        used.add((e["name"] or "").strip().lower())

    q_c = sorted((e for e in cands if e["id"] in inq), key=lambda e: (deg[e["id"]], e["id"]))
    if q_c and n > 0:
        take(q_c[0])
    top = sorted((e for e in cands if e not in picked), key=lambda e: (-deg[e["id"]], e["id"]))[:10]
    top.sort(key=lambda e: (deg[e["id"]], -e["id"]))
    for e in top:
        if len(picked) >= n:
            break
        take(e)
    rest = sorted((e for e in cands if e not in picked),
                  key=lambda e: (e["id"] not in inq, -deg[e["id"]], e["id"]))
    for e in rest:
        if len(picked) >= n:
            break
        take(e)
    return picked


def deep_rounds(inv_id: int, base_question: str, depth: int, settings: Settings | None = None,
                progress: ProgressFn | None = None) -> None:
    """Erweiterungsrunden 2..depth nach dem ersten Lauf. Status bleibt laeuft (der Aufrufer setzt fertig).
    Fehler einer Runde (auch Kostenbremse) beenden die Tiefenrecherche, die Untersuchung bleibt brauchbar,
    eine Notiz landet in stats_json.notes und in last_extend_error."""
    from . import db
    from .answer import check_total_budget
    from .resolve import resolve_safely

    settings = settings or get_settings()
    user_progress = progress or _noop
    used: set[str] = set()
    for rnd in range(2, depth + 1):
        db.set_round(inv_id, rnd)
        prefix = f"Runde {rnd} von {depth}: "
        data = db.load_investigation(inv_id, with_relevance=False)
        targets = pick_targets(data["entities"], data["relations"], base_question, used)
        if not targets:
            db.add_note(inv_id, f"Tiefenrecherche: Runde {rnd} ohne geeignete Firma übersprungen")
            break
        step_ids: list[int] = []
        try:
            for t in targets:
                label = DEEP_STEP_TEMPLATE.format(name=t["name"])
                msg = prefix + label
                user_progress(msg)
                db.update_progress(inv_id, msg)
                check_total_budget(settings)
                spent = db.investigation_cost(inv_id)
                if spent >= settings.max_deep_cost_usd:
                    raise llm.BudgetExceeded(f"Obergrenze Tiefenrecherche {settings.max_deep_cost_usd:.2f} USD "
                                             f"erreicht (bisher {spent:.4f} USD)")
                q = DEEP_TEMPLATE.format(name=t["name"])
                step_id = db.create_step(inv_id, q, "extend")
                tracker = llm.CostTracker(settings.max_cost_per_investigation_usd,
                                          on_call=lambda c: db.log_calls([c], investigation_id=inv_id))
                try:
                    res = run_investigation(q, DEEP_SOURCES, None, settings, progress, investigation_id=inv_id,
                                            tracker=tracker, skip_urls=db.source_urls(inv_id),
                                            context=base_question, step_prefix=prefix + label + ": ")
                    db.update_progress(inv_id, prefix + "Ergebnisse einfügen")
                    db.append_result(inv_id, res, step_id, write_calls=False)
                except Exception:
                    db.drop_step(step_id)
                    raise
                step_ids.append(step_id)
        except Exception as e:
            note = f"Tiefenrecherche in Runde {rnd} abgebrochen: {llm.safe_error(e)}"
            db.add_note(inv_id, note)
            db.set_extend_error(inv_id, note)
        extra = 0.0
        try:
            db.update_progress(inv_id, prefix + "Namen zusammenführen")
            r = resolve_safely(inv_id, settings=settings)
            extra = (r or {}).get("cost_usd", 0.0)
            if settings.verify:
                from .verify import verify_safely
                db.update_progress(inv_id, prefix + "Kanten prüfen")
                v = verify_safely(inv_id, settings=settings)
                extra += (v or {}).get("cost_usd", 0.0)
        finally:
            for k, sid in enumerate(step_ids):
                db.finalize_step(inv_id, sid, extra if k == len(step_ids) - 1 else 0.0)
        if len(step_ids) < len(targets):
            break  # Runde abgebrochen: keine weiteren Runden


def extend_and_store(inv_id: int, step_id: int, question: str, n_sources: int = 10,
                     urls: list[str] | None = None, settings: Settings | None = None,
                     progress: ProgressFn | None = None) -> dict:
    """Erweitert eine bestehende Untersuchung um die Ergebnisse einer weiteren Frage.

    Voraussetzung: db.begin_extend hat Status und Schritt angelegt. Bei Fehlern bleibt alles Bisherige
    erhalten (Status fertig, Fehler in last_extend_error). Gibt die Zählung von append_result zurück."""
    from . import db
    from .answer import check_total_budget
    from .resolve import resolve_safely

    settings = settings or get_settings()
    tracker = llm.CostTracker(settings.max_cost_per_investigation_usd,
                              on_call=lambda c: db.log_calls([c], investigation_id=inv_id))
    try:
        check_total_budget(settings)
        res = run_investigation(question, n_sources, urls, settings, progress, investigation_id=inv_id,
                                tracker=tracker, skip_urls=db.source_urls(inv_id))
        db.update_progress(inv_id, "Ergebnisse einfügen")
        info = db.append_result(inv_id, res, step_id, write_calls=False)
    except Exception as e:
        db.fail_extend(inv_id, step_id, llm.safe_error(e))
        raise
    extra = 0.0
    try:
        db.update_progress(inv_id, "Namen zusammenführen")
        r = resolve_safely(inv_id, settings=settings)
        extra = (r or {}).get("cost_usd", 0.0)
        if settings.verify:
            from .verify import verify_safely
            db.update_progress(inv_id, "Kanten prüfen")
            v = verify_safely(inv_id, settings=settings)
            extra += (v or {}).get("cost_usd", 0.0)
    finally:
        db.finish_extend(inv_id, step_id, extra)
    return info
