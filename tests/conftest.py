"""Gemeinsame Testeinstellungen: nie ein echter OpenAI-Aufruf, kein Auflösen beim Serverstart."""
import pytest


@pytest.fixture(autouse=True)
def _no_real_api(monkeypatch):
    from app import llm

    def blocked():
        raise RuntimeError("Echter API-Aufruf in Tests gesperrt")
    monkeypatch.setattr(llm, "get_client", blocked)
    monkeypatch.setenv("AUTO_RESOLVE", "0")
