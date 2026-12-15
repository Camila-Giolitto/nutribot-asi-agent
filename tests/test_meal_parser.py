import pytest

from nutribot.foods import lookup_food
from nutribot.meal_parser import MAX_ITEMS, MealItem, parse_meal


def test_example_from_spec():
    assert parse_meal("2 huevos, tostada, café con leche") == [
        MealItem("huevos", 2, None),
        MealItem("tostada", 1, None),
        MealItem("café con leche", 1, None),
    ]


@pytest.mark.parametrize("text,expected", [
    ("200g de pollo", MealItem("pollo", 1, 200)),
    ("200 gr pollo", MealItem("pollo", 1, 200)),
    ("1,5 kg de papa", MealItem("papa", 1, 1500)),
    ("una taza de arroz", MealItem("arroz", 1, 240)),
    ("1/2 palta", MealItem("palta", 0.5, None)),
    ("medio aguacate", MealItem("aguacate", 0.5, None)),
    ("two slices of bread", MealItem("bread", 2, None)),
    ("an apple", MealItem("apple", 1, None)),
    ("Comí el arroz", MealItem("arroz", 1, None)),
    ("200 g de jamón", MealItem("jamón", 1, 200)),
])
def test_quantities_and_units(text, expected):
    assert parse_meal(text) == [expected]


def test_splits_on_and_y_and_newlines():
    names = [i.name for i in parse_meal("arroz y pollo\nensalada and 1 apple; banana + yogur")]
    assert names == ["arroz", "pollo", "ensalada", "apple", "banana", "yogur"]


def test_splits_con_when_not_a_known_dish():
    assert [i.name for i in parse_meal("2 panes con manteca")] == ["panes", "manteca"]
    assert [i.name for i in parse_meal("coffee with milk")] == ["coffee with milk"]


def test_ignores_garbage_and_caps_items():
    assert parse_meal(" , , 123 , ") == []
    assert len(parse_meal(", ".join(["manzana"] * 20))) == MAX_ITEMS


def test_lookup_food_spanish_plural_and_partial():
    info, known = lookup_food("huevos")
    assert known and info.query == "egg whole cooked hard-boiled" and info.portion_g == 50
    info, known = lookup_food("pechuga de pollo grillada")
    assert known and info.query.startswith("chicken breast")
    info, known = lookup_food("papas fritas")
    assert info.query == "french fries"


def test_lookup_food_unknown_uses_text():
    info, known = lookup_food("Quinoa")
    assert not known and info.query == "quinoa" and info.portion_g == 100
