from app.conflicts import find_conflicts


def rel(i, s, o, p, z="aktuell", d=None):
    return {"id": i, "subject_id": s, "object_id": o, "predicate": p, "zeitbezug": z, "user_decision": d}


def test_gehoert_und_konkurriert():
    res = find_conflicts([rel(1, 1, 2, "gehoert_zu"), rel(2, 2, 1, "konkurriert_mit")])
    assert len(res) == 1 and res[0][:2] == (1, 2)


def test_gehoert_beide_richtungen():
    res = find_conflicts([rel(1, 1, 2, "gehoert_zu"), rel(2, 2, 1, "gehoert_zu")])
    assert len(res) == 1 and "beide Richtungen" in res[0][2]


def test_aktuell_vs_historisch():
    res = find_conflicts([rel(1, 1, 2, "liefert_an", "aktuell"), rel(2, 1, 2, "liefert_an", "historisch")])
    assert len(res) == 1
    # andere Richtung ist kein Widerspruch
    assert find_conflicts([rel(1, 1, 2, "liefert_an", "aktuell"), rel(2, 2, 1, "liefert_an", "historisch")]) == []


def test_kein_widerspruch_und_verworfen():
    assert find_conflicts([rel(1, 1, 2, "gehoert_zu"), rel(2, 1, 3, "konkurriert_mit")]) == []
    assert find_conflicts([rel(1, 1, 2, "gehoert_zu"), rel(2, 2, 1, "gehoert_zu", d="verworfen")]) == []
