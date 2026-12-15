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


PROFILE_FIELDS = ("sex", "age", "weight", "height")

# numero + unidad opcional, sobre texto normalizado (sin tildes: "años" -> "anos")
_NUMBER_UNIT = re.compile(
    r"(\d+(?:[.,]\d+)?)\s*(kgs?|kilos?|lbs?|cms?|mts?|metros?|m|anos?|years?|yrs?|yo)?\b"
)
_UNIT_FIELD = {
    "kg": "weight", "kgs": "weight", "kilo": "weight", "kilos": "weight", "lb": "weight", "lbs": "weight",
    "cm": "height", "cms": "height", "m": "height", "mt": "height", "mts": "height",
    "metro": "height", "metros": "height",
    "ano": "age", "anos": "age", "year": "age", "years": "age", "yrs": "age", "yo": "age",
}
_PARSERS = {"age": parse_age, "weight": parse_weight, "height": parse_height}


def extract_profile(text: str, missing: tuple[str, ...] | list[str] = PROFILE_FIELDS) -> dict:
    """Saca del mensaje todos los datos del perfil que pueda (solo los que faltan).

    "mujer, 30 años, 60 kg, 1,65" -> {"sex": "female", "age": 30, "weight": 60.0, "height": 165.0}
    Los numeros con unidad van a su campo. Los numeros sin unidad: si es < 3 es una
    altura en metros; el resto se asigna en orden a los campos que faltan (edad, peso,
    altura), que es el orden en que los pedimos. Un valor fuera de rango se descarta.
    Tambien devuelve "goal" si el mensaje menciona un objetivo.
    """
    norm = normalize(text)
    found: dict = {}
    if "sex" in missing and (sex := parse_sex(norm)):
        found["sex"] = sex

    unitless: list[str] = []
    for number, unit in _NUMBER_UNIT.findall(norm):
        number = number.replace(",", ".")
        field = _UNIT_FIELD.get(unit)
        if field is None and float(number) < 3:
            field = "height"
        if field is None:
            unitless.append(number)
            continue
        if unit in ("lb", "lbs"):
            number = str(float(number) * 0.4536)
        if field in missing and field not in found:
            value = _PARSERS[field](number)
            if value is not None:
                found[field] = value

    for number in unitless:
        field = next((f for f in ("age", "weight", "height") if f in missing and f not in found), None)
        if field is None:
            break
        value = _PARSERS[field](number)
        if value is not None:
            found[field] = value

    if any(w in norm for keys in _GOAL_WORDS.values() for w in keys if len(w) > 3):
        goal = parse_goal(norm)
        if goal:
            found["goal"] = goal
    return found
