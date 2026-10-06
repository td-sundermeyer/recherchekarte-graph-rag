"""FastAPI-Anwendung: Oberfläche und JSON-API der Recherchekarte."""
from __future__ import annotations

import base64
import binascii
import json
import logging
import secrets
import sqlite3
import threading
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from starlette.concurrency import run_in_threadpool
from pydantic import BaseModel, Field

from . import db, llm
from .answer import TotalBudgetExceeded, answer_question, check_total_budget
from .config import get_settings
from .retrieval import find_paths, orient_path

STATIC_DIR = Path(__file__).parent / "static"
MAX_IMPORT_BYTES = 30 * 1024 * 1024
log = logging.getLogger("recherchekarte")
# Höchstens eine Recherche gleichzeitig (Kostenschutz)
_run_lock = threading.Semaphore(1)
# Kostenaufrufe je Untersuchung (Prüfen, Lagebild) nie parallel, und währenddessen kein Löschen/Erweitern (Review 06.10.)
_inv_busy: set[int] = set()
_inv_busy_guard = threading.Lock()


class _InvBusy:
    def __init__(self, inv_id: int):
        self.inv_id = inv_id

    def __enter__(self):
        with _inv_busy_guard:
            if self.inv_id in _inv_busy:
                raise HTTPException(409, "Für diese Untersuchung läuft gerade schon eine Prüfung oder ein Lagebild.")
            _inv_busy.add(self.inv_id)
        return self

    def __exit__(self, *exc):
        with _inv_busy_guard:
            _inv_busy.discard(self.inv_id)
        return False


def _is_inv_busy(inv_id: int) -> bool:
    with _inv_busy_guard:
        return inv_id in _inv_busy


def _resolve_pending() -> None:
    """Hintergrund beim Start: fertige Untersuchungen ohne aufgelöste Namen nacheinander zusammenführen
    (je ca. 0,1 Cent). Gleiche Sperre wie Recherchen, Gesamtbudget wird in resolve_investigation geprüft."""
    from .resolve import resolve_safely, unresolved_ids
    try:
        ids = unresolved_ids()
    except Exception as e:
        log.warning("Auflösung beim Start nicht möglich: %s", llm.safe_error(e))
        return
    for inv_id in ids:
        with _run_lock:
            try:
                r = resolve_safely(inv_id)
                if r:
                    log.info("Untersuchung %d aufgelöst: %d -> %d Entitäten", inv_id,
                             r["entities_before"], r["entities_after"])
            except Exception as e:  # nie abbrechen, nächste Untersuchung versuchen
                log.warning("Auflösung %d fehlgeschlagen: %s", inv_id, llm.safe_error(e))


@asynccontextmanager
async def lifespan(_: FastAPI):
    db.init_db()
    n = db.fail_stale_running()
    if n:
        log.warning("%d hängende Untersuchung(en) als Fehler markiert", n)
    s = get_settings()
    if s.auto_resolve:
        threading.Thread(target=_resolve_pending, daemon=True).start()
    if s.require_auth and not (s.basic_auth_user and s.basic_auth_pass):
        log.warning("REQUIRE_AUTH ist gesetzt, aber BASIC_AUTH_USER/BASIC_AUTH_PASS fehlen: "
                    "alle Pfade außer /healthz liefern 503")
    yield


app = FastAPI(title="Recherchekarte", lifespan=lifespan)


def _unauthorized() -> Response:
    return Response("Anmeldung erforderlich", status_code=401,
                    headers={"WWW-Authenticate": 'Basic realm="Recherchekarte"'})


def _cross_site(request: Request) -> bool:
    """Schreibende Anfragen von fremden Seiten abweisen (CSRF): Basic Auth schickt der Browser sonst mit.
    Ohne Origin und Sec-Fetch-Site (curl, Tests) wird nichts abgewiesen."""
    if request.method in ("GET", "HEAD", "OPTIONS"):
        return False
    if request.headers.get("sec-fetch-site", "") in ("cross-site", "same-site"):
        return True
    origin = request.headers.get("origin")
    if origin:
        from urllib.parse import urlsplit
        if origin == "null" or urlsplit(origin).netloc.lower() != request.headers.get("host", "").lower():
            return True
    return False


