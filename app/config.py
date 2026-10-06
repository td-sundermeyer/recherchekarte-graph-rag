"""Settings aus Umgebungsvariablen. Der Key wird nie geloggt."""
from __future__ import annotations

import os
from dataclasses import dataclass


def _env(name: str, default: str) -> str:
    v = os.environ.get(name)
    return v if v not in (None, "") else default


@dataclass(frozen=True)
class Settings:
    extract_model: str = "gpt-5.4-nano"
    escalate_model: str = "gpt-5.4-mini"
    answer_model: str = "gpt-5.4-mini"
    embed_model: str = "text-embedding-3-small"
    searxng_url: str = "https://searxng.td-sundermeyer.de"
    db_path: str = "data/recherche.db"
    max_cost_per_investigation_usd: float = 0.25
    max_total_cost_usd: float = 5.0
    max_cost_per_question_usd: float = 0.05
    # Obergrenze für eine ganze Tiefenrecherche über alle Runden (Review 06.10., gemessen: Tiefe 3 kostete 14 Cent)
    max_deep_cost_usd: float = 0.60
    extract_reasoning_effort: str = "low"
    answer_reasoning_effort: str = "low"
    fetch_timeout: float = 10.0
    chunk_tokens: int = 800
    chunk_overlap: int = 100
    max_chunks_per_source: int = 8
    prefilter_top_n: int = 3
    # Kosinus-Untergrenze im Vorfilter (2026-10-05, R1): Abschnitte darunter werden nicht extrahiert, auch wenn
    # sie zu den Top-N ihrer Quelle gehören. Default 0.35 (Messung 3 Untersuchungen: 0 Hauptkanten verloren). 0 = aus. Messung siehe docs/fehler.md.
    prefilter_min_sim: float = 0.35
    extract_workers: int = 8  # parallele Extraktionsaufrufe (2026-10-05, vorher fest 4)
    # Lückenprüfung nach der Extraktion. Default AUS (2026-10-05): Messung +62 % Kosten (4,7 auf 7,6 Cent),
    # mehr Kanten (+16), aber Karte zerfiel stärker (9 statt 2 Komponenten). Einschalten mit GAP_CHECK=1.
    gap_check: bool = False
    basic_auth_user: str = ""
    basic_auth_pass: str = ""
    require_auth: bool = False
    verify: bool = True  # Gate 2 (inhaltliche Prüfung mit nano), 2026-10-05, VERIFY=0 schaltet ab
    verify_model: str = "gpt-5.4-nano"
    verify_reasoning_effort: str = "medium"  # Messung: low erkennt gute Kanten schlecht (docs/qualitaet.md)
    auto_resolve: bool = True  # beim Serverstart ungelöste Untersuchungen im Hintergrund zusammenführen

    @classmethod
    def from_env(cls) -> "Settings":
        d = cls()
        return cls(
            extract_model=_env("EXTRACT_MODEL", d.extract_model),
            escalate_model=_env("ESCALATE_MODEL", d.escalate_model),
            answer_model=_env("ANSWER_MODEL", d.answer_model),
            embed_model=_env("EMBED_MODEL", d.embed_model),
            searxng_url=_env("SEARXNG_URL", d.searxng_url).rstrip("/"),
            db_path=_env("DB_PATH", d.db_path),
            max_cost_per_investigation_usd=float(
                _env("MAX_COST_PER_INVESTIGATION_USD", str(d.max_cost_per_investigation_usd))
            ),
            max_total_cost_usd=float(_env("MAX_TOTAL_COST_USD", str(d.max_total_cost_usd))),
            max_cost_per_question_usd=float(
                _env("MAX_COST_PER_QUESTION_USD", str(d.max_cost_per_question_usd))
            ),
            max_deep_cost_usd=float(_env("MAX_DEEP_COST_USD", str(d.max_deep_cost_usd))),
            extract_reasoning_effort=_env("EXTRACT_REASONING_EFFORT", d.extract_reasoning_effort),
            answer_reasoning_effort=_env("ANSWER_REASONING_EFFORT", d.answer_reasoning_effort),
            fetch_timeout=float(_env("FETCH_TIMEOUT", str(d.fetch_timeout))),
            chunk_tokens=int(_env("CHUNK_TOKENS", str(d.chunk_tokens))),
            chunk_overlap=int(_env("CHUNK_OVERLAP", str(d.chunk_overlap))),
            max_chunks_per_source=int(_env("MAX_CHUNKS_PER_SOURCE", str(d.max_chunks_per_source))),
            prefilter_top_n=int(_env("PREFILTER_TOP_N", str(d.prefilter_top_n))),
            prefilter_min_sim=float(_env("PREFILTER_MIN_SIM", str(d.prefilter_min_sim))),
            extract_workers=max(1, int(_env("EXTRACT_WORKERS", str(d.extract_workers)))),
            gap_check=_env("GAP_CHECK", "1" if d.gap_check else "0").lower() in ("1", "true", "yes", "on"),
            basic_auth_user=_env("BASIC_AUTH_USER", ""),
            basic_auth_pass=_env("BASIC_AUTH_PASS", ""),
            require_auth=_env("REQUIRE_AUTH", "0").lower() in ("1", "true", "yes", "on"),
            verify=_env("VERIFY", "1" if d.verify else "0").lower() in ("1", "true", "yes", "on"),
            verify_model=_env("VERIFY_MODEL", d.verify_model),
            verify_reasoning_effort=_env("VERIFY_REASONING_EFFORT", d.verify_reasoning_effort),
            auto_resolve=_env("AUTO_RESOLVE", "1").lower() in ("1", "true", "yes", "on"),
        )


def get_settings() -> Settings:
    return Settings.from_env()


def get_openai_key() -> str | None:
    """Key aus os.environ, sonst unter Windows aus HKCU\\Environment. Nie loggen."""
    key = os.environ.get("OPENAI_API_KEY")
    if key:
        return key
    if os.name == "nt":
        try:
            import winreg

            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as k:
                value, _ = winreg.QueryValueEx(k, "OPENAI_API_KEY")
                if value:
                    return str(value)
        except OSError:
            pass
    return None
