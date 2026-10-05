import pytest

from app.normalize import abbreviation_in_parens, normalize_entity, normalize_text


@pytest.mark.parametrize(
    "a,b",
    [
        ("Volkswagen AG", "Volkswagen"),
        ("BMW Group", "BMW"),
        ("Siemens AG", "siemens"),
        ("Tesla, Inc.", "Tesla"),
        ("Contemporary Amperex Technology Co., Ltd.", "Contemporary Amperex Technology"),
        ("Mercedes-Benz GmbH", "Mercedes Benz"),
        ("Allianz SE", "allianz"),
        ("  Volkswagen   AG ", "VOLKSWAGEN"),
    ],
)
def test_entity_equal(a, b):
    assert normalize_entity(a) == normalize_entity(b)


def test_catl_stays():
    assert normalize_entity("CATL") == "catl"


def test_only_legal_form_falls_back():
    assert normalize_entity("Group") == "group"


def test_legal_form_only_as_word():
    assert normalize_entity("Seat") == "seat"
    assert normalize_entity("Agfa") == "agfa"


def test_text_quotes_and_dashes():
    assert normalize_text("„Hallo“ – ‚Welt‘") == '"hallo" - \'welt\''


def test_text_whitespace_and_case():
    assert normalize_text("  Foo \n\t BAR  ") == "foo bar"


def test_parens_and_limited_company_removed():
    assert normalize_entity("Taiwan Semiconductor Manufacturing Company Limited (TSM)") == \
        normalize_entity("Taiwan Semiconductor Manufacturing Company")
    assert normalize_entity("CATL (China)") == "catl"


@pytest.mark.parametrize(
    "a,b",
    [
        ("Volkswagen Aktiengesellschaft", "Volkswagen"),
        ("Volkswagen-Konzern", "Volkswagen"),
        ("Volkswagen Group", "Volkswagen"),
        ("Bosch GmbH", "Bosch Gesellschaft mbH"),
        ("Siemens Holding", "Siemens"),
        ("Foo Incorporated", "Foo"),
        ("Telefonica S.A.", "Telefonica"),
        ("Philips N.V.", "Philips"),
        ("Enel S.p.A.", "Enel"),
        ("Toyota K.K.", "Toyota"),
        ("Volvo AB", "Volvo"),
        ("Equinor ASA", "Equinor"),
        ("Nokia Oyj", "Nokia"),
        ("Acme Ltd.", "Acme"),
        ("Acme Corp.", "Acme"),
        ("Acme Co.", "Acme"),
    ],
)
def test_new_legal_forms(a, b):
    assert normalize_entity(a) == normalize_entity(b)


def test_new_legal_forms_only_whole_words():
    assert normalize_entity("Abbott") == "abbott"
    assert normalize_entity("Kkr") == "kkr"
    assert normalize_entity("Spain Spa Resorts") == "spain resorts"


@pytest.mark.parametrize(
    "name,abbr",
    [
        ("Bayerische Motoren Werke Aktiengesellschaft (BMW)", "bmw"),
        ("Taiwan Semiconductor Manufacturing Co. (TSMC)", "tsmc"),
        ("Sony (TYO:6758)", None),
        ("CATL (China)", None),
        ("Volkswagen (2024)", None),
        ("Foo (A)", None),
        ("Foo (ABCDEFG)", None),
        ("Foo (AG)", None),
        ("Foo (USA)", None),
        ("Foo (20)", None),
        ("BMW", None),
        ("Foo (H2)", "h2"),
    ],
)
def test_abbreviation_in_parens(name, abbr):
    assert abbreviation_in_parens(name) == abbr


def test_possessive_and_leading_article():
    assert normalize_entity("Toyota’s 2027 Highlander EV") == normalize_entity("Toyota 2027 Highlander EV")
    assert normalize_entity("Volkswagen's MEB platform") == "volkswagen meb platform"
    assert normalize_entity("the EXIST program") == normalize_entity("EXIST program")
    assert normalize_entity("The") == "the"
    assert normalize_entity("Theranos") == "theranos"