@app.middleware("http")
async def basic_auth(request: Request, call_next):
    s = get_settings()
    if request.url.path == "/healthz":
        return await call_next(request)
    if not (s.basic_auth_user and s.basic_auth_pass):
        if s.require_auth:
            return Response("Zugangsschutz nicht konfiguriert", status_code=503)
        if _cross_site(request):
            return Response("Anfrage von fremder Seite abgelehnt", status_code=403)
        return await call_next(request)
    header = request.headers.get("authorization", "")
    if not header.lower().startswith("basic "):
        return _unauthorized()
    try:
        user, _, pw = base64.b64decode(header[6:]).decode("utf-8").partition(":")
    except (binascii.Error, UnicodeDecodeError, ValueError):
        return _unauthorized()
    ok_user = secrets.compare_digest(user.encode(), s.basic_auth_user.encode())
    ok_pw = secrets.compare_digest(pw.encode(), s.basic_auth_pass.encode())
    if not (ok_user and ok_pw):
        return _unauthorized()
    if _cross_site(request):
        return Response("Anfrage von fremder Seite abgelehnt", status_code=403)
    return await call_next(request)


@app.get("/healthz")
def healthz():
    return {"ok": True}


@app.get("/")
def index():
    return FileResponse(STATIC_DIR / "index.html")


# ---- API ----

class NewInvestigation(BaseModel):
    question: str
    n_sources: int = Field(default=10, ge=1, le=20)
    urls: list[str] = Field(default_factory=list)
    depth: int = Field(default=1, ge=1, le=3)  # 1 schnell, 2, 3 gründlich (Erweiterungsrunden)


class ExtendBody(BaseModel):
    question: str
    n_sources: int = Field(default=10, ge=1, le=20)
    urls: list[str] = Field(default_factory=list)


class AskBody(BaseModel):
    question: str
    mode: str = "rag"


def _require(inv_id: int) -> None:
    if not any(r["id"] == inv_id for r in db.list_investigations()):
        raise HTTPException(404, f"Untersuchung {inv_id} nicht gefunden")


def _run_background(inv_id: int, question: str, n_sources: int, urls: list[str], depth: int = 1) -> None:
    from .pipeline import run_and_store
    try:
        run_and_store(question, n_sources=n_sources, urls=urls or None, investigation_id=inv_id, depth=depth)
    except Exception:  # Fehler stehen bereits über mark_failed in der Datenbank
        pass
    finally:
        _run_lock.release()


@app.post("/api/investigations")
def start_investigation(body: NewInvestigation):
    question = body.question.strip()
    if not question:
        raise HTTPException(400, "Die Frage darf nicht leer sein.")
    if len(question) > 500:
        raise HTTPException(400, "Die Frage darf höchstens 500 Zeichen lang sein.")
    urls = [u.strip() for u in body.urls if u.strip()]
    if len(urls) > 20:
        raise HTTPException(400, "Höchstens 20 eigene URLs.")
    for u in urls:
        if not (u.lower().startswith("http://") or u.lower().startswith("https://")):
            raise HTTPException(400, f"Nur http(s)-URLs erlaubt: {u[:80]}")
    try:
        check_total_budget(get_settings())
    except TotalBudgetExceeded as e:
        raise HTTPException(402, str(e))
    if not _run_lock.acquire(blocking=False):
        raise HTTPException(409, "Es läuft bereits eine Recherche")
    try:
        inv_id = db.create_investigation(question, body.n_sources, depth=body.depth)
        threading.Thread(target=_run_background, args=(inv_id, question, body.n_sources, urls, body.depth),
                         daemon=True).start()
    except Exception:
        _run_lock.release()
        raise
    return {"id": inv_id}


def _run_extend_background(inv_id: int, step_id: int, question: str, n_sources: int, urls: list[str]) -> None:
    from .pipeline import extend_and_store
    try:
        extend_and_store(inv_id, step_id, question, n_sources=n_sources, urls=urls or None)
    except Exception:  # Fehler steht über fail_extend in last_extend_error, die Untersuchung bleibt fertig
        pass
    finally:
        _run_lock.release()


