from pathlib import Path

DOCKERFILE = Path(__file__).resolve().parent.parent / "Dockerfile"


def test_no_literal_backslash_n():
    # Vorfall 05.10.: wörtliches "\n" im ENV-Block hätte den Build gebrochen
    assert r"\n" not in DOCKERFILE.read_text(encoding="utf-8")


def test_env_and_runtime_settings():
    text = DOCKERFILE.read_text(encoding="utf-8")
    assert "FROM python:3.12" in text
    assert "REQUIRE_AUTH=1" in text
    assert "DB_PATH=/data/recherche.db" in text
    assert "USER " in text and "HEALTHCHECK" in text
    # Jede ENV-Fortsetzungszeile endet mit Backslash oder ist die letzte des Blocks
    lines = text.splitlines()
    i = next(k for k, l in enumerate(lines) if l.startswith("ENV "))
    while lines[i].rstrip().endswith("\\"):
        i += 1
        assert "=" in lines[i]
