import time

import pytest
import requests

from nutribot.meal_parser import MealItem
from nutribot.nutrition import analyze_items, analyze_meal
from nutribot.usda import USDAClient, USDAError, parse_food

SEARCH_RESPONSE = {
    "foods": [
        {"fdcId": 9, "description": "Without energy", "foodNutrients": []},
        {
            "fdcId": 748967,
            "description": "Eggs, Grade A, Large, egg whole",
            "foodNutrients": [
                {"nutrientId": 1003, "unitName": "G", "value": 12.4},
                {"nutrientId": 1004, "unitName": "G", "value": 9.96},
                {"nutrientId": 1005, "unitName": "G", "value": 0.96},
                {"nutrientId": 1008, "unitName": "kJ", "value": 598},
                {"nutrientId": 1008, "unitName": "KCAL", "value": 143},
            ],
        },
    ]
}


class FakeResponse:
    def __init__(self, payload, status=200):
        self.payload, self.status_code = payload, status

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(f"{self.status_code}")

    def json(self):
        return self.payload


class FakeSession:
    def __init__(self, response=None, exc=None):
        self.response, self.exc, self.calls = response, exc, []

    def post(self, url, **kwargs):
        self.calls.append((url, kwargs))
        if self.exc:
            raise self.exc
        return self.response


def test_parse_food_uses_kcal_not_kj():
    n = parse_food(SEARCH_RESPONSE["foods"][1])
    assert (n.kcal, n.protein, n.carbs, n.fat) == (143, 12.4, 0.96, 9.96)


def test_parse_food_falls_back_to_atwater_energy():
    food = {"fdcId": 1, "description": "x", "foodNutrients": [{"nutrientId": 2047, "unitName": "KCAL", "value": 50}]}
    assert parse_food(food).kcal == 50
    assert parse_food({"foodNutrients": []}) is None


def test_client_skips_results_without_energy_and_caches():
    session = FakeSession(FakeResponse(SEARCH_RESPONSE))
    client = USDAClient("secret-key", session=session)
    assert client.search("Egg").fdc_id == 748967
    assert client.search("egg ").fdc_id == 748967
    assert len(session.calls) == 1


def test_client_sends_key_in_header_with_timeout():
    session = FakeSession(FakeResponse({"foods": []}))
    assert USDAClient("secret-key", session=session).search("unicorn") is None
    url, kwargs = session.calls[0]
    assert "secret-key" not in url
    assert kwargs["headers"]["X-Api-Key"] == "secret-key"
    assert kwargs["timeout"]


@pytest.mark.parametrize("session", [
    FakeSession(exc=requests.Timeout()),
    FakeSession(FakeResponse({}, status=429)),
])
def test_client_errors_become_usda_error_without_leaking_key(session, caplog):
    with pytest.raises(USDAError):
        USDAClient("secret-key", session=session).search("egg")
    assert "secret-key" not in caplog.text


def test_analyze_meal_scales_per_100g(lookup):
    meal = analyze_meal("2 huevos, tostada, café con leche", lookup)
    egg, toast, coffee = meal.items
    assert (egg.grams, egg.estimated) == (100, True)
    assert egg.kcal == pytest.approx(155)
    assert toast.kcal == pytest.approx(293 * 0.3)
    assert coffee.grams == 240
    assert meal.kcal == pytest.approx(155 + 87.9 + 72)
    assert meal.protein == pytest.approx(12.6 + 2.7 + 3.84)


def test_analyze_meal_explicit_grams_not_estimated(lookup):
    item = analyze_meal("200 g de pollo", lookup).items[0]
    assert (item.grams, item.estimated, item.kcal) == (200, False, pytest.approx(330))


def test_analyze_meal_marks_not_found_and_errors(lookup):
    lookup.fail = {"rice white long-grain regular enriched cooked"}
    meal = analyze_meal("quinoa, arroz, pollo", lookup)
    assert [i.status for i in meal.items] == ["not_found", "error", "ok"]
    assert meal.kcal == pytest.approx(165 * 1.5)


def test_analyze_items_respects_total_timeout():
    def slow(query):
        time.sleep(2)
        return None

    start = time.monotonic()
    meal = analyze_items([MealItem("pollo", 1, None)], slow, total_timeout=0.2)
    assert time.monotonic() - start < 1
    assert meal.items[0].status == "error"