@app.post("/api/investigations/{inv_id}/extend")
def extend_investigation(inv_id: int, body: ExtendBody):
    question = body.question.strip()
    if not question:
        raise HTTPException(400, "Die Frage darf nicht leer sein.")
    if len(question) > 500:
        raise HTTPException(400, "Die Frage darf höchstens 500 Zeichen lang sein.")
    urls = [u.strip() for u in body.urls if u.strip()]
    if len(urls) > 20:
        raise HTTPException(400, "Höchstens 20 eigene URLs.")
    for u in urls:
        if not (u.lower().startswith("http://") or u.lower().startswith("https://")):
            raise HTTPException(400, f"Nur http(s)-URLs erlaubt: {u[:80]}")
    _require(inv_id)
    if _is_inv_busy(inv_id):
        raise HTTPException(409, "Für diese Untersuchung läuft gerade eine Prüfung oder ein Lagebild.")
    try:
        check_total_budget(get_settings())
    except TotalBudgetExceeded as e:
        raise HTTPException(402, str(e))
    if not _run_lock.acquire(blocking=False):
        raise HTTPException(409, "Es läuft bereits eine Recherche")
    try:
        step_id = db.begin_extend(inv_id, question)
        if step_id is None:
            raise HTTPException(409, "Die Untersuchung ist nicht fertig und kann nicht erweitert werden.")
        threading.Thread(target=_run_extend_background, args=(inv_id, step_id, question, body.n_sources, urls),
                         daemon=True).start()
    except Exception:
        _run_lock.release()
        raise
    return {"id": inv_id, "step_id": step_id}


@app.get("/api/investigations")
def list_investigations():
    keys = ("id", "question", "status", "step", "created_at", "n_relations", "cost_usd", "depth", "round")
    return [{k: r.get(k) for k in keys} for r in db.list_investigations()]


@app.get("/api/investigations/{inv_id}/status")
def investigation_status(inv_id: int):
    for r in db.list_investigations():
        if r["id"] == inv_id:
            return {"status": r["status"], "step": r["step"], "error": r["error"],
                    "last_extend_error": r.get("last_extend_error"),
                    "depth": r.get("depth") or 1, "round": r.get("round") or 1}
    raise HTTPException(404, f"Untersuchung {inv_id} nicht gefunden")


@app.get("/api/investigations/{inv_id}")
def get_investigation(inv_id: int):
    try:
        return db.load_investigation(inv_id)
    except KeyError as e:
        raise HTTPException(404, str(e.args[0]))


@app.delete("/api/investigations/{inv_id}", status_code=204)
def delete_investigation(inv_id: int):
    """Löscht eine Untersuchung samt Quellen, Abschnitten, Graph und Fragen. 409 solange sie läuft.
    Aufrufprotokoll (llm_calls) bleibt ohne Bezug erhalten, damit die Gesamtkosten stimmen."""
    if _is_inv_busy(inv_id):
        raise HTTPException(409, "Für diese Untersuchung läuft gerade eine Prüfung oder ein Lagebild.")
    res = db.delete_investigation(inv_id)
    if res == "nicht_gefunden":
        raise HTTPException(404, f"Untersuchung {inv_id} nicht gefunden")
    if res == "laeuft":
        raise HTTPException(409, "Die Untersuchung läuft noch und kann nicht gelöscht werden.")
    return Response(status_code=204)


@app.post("/api/investigations/{inv_id}/ask")
def ask(inv_id: int, body: AskBody):
    q = body.question.strip()
    if not q:
        raise HTTPException(400, "Die Frage darf nicht leer sein.")
    if len(q) > 1000:
        raise HTTPException(400, "Die Frage ist zu lang (max. 1000 Zeichen).")
    if body.mode not in ("rag", "graph"):
        raise HTTPException(400, "mode muss 'rag' oder 'graph' sein.")
    _require(inv_id)
    try:
        return answer_question(inv_id, q, body.mode)
    except TotalBudgetExceeded as e:
        raise HTTPException(402, str(e))
    except llm.BudgetExceeded as e:
        raise HTTPException(402, f"Kostenbremse: {e}")
    except ValueError as e:
        raise HTTPException(400, str(e))
    except Exception as e:
        raise HTTPException(502, llm.safe_error(e))


