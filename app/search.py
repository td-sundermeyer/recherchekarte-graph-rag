from __future__ import annotations

from dataclasses import dataclass
from urllib.parse import urlparse

import re

import httpx

from .config import Settings, get_settings

MAX_PER_DOMAIN = 3


@dataclass
class SearchHit:
    url: str
    title: str
    snippet: str
    engine: str


def search(query: str, n: int, settings: Settings | None = None) -> list[SearchHit]:
    settings = settings or get_settings()
    hits: list[SearchHit] = []
    seen: set[str] = set()
    per_domain: dict[str, int] = {}
    with httpx.Client(timeout=20, follow_redirects=True) as client:
        for page in (1, 2, 3):
            if len(hits) >= n:
                break
            try:
                r = client.get(
                    f"{settings.searxng_url}/search",
                    params={"q": query, "format": "json", "pageno": page},
                )
                r.raise_for_status()
                results = r.json().get("results", [])
            except Exception:
                break
            if not results:
                break
            for item in results:
                url = (item.get("url") or "").strip()
                if not url or url in seen or ".pdf" in url.lower():
                    continue
                dom = urlparse(url).netloc.lower()
                if per_domain.get(dom, 0) >= MAX_PER_DOMAIN:
                    continue
                seen.add(url)
                per_domain[dom] = per_domain.get(dom, 0) + 1
                hits.append(
                    SearchHit(
                        url=url,
                        title=item.get("title") or "",
                        snippet=item.get("content") or "",
                        engine=item.get("engine") or "",
                    )
                )
                if len(hits) >= n:
                    break
    return hits


# Füllwörter, an denen Suchmaschinen sonst hängen bleiben ("Welche ..." liefert Duden-Seiten)
_STOP = set("""welche welcher welches welchen wer wie was wo wann warum gibt es hat haben ist sind
der die das den dem des ein eine einen einem und oder mit von zu zur zum im in an auf für bei
aus als auch sich nicht noch nur wird werden zwischen über unter
which who what where when why how does do is are the a an of and or with to for in on by""".split())


def fallback_query(question: str) -> str:
    words = re.findall(r"[\w.&+-]+", question)
    kept = [w for w in words if w.lower() not in _STOP]
    return " ".join(kept) or question


def search_many(queries: list[str], n: int, settings: Settings | None = None) -> list[SearchHit]:
    """Mehrere Suchanfragen, Treffer abwechselnd zusammenführen (Vielfalt), Domain-Grenze gilt gesamt."""
    settings = settings or get_settings()
    lists = [search(q, n, settings) for q in queries if q.strip()]
    hits: list[SearchHit] = []
    seen: set[str] = set()
    per_domain: dict[str, int] = {}
    for i in range(max((len(l) for l in lists), default=0)):
        for l in lists:
            if i >= len(l) or len(hits) >= n:
                continue
            h = l[i]
            dom = urlparse(h.url).netloc.lower()
            if h.url in seen or per_domain.get(dom, 0) >= MAX_PER_DOMAIN:
                continue
            seen.add(h.url)
            per_domain[dom] = per_domain.get(dom, 0) + 1
            hits.append(h)
    return hits
