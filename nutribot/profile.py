"""Parseo del perfil y calculo de calorias diarias (Mifflin-St Jeor)."""

from __future__ import annotations

import re
from dataclasses import dataclass

from .i18n import normalize

AGE_RANGE = (15, 100)
WEIGHT_RANGE = (30, 300)  # kg
HEIGHT_RANGE = (120, 230)  # cm

# No preguntamos el nivel de actividad: asumimos actividad ligera.
ACTIVITY_FACTOR = 1.375
GOAL_ADJUST = {"gain": 300, "balanced": 0, "lose": -500}
MIN_CALORIES = {"male": 1500, "female": 1200}
# Gramos de proteina por kg de peso corporal, segun objetivo.
PROTEIN_PER_KG = {"gain": 1.8, "balanced": 1.2, "lose": 1.6}
GOALS = ("gain", "balanced", "lose")

_MALE = {"hombre", "masculino", "varon", "male", "man", "masc", "h"}
_FEMALE = {"mujer", "femenino", "female", "woman", "fem", "f"}


def parse_sex(text: str) -> str | None:
    words = set(re.findall(r"[a-z]+", normalize(text)))
    is_male = bool(words & _MALE)
    is_female = bool(words & _FEMALE)
    if is_male == is_female:
        return None
    return "male" if is_male else "female"


def _first_number(text: str) -> float | None:
    match = re.search(r"\d+(?:[.,]\d+)?", text)
    if not match:
        return None
    return float(match.group().replace(",", "."))


def _in_range(value: float | None, bounds: tuple[int, int]) -> float | None:
    if value is None or not bounds[0] <= value <= bounds[1]:
        return None
    return value


def parse_age(text: str) -> int | None:
    value = _in_range(_first_number(text), AGE_RANGE)
    return int(value) if value is not None else None


def parse_weight(text: str) -> float | None:
    return _in_range(_first_number(text), WEIGHT_RANGE)


def parse_height(text: str) -> float | None:
    value = _first_number(text)
    if value is not None and value < 3:  # lo escribieron en metros: 1.70
        value *= 100
    return _in_range(value, HEIGHT_RANGE)


_GOAL_WORDS = {
    "gain": ("ganar", "masa", "musculo", "muscular", "gain", "muscle", "build", "bulk"),
    "balanced": ("equilibrada", "equilibrio", "balanceada", "mantener", "balanced", "balance", "maintain", "healthy"),
    "lose": ("bajar", "perder", "adelgazar", "lose", "weight loss", "cut", "slim"),
}


def parse_goal(text: str) -> str | None:
    norm = normalize(text)
    option = re.fullmatch(r"\(?([123])[.)]?", norm)
    if option:
        return GOALS[int(option.group(1)) - 1]
    words = set(re.findall(r"[a-z0-9]+", norm))
    found = [
        goal
        for goal, keys in _GOAL_WORDS.items()
        if any((k in norm) if " " in k else (k in words) for k in keys)
    ]
    return found[0] if len(found) == 1 else None


def bmr(sex: str, weight_kg: float, height_cm: float, age: int) -> float:
    """Metabolismo basal con la ecuacion de Mifflin-St Jeor."""
    base = 10 * weight_kg + 6.25 * height_cm - 5 * age
    return base + 5 if sex == "male" else base - 161


@dataclass(frozen=True)
class DailyTargets:
    bmr: int
    tdee: int
    calories: int
    protein_g: int


def daily_targets(profile: dict, goal: str) -> DailyTargets:
    base = bmr(profile["sex"], profile["weight"], profile["height"], profile["age"])
    tdee = base * ACTIVITY_FACTOR
    target = max(tdee + GOAL_ADJUST[goal], MIN_CALORIES[profile["sex"]])
    protein = profile["weight"] * PROTEIN_PER_KG[goal]
    return DailyTargets(round(base), round(tdee), round(target), round(protein))
