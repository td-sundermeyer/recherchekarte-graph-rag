from __future__ import annotations

from dataclasses import dataclass
from urllib.parse import urlparse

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
