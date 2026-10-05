from __future__ import annotations

from dataclasses import dataclass
from urllib.parse import urlparse

import re

import httpx

from .config import Settings, get_settings

MAX_PER_DOMAIN = 3

# Seiten, die nie Beziehungen zwischen Unternehmen belegen (Shops, Logins, Hilfeseiten, JS-Plattformen).
# Eingeführt 2026-10-04, weil die allgemeine Suche bei Bing solche Treffer massenhaft lieferte.
# msn.com (05.10.): Artikel werden per JavaScript nachgeladen, der Abruf liefert immer leeren Text.
JUNK_DOMAINS = (
    "msn.com", "amazon.", "ebay.", "idealo.", "mediamarkt.", "saturn.de", "bauhaus.", "otto.de", "mobile.de",
    "akkushop.", "testsieger.", "scholar.google.", "support.google.", "accounts.google.",
    "appleid.apple.", "icloud.com", "music.apple.", "store.apple.com", "support.apple.com",
    "answers.com", "wikihow.", "x.com", "twitter.com", "facebook.com", "instagram.com",
    "linkedin.com", "youtube.com", "tiktok.com", "pinterest.", "reddit.com", "quora.com",
)
_LANG_PATH = re.compile(r"^/([a-z]{2}([-_][a-z]{2})?/?)?(index\.html?)?$", re.I)


def is_useful_url(url: str) -> bool:
    p = urlparse(url)
    host = p.netloc.lower()
    if any(j in host for j in JUNK_DOMAINS):
        return False
    path = (p.path or "/").lower()
    # Vergleichstests ("x-t4-vs-a6600", "/versus/") listen Produktmerkmale, keine Beziehungen (05.10.)
    if "-vs-" in path or "/versus/" in path:
        return False
    # Reine Startseiten ("/", "/de/", "/en-us") enthalten fast nie belegte Beziehungen
    return not _LANG_PATH.match(p.path or "/")


@dataclass
class SearchHit:
    url: str
    title: str
    snippet: str
    engine: str


def search(query: str, n: int, settings: Settings | None = None, categories: str = "general") -> list[SearchHit]:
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
                    params={"q": query, "format": "json", "pageno": page, "categories": categories},
                )
                r.raise_for_status()
                results = r.json().get("results", [])
            except Exception:
                break
            if not results:
                break
            for item in results:
                url = (item.get("url") or "").strip()
                if not url or url in seen or ".pdf" in url.lower() or not is_useful_url(url):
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


def _related_to_question(word: str, q_words: list[str]) -> bool:
    """Gleiches Wort, Teilwort oder gleicher Wortanfang (Belieferung ~ beliefern, Hersteller in
    Batteriezellenhersteller). Damit bleiben deutsche Substantive erhalten."""
    w = word.lower()
    if len(w) < 4:
        return w in q_words
    return any(w in q or q in w or (len(q) >= 5 and w[:5] == q[:5]) for q in q_words)


def strip_added_names(query: str, question: str) -> str:
    """Entfernt Namen, die das Modell aus eigenem Wissen ergänzt hat (Selection Bias).
    Kandidat ist jedes großgeschriebene Wort oder Wort mit Großbuchstaben im Inneren (iPhone, CATL);
    es bleibt nur, wenn es mit einem Wort der Frage zusammenhängt."""
    q_words = [w.lower() for w in re.findall(r"[\w&+-]+", question)]
    kept = []
    for w in query.split():
        core = w.strip(".,;:!?()\"'")
        looks_like_name = bool(core) and (core[0].isupper() or any(ch.isupper() for ch in core[1:]))
        if looks_like_name and not _related_to_question(core, q_words):
            continue
        kept.append(w)
    return " ".join(kept)


def search_many(queries: list[str], n: int, settings: Settings | None = None) -> list[SearchHit]:
    """Erst News (Beziehungen stehen meist in Meldungen), dann allgemeine Suche zum Auffüllen.
    Innerhalb jeder Kategorie Treffer der Anfragen abwechselnd mischen. Domain-Grenze gilt gesamt."""
    settings = settings or get_settings()
    hits: list[SearchHit] = []
    seen: set[str] = set()
    per_domain: dict[str, int] = {}
    for cat in ("news", "general"):
        if len(hits) >= n:
            break
        lists = [search(q, n, settings, categories=cat) for q in queries if q.strip()]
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
