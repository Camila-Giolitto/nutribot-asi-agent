import pytest

from nutribot.profile import (
    extract_profile, bmr, daily_targets, parse_age, parse_goal, parse_height, parse_sex, parse_weight,
)


@pytest.mark.parametrize("text,expected", [
    ("hombre", "male"), ("Mujer", "female"), ("soy varón", "male"), ("female", "female"),
    ("Male", "male"), ("F", "female"), ("no sé", None), ("hombre y mujer", None),
])
def test_parse_sex(text, expected):
    assert parse_sex(text) == expected


def test_parse_numbers():
    assert parse_age("tengo 30 años") == 30
    assert parse_age("5") is None
    assert parse_weight("70,5 kg") == 70.5
    assert parse_weight("1000") is None
    assert parse_height("170 cm") == 170
    assert parse_height("1.75") == pytest.approx(175)
    assert parse_height("abc") is None


@pytest.mark.parametrize("text,expected", [
    ("1", "gain"), ("2.", "balanced"), ("3", "lose"),
    ("ganar masa muscular", "gain"), ("dieta equilibrada", "balanced"), ("bajar de peso", "lose"),
    ("build muscle", "gain"), ("I want to lose weight", "lose"), ("quiero bajar 2 kilos", "lose"),
    ("4", None), ("no sé", None),
])
def test_parse_goal(text, expected):
    assert parse_goal(text) == expected


def test_mifflin_st_jeor():
    # Ejemplo de referencia: 10*70 + 6.25*175 - 5*30 = 1643.75
    assert bmr("male", 70, 175, 30) == pytest.approx(1648.75)
    assert bmr("female", 70, 175, 30) == pytest.approx(1482.75)


def test_daily_targets_by_goal():
    p = {"sex": "male", "weight": 70, "height": 175, "age": 30}
    bal = daily_targets(p, "balanced")
    assert bal.bmr == 1649
    assert bal.tdee == round(1648.75 * 1.375)
    assert daily_targets(p, "gain").calories == bal.calories + 300
    assert daily_targets(p, "lose").calories == bal.calories - 500
    assert daily_targets(p, "gain").protein_g == 126


def test_daily_targets_respects_minimum():
    p = {"sex": "female", "weight": 40, "height": 140, "age": 80}
    assert daily_targets(p, "lose").calories == 1200


@pytest.mark.parametrize("text,expected", [
    ("mujer, 30 años, 60 kg, 165 cm", {"sex": "female", "age": 30, "weight": 60.0, "height": 165.0}),
    ("hombre 1.80m 75kg 28", {"sex": "male", "height": 180.0, "weight": 75.0, "age": 28}),
    ("female 30 60 165", {"sex": "female", "age": 30, "weight": 60.0, "height": 165.0}),
    ("I'm 25 years old, 154 lbs", {"age": 25, "weight": pytest.approx(69.85, abs=0.01)}),
    ("tengo 30", {"age": 30}),
    ("mujer, quiero bajar de peso", {"sex": "female", "goal": "lose"}),
    ("tal vez", {}),
    ("1", {}),
])
def test_extract_profile(text, expected):
    assert extract_profile(text) == expected


def test_extract_profile_only_fills_missing_fields():
    assert extract_profile("60", missing=["weight", "height"]) == {"weight": 60.0}
    assert extract_profile("165", missing=["height"]) == {"height": 165.0}
    assert extract_profile("mujer 30", missing=["age"]) == {"age": 30}
