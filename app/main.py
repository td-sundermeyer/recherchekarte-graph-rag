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

STATIC_DIR = Path(__file__).parent / "static"
MAX_IMPORT_BYTES = 30 * 1024 * 1024
log = logging.getLogger("recherchekarte")
# Höchstens eine Recherche gleichzeitig (Kostenschutz)
_run_lock = threading.Semaphore(1)


@asynccontextmanager
async def lifespan(_: FastAPI):
    db.init_db()
    n = db.fail_stale_running()
    if n:
        log.warning("%d hängende Untersuchung(en) als Fehler markiert", n)
    s = get_settings()
    if s.require_auth and not (s.basic_auth_user and s.basic_auth_pass):
        log.warning("REQUIRE_AUTH ist gesetzt, aber BASIC_AUTH_USER/BASIC_AUTH_PASS fehlen: "
                    "alle Pfade außer /healthz liefern 503")
    yield


app = FastAPI(title="Recherchekarte", lifespan=lifespan)


def _unauthorized() -> Response:
    return Response("Anmeldung erforderlich", status_code=401,
                    headers={"WWW-Authenticate": 'Basic realm="Recherchekarte"'})


@app.middleware("http")
async def basic_auth(request: Request, call_next):
    s = get_settings()
    if request.url.path == "/healthz":
        return await call_next(request)
    if not (s.basic_auth_user and s.basic_auth_pass):
        if s.require_auth:
            return Response("Zugangsschutz nicht konfiguriert", status_code=503)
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


class AskBody(BaseModel):
    question: str
    mode: str = "rag"


def _require(inv_id: int) -> None:
    if not any(r["id"] == inv_id for r in db.list_investigations()):
        raise HTTPException(404, f"Untersuchung {inv_id} nicht gefunden")


def _run_background(inv_id: int, question: str, n_sources: int, urls: list[str]) -> None:
    from .pipeline import run_and_store
    try:
        run_and_store(question, n_sources=n_sources, urls=urls or None, investigation_id=inv_id)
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
        inv_id = db.create_investigation(question, body.n_sources)
        threading.Thread(target=_run_background, args=(inv_id, question, body.n_sources, urls),
                         daemon=True).start()
    except Exception:
        _run_lock.release()
        raise
    return {"id": inv_id}


@app.get("/api/investigations")
def list_investigations():
    keys = ("id", "question", "status", "step", "created_at", "n_relations", "cost_usd")
    return [{k: r.get(k) for k in keys} for r in db.list_investigations()]


@app.get("/api/investigations/{inv_id}/status")
def investigation_status(inv_id: int):
    for r in db.list_investigations():
        if r["id"] == inv_id:
            return {"status": r["status"], "step": r["step"], "error": r["error"]}
    raise HTTPException(404, f"Untersuchung {inv_id} nicht gefunden")


@app.get("/api/investigations/{inv_id}")
def get_investigation(inv_id: int):
    try:
        return db.load_investigation(inv_id)
    except KeyError as e:
        raise HTTPException(404, str(e.args[0]))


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
        return {"id": await run_in_threadpool(db.import_investigation, data)}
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
