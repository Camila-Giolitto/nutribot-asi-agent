import pytest

from nutribot.nutrition import ItemResult, MealResult
from nutribot.profile import DailyTargets
from nutribot.recommendations import recommend

TARGETS = DailyTargets(bmr=1500, tdee=2000, calories=2000, protein_g=120)


def meal(kcal, protein, carbs, fat):
    return MealResult([ItemResult("x", 100, False, "ok", kcal, protein, carbs, fat)])


@pytest.mark.parametrize("goal", ["gain", "balanced", "lose"])
@pytest.mark.parametrize("lang", ["es", "en"])
def test_always_two_or_three_tips(goal, lang):
    for m in (meal(100, 2, 20, 1), meal(1200, 60, 100, 50), meal(500, 30, 50, 15)):
        tips = recommend(goal, m, TARGETS, lang)
        assert 2 <= len(tips) <= 3
        assert len(set(tips)) == len(tips)


def test_gain_low_protein_meal_asks_for_protein():
    tips = recommend("gain", meal(300, 10, 50, 5), TARGETS, "en")
    assert "10 g of protein" in tips[0] and "~30 g" in tips[0]


def test_lose_big_fatty_meal():
    tips = recommend("lose", meal(1000, 40, 50, 60), TARGETS, "es")
    assert "50%" in tips[0]
    assert "grasas" in tips[1]


def test_balanced_carb_heavy_meal():
    tips = recommend("balanced", meal(400, 5, 90, 2), TARGETS, "en")
    assert "90%" in tips[0]