@app.post("/api/investigations/{inv_id}/verify")
def verify_investigation_endpoint(inv_id: int):
    """Holt die inhaltliche Prüfung (Gate 2) für Kanten ohne Urteil nach. Läuft synchron (bis etwa eine Minute)."""
    from . import verify as verify_mod
    row = next((r for r in db.list_investigations() if r["id"] == inv_id), None)
    if row is None:
        raise HTTPException(404, f"Untersuchung {inv_id} nicht gefunden")
    if row["status"] == "laeuft" or row.get("extending"):
        raise HTTPException(409, "Die Untersuchung läuft noch und kann gerade nicht geprüft werden.")
    try:
        check_total_budget(get_settings())
    except TotalBudgetExceeded as e:
        raise HTTPException(402, str(e))
    try:
        with _InvBusy(inv_id):
            return verify_mod.verify_investigation(inv_id, get_settings())
    except HTTPException:
        raise
    except TotalBudgetExceeded as e:
        raise HTTPException(402, str(e))
    except llm.BudgetExceeded as e:
        raise HTTPException(402, f"Kostenbremse: {e}")
    except Exception as e:
        raise HTTPException(502, llm.safe_error(e))


class BriefingBody(BaseModel):
    force: bool = False


def _busy(inv_id: int) -> bool:
    row = next((r for r in db.list_investigations() if r["id"] == inv_id), None)
    return bool(row and (row["status"] == "laeuft" or row.get("extending")))


@app.post("/api/investigations/{inv_id}/briefing")
def create_briefing(inv_id: int, body: BriefingBody | None = None):
    """Lagebild (Analysten-Zusammenfassung mit Belegpflicht). Aus dem Cache, solange die Karte gleich bleibt."""
    from . import briefing as briefing_mod
    _require(inv_id)
    if _busy(inv_id):
        raise HTTPException(409, "Die Untersuchung läuft noch. Das Lagebild ist danach möglich.")
    try:
        with _InvBusy(inv_id):
            return briefing_mod.build_briefing(inv_id, get_settings(), force=bool(body and body.force))
    except HTTPException:
        raise
    except KeyError as e:
        raise HTTPException(404, str(e.args[0]))
    except TotalBudgetExceeded as e:
        raise HTTPException(402, str(e))
    except llm.BudgetExceeded as e:
        raise HTTPException(402, f"Kostenbremse: {e}")
    except ValueError as e:
        raise HTTPException(400, str(e))
    except Exception as e:
        raise HTTPException(502, llm.safe_error(e))


def _cached_briefing(inv_id: int) -> dict | None:
    """Gespeichertes Lagebild, wenn es zum aktuellen Kartenstand passt. Kein LLM. KeyError, wenn die Untersuchung fehlt."""
    from . import briefing as briefing_mod
    data = db.load_investigation(inv_id, with_relevance=False)
    sig = briefing_mod.signature(data["relations"], get_settings().answer_model)
    con = db.connect()
    try:
        return briefing_mod._cached(con, inv_id, sig)
    finally:
        con.close()


@app.get("/api/investigations/{inv_id}/briefing")
def get_briefing(inv_id: int):
    try:
        hit = _cached_briefing(inv_id)
    except KeyError as e:
        raise HTTPException(404, str(e.args[0]))
    if hit is None:
        raise HTTPException(404, "kein aktuelles Lagebild")
    return hit


@app.get("/api/investigations/{inv_id}/path")
def entity_path(inv_id: int, a: int, b: int):
    """Pfade zwischen zwei Entitäten (bis 6 Stationen, höchstens 3 Pfade) für die Oberfläche."""
    if a == b:
        raise HTTPException(400, "a und b müssen verschiedene Entitäten sein.")
    try:
        data = db.load_investigation(inv_id, with_relevance=False)
    except KeyError as e:
        raise HTTPException(404, str(e.args[0]))
    ids = {e["id"] for e in data["entities"]}
    for x in (a, b):
        if x not in ids:
            raise HTTPException(404, f"Entität {x} nicht in Untersuchung {inv_id}")
    rels = data["relations"]
    by_id = {r["id"]: r for r in rels}
    out = []
    for rids in find_paths([a, b], rels, max_hops=6, max_paths=3):
        steps = orient_path(rids, by_id, a)
        for st in steps:
            r = by_id[st["relation_id"]]
            st["predicate"] = r["predicate"]
            st["status"] = r["status"]
        out.append(steps)
    return {"paths": out}


