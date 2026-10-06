from app import extract
from app.prompts import EXTRACT_SYSTEM, EXTRACT_SYSTEM_V3, EXTRACT_SYSTEM_V5, PROMPT_VERSION


def test_v5_active_and_derived_from_v3():
    assert PROMPT_VERSION == "V5"
    assert EXTRACT_SYSTEM is EXTRACT_SYSTEM_V5 and extract.EXTRACT_SYSTEM is EXTRACT_SYSTEM_V5
    assert "proper names" in EXTRACT_SYSTEM_V5 and "list of competitors" in EXTRACT_SYSTEM_V5
    # Rest bleibt V3 (Zeitbezug, Richtung)
    assert EXTRACT_SYSTEM_V3.split("Predicates")[1] == EXTRACT_SYSTEM_V5.split("Predicates")[1]
