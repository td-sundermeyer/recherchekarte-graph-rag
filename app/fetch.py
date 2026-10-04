from __future__ import annotations

import asyncio
from dataclasses import dataclass
from datetime import datetime, timezone

import httpx
import trafilatura

from .config import Settings, get_settings

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36"
)
# Wikipedia und andere sperren gefälschte Browser-Kennungen, wollen aber eine ehrliche Bot-Kennung
BOT_USER_AGENT = "Recherchekarte/0.1 (Kursprojekt; https://td-sundermeyer.de)"
MIN_TEXT = 300


@dataclass
class Source:
    url: str
    title: str
    text: str
    fetched_at: str
    ok: bool
    error: str | None = None


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


async def _fetch_one(client: httpx.AsyncClient, sem: asyncio.Semaphore, url: str) -> Source:
    async with sem:
        try:
            r = await client.get(url)
            if r.status_code == 403:
                r = await client.get(url, headers={"User-Agent": BOT_USER_AGENT})
            if r.status_code >= 400:
                return Source(url, "", "", _now(), False, f"HTTP {r.status_code}")
            ctype = r.headers.get("content-type", "").lower()
            if "html" not in ctype:
                return Source(url, "", "", _now(), False, f"Kein HTML ({ctype or 'unbekannt'})")
            html = r.text
            text = await asyncio.to_thread(
                trafilatura.extract,
                html,
                include_comments=False,
                include_tables=True,
                favor_precision=True,
            )
            title = ""
            try:
                meta = await asyncio.to_thread(trafilatura.extract_metadata, html)
                title = (meta.title or "") if meta else ""
            except Exception:
                pass
            if not text or len(text) < MIN_TEXT:
                return Source(url, title, text or "", _now(), False, "Text zu kurz oder leer")
            return Source(url, title, text, _now(), True, None)
        except Exception as e:
            return Source(url, "", "", _now(), False, f"{type(e).__name__}: {e}"[:200])


async def _fetch_all(urls: list[str], settings: Settings) -> list[Source]:
    sem = asyncio.Semaphore(6)
    headers = {"User-Agent": USER_AGENT, "Accept": "text/html,application/xhtml+xml;q=0.9,*/*;q=0.8"}
    async with httpx.AsyncClient(
        timeout=settings.fetch_timeout, follow_redirects=True, headers=headers
    ) as client:
        return list(await asyncio.gather(*(_fetch_one(client, sem, u) for u in urls)))


def fetch_all(urls: list[str], settings: Settings | None = None) -> list[Source]:
    settings = settings or get_settings()
    return asyncio.run(_fetch_all(urls, settings))