@app.get("/api/investigations/{inv_id}/suggestions")
def investigation_suggestions(inv_id: int):
    """Bis zu 6 Folgefragen, deterministisch aus dem Graphen (kein LLM, kostenlos), 2026-10-05."""
    from .graphinfo import suggestions
    try:
        data = db.load_investigation(inv_id, with_relevance=False)
    except KeyError as e:
        raise HTTPException(404, str(e.args[0]))
    from .graphinfo import entity_in_question
    ents = data["entities"]
    inq = entity_in_question([data["investigation"]["question"], *(st["question"] for st in data["steps"])], ents)
    for e in ents:
        e["in_question"] = e["id"] in inq
    return {"suggestions": suggestions(ents, data["relations"])}


class DecisionBody(BaseModel):
    decision: str | None = None


@app.post("/api/relations/{rel_id}/decision")
def set_decision(rel_id: int, body: DecisionBody):
    try:
        found = db.set_decision(rel_id, body.decision)
    except ValueError as e:
        raise HTTPException(400, str(e))
    if not found:
        raise HTTPException(404, f"Kante {rel_id} nicht gefunden")
    return {"id": rel_id, "user_decision": body.decision}


@app.get("/api/investigations/{inv_id}/export")
def export(inv_id: int):
    try:
        data = db.export_investigation(inv_id)
    except KeyError as e:
        raise HTTPException(404, str(e.args[0]))
    return Response(json.dumps(data, ensure_ascii=False), media_type="application/json",
                    headers={"Content-Disposition": f'attachment; filename="recherche-{inv_id}.json"'})


@app.get("/api/investigations/{inv_id}/report")
def report(inv_id: int):
    """Bericht als Markdown-Download, rein aus der Datenbank (2026-10-05)."""
    from .report import build_report
    try:
        data = db.load_investigation(inv_id, with_relevance=False)
    except KeyError as e:
        raise HTTPException(404, str(e.args[0]))
    try:
        brief = _cached_briefing(inv_id)
    except Exception:  # der Bericht darf nie am Lagebild scheitern
        brief = None
    return Response(build_report(data, briefing=brief), media_type="text/markdown; charset=utf-8",
                    headers={"Content-Disposition": f'attachment; filename="recherche-{inv_id}.md"'})


@app.post("/api/import")
async def import_(request: Request):
    try:
        if int(request.headers.get("content-length") or 0) > MAX_IMPORT_BYTES:
            raise HTTPException(413, "Import zu groß (max. 30 MB)")
    except ValueError:
        raise HTTPException(400, "Ungültiger Content-Length")
    body = bytearray()
    async for part in request.stream():
        body += part
        if len(body) > MAX_IMPORT_BYTES:
            raise HTTPException(413, "Import zu groß (max. 30 MB)")
    try:
        data = json.loads(bytes(body))
        if not isinstance(data, dict):
            raise ValueError("JSON-Objekt erwartet")
        new_id = await run_in_threadpool(db.import_investigation, data)
        if not data["investigation"].get("entities_resolved"):
            from .resolve import resolve_safely
            await run_in_threadpool(resolve_safely, new_id)  # Fehler dürfen den Import nicht scheitern lassen
        return {"id": new_id}
    except HTTPException:
        raise
    except (ValueError, KeyError, TypeError, sqlite3.Error) as e:
        raise HTTPException(400, "Import fehlgeschlagen: " + llm.safe_error(e))


@app.get("/api/chunks/{chunk_id}")
def get_chunk(chunk_id: int):
    c = db.get_chunk(chunk_id)
    if c is None:
        raise HTTPException(404, f"Abschnitt {chunk_id} nicht gefunden")
    return c


@app.get("/api/costs")
def costs():
    rows = db.costs_breakdown()
    agg: dict[str, dict] = {}
    for r in rows:
        a = agg.setdefault(r["purpose"], {"purpose": r["purpose"], "n": 0, "tokens_in": 0,
                                           "tokens_out": 0, "cost_usd": 0.0})
        a["n"] += r["n"]
        a["tokens_in"] += r["tokens_in"] or 0
        a["tokens_out"] += r["tokens_out"] or 0
        a["cost_usd"] += r["cost_usd"] or 0.0
    return {"total_usd": db.total_cost_usd(),
            "by_purpose": sorted(agg.values(), key=lambda x: -x["cost_usd"])}


app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
