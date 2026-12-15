"""Recomendaciones concretas (2 o 3) segun el objetivo y la comida analizada."""

from __future__ import annotations

from .i18n import t
from .nutrition import MealResult
from .profile import DailyTargets

MEALS_PER_DAY = 4


def _pct(part_kcal: float, total_kcal: float) -> int:
    return round(100 * part_kcal / total_kcal) if total_kcal > 0 else 0


def recommend(goal: str, meal: MealResult, targets: DailyTargets, lang: str) -> list[str]:
    kcal, protein = round(meal.kcal), round(meal.protein)
    fat_pct = _pct(meal.fat * 9, meal.kcal)
    carb_pct = _pct(meal.carbs * 4, meal.kcal)
    day_pct = _pct(meal.kcal, targets.calories)
    protein_per_meal = round(targets.protein_g / MEALS_PER_DAY)
    kcal_per_meal = round(targets.calories / MEALS_PER_DAY)

    # (condicion, clave, parametros) en orden de prioridad; las ultimas son genericas.
    if goal == "gain":
        rules = [
            (protein < protein_per_meal * 0.8, "rec_gain_protein", {"protein": protein, "per_meal": protein_per_meal}),
            (kcal < kcal_per_meal * 0.7, "rec_gain_kcal", {"kcal": kcal, "per_meal": kcal_per_meal}),
            (carb_pct < 40, "rec_gain_carbs", {}),
            (True, "rec_gain_spread", {"protein_day": targets.protein_g}),
            (True, "rec_gain_carbs", {}),
        ]
    elif goal == "lose":
        rules = [
            (day_pct > 35, "rec_lose_big", {"kcal": kcal, "pct": day_pct}),
            (fat_pct > 35, "rec_lose_fat", {"fat_pct": fat_pct}),
            (protein < 20, "rec_lose_protein", {"protein": protein}),
            (True, "rec_lose_veg", {}),
            (True, "rec_lose_drinks", {}),
        ]
    else:
        rules = [
            (carb_pct > 60, "rec_bal_carbs", {"carb_pct": carb_pct}),
            (protein < 15, "rec_bal_protein", {"protein": protein}),
            (True, "rec_bal_plate", {}),
            (True, "rec_bal_fiber", {}),
        ]

    out: list[str] = []
    seen: set[str] = set()
    for applies, key, params in rules:
        if applies and key not in seen:
            out.append(t(lang, key, **params))
            seen.add(key)
        if len(out) == 3:
            break
    return out
