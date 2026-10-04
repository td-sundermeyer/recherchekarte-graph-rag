from app.gate import FUZZY_THRESHOLD, gate

CHUNK = (
    "Der chinesische Batteriehersteller CATL liefert Zellen an Volkswagen. "
    "Auch BMW bezieht Batterien von dem Unternehmen. "
    "Mercedes-Benz plant eine Kooperation."
)


def test_exact():
    q = "Der chinesische Batteriehersteller CATL liefert Zellen an Volkswagen."
    assert gate(q, CHUNK, ["CATL"], ["Volkswagen"]) == "belegt"


def test_typographic_quotes_and_dash():
    chunk = "Der Chef sagte: „Mercedes–Benz und CATL arbeiten zusammen“, heißt es."
    q = 'Der Chef sagte: "Mercedes-Benz und CATL arbeiten zusammen", heißt es.'
    assert gate(q, chunk, ["CATL"], ["Mercedes-Benz"]) == "belegt"


def test_case_insensitive():
    assert gate("CATL LIEFERT ZELLEN AN VOLKSWAGEN", CHUNK, ["CATL"], ["Volkswagen"]) == "belegt"


def test_whitespace():
    q = "CATL   liefert\nZellen   an Volkswagen."
    assert gate(q, CHUNK, ["CATL"], ["Volkswagen"]) == "belegt"


def test_fuzzy_just_above():
    q = "Auch BMW bezieht Batterien vom dem Unternehmen."
    assert gate(q, CHUNK, ["BMW"], ["CATL"]) == "belegt_unscharf"


def test_fuzzy_below():
    q = "Auch BMW kauft Akkus bei einem anderen Lieferanten aus Asien."
    assert gate(q, CHUNK, ["BMW"], ["CATL"]) == "unbelegt"


def test_empty_quote():
    assert gate("", CHUNK, ["BMW"], ["CATL"]) == "unbelegt"
    assert gate("   ", CHUNK, ["BMW"], ["CATL"]) == "unbelegt"


def test_missing_entity():
    q = "Auch BMW bezieht Batterien von dem Unternehmen."
    assert gate(q, CHUNK, ["BMW"], ["Tesla"]) == "unbelegt"
    assert gate(q, CHUNK, ["Audi"], ["CATL"]) == "unbelegt"


def test_alias_hits():
    q = "Der chinesische Batteriehersteller CATL liefert Zellen an Volkswagen."
    assert gate(q, CHUNK, ["Contemporary Amperex", "CATL"], ["VW", "Volkswagen AG"]) == "belegt"


def test_legal_form_in_name():
    q = "Der chinesische Batteriehersteller CATL liefert Zellen an Volkswagen."
    assert gate(q, CHUNK, ["CATL Co., Ltd."], ["Volkswagen AG"]) == "belegt"


def test_threshold_constant():
    assert FUZZY_THRESHOLD == 90


def test_entity_only_in_chunk_not_in_quote_is_unscharf():
    chunk = "CATL baut ein Werk in Erfurt. Abnehmer sind unter anderem BMW und Mercedes-Benz."
    quote = "Abnehmer sind unter anderem BMW und Mercedes-Benz."
    assert gate(quote, chunk, ["CATL"], ["BMW"]) == "belegt_unscharf"


def test_both_entities_in_quote_stays_belegt():
    chunk = "Svolt beliefert aktuell Stellantis. Die Batterien sind im e-C3 zu finden."
    assert gate("Svolt beliefert aktuell Stellantis.", chunk, ["Svolt"], ["Stellantis"]) == "belegt"


def test_short_name_needs_word_boundary():
    chunk = "He said that Tesla buys cells from CATL."
    assert gate("He said that Tesla buys cells from CATL.", chunk, ["AI"], ["Tesla"]) == "unbelegt"
    chunk2 = "AI chips are bought by Tesla."
    assert gate("AI chips are bought by Tesla.", chunk2, ["AI"], ["Tesla"]) == "belegt"
