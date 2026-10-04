from app.search import fallback_query


def test_fallback_query_drops_question_words():
    q = fallback_query("Welche Kunden hat TSMC und wer konkurriert mit TSMC?")
    assert "Welche" not in q and "TSMC" in q and "Kunden" in q
