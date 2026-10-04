import pytest

from app.normalize import normalize_entity, normalize_text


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
