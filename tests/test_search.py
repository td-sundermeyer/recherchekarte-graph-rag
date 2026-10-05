from app.search import fallback_query


def test_fallback_query_drops_question_words():
    q = fallback_query("Welche Kunden hat TSMC und wer konkurriert mit TSMC?")
    assert "Welche" not in q and "TSMC" in q and "Kunden" in q


from app.search import is_useful_url, strip_added_names


def test_strip_added_names_removes_names_not_in_question():
    q = "Welche Hersteller liefern Kamerasensoren für Apple und Samsung?"
    assert strip_added_names("Apple iPhone sensor supplier Sony", q) == "Apple sensor supplier"


def test_strip_added_names_keeps_question_names():
    q = "Welche Kunden hat TSMC?"
    assert strip_added_names("TSMC customers", q) == "TSMC customers"


def test_useful_url():
    assert not is_useful_url("https://www.apple.com/de/")
    assert not is_useful_url("https://www.catl.com/")
    assert not is_useful_url("https://www.amazon.de/Handys/b?node=1")
    assert is_useful_url("https://www.heise.de/news/BMW-startet-Batterieproduktion-123.html")


def test_strip_keeps_german_nouns():
    q = "Welche Batteriezellenhersteller beliefern Volkswagen und BMW?"
    assert strip_added_names("CATL Volkswagen Belieferung", q) == "Volkswagen Belieferung"
    assert strip_added_names("BMW Batteriezellen Hersteller", q) == "BMW Batteriezellen Hersteller"


def test_comparison_reviews_filtered():
    assert not is_useful_url("https://www.digitaltrends.com/photography/fujifilm-x-t4-vs-sony-a6600/")
    assert not is_useful_url("https://www.trustedreviews.com/versus/fujifilm-x-h2-vs-sony-a7-iv-4287489")
    assert is_useful_url("https://www.techtimes.com/articles/322329/20260730/sony-bids-tamron-deal.htm")
