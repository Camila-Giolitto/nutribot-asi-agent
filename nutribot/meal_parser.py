"""Convierte una comida en texto libre en una lista de items con cantidad."""

from __future__ import annotations

import re
from dataclasses import dataclass

from .foods import PORTION_UNITS, UNIT_GRAMS, exact_food
from .i18n import normalize, strip_accents

MAX_ITEMS = 10

_NUMBER_WORDS = {
    "un": 1, "una": 1, "uno": 1, "a": 1, "an": 1, "one": 1,
    "dos": 2, "two": 2, "tres": 3, "three": 3, "cuatro": 4, "four": 4,
    "cinco": 5, "five": 5, "seis": 6, "six": 6,
    "medio": 0.5, "media": 0.5, "half": 0.5,
    "par": 2, "couple": 2,
}
_FILLER = (
    "comi", "desayune", "almorce", "cene", "tome", "i ate", "i had", "ate", "had",
    "para el desayuno", "de desayuno", "for breakfast", "for lunch", "for dinner",
    "hoy", "today", "un poco de", "some", "el", "la", "los", "las", "the", "mi", "my",
)
_SPLIT = re.compile(r"(?<!\d),|,(?!\d)|[;\n+&]| y | and ", re.IGNORECASE)
_WITH = re.compile(r" con | with ")


@dataclass(frozen=True)
class MealItem:
    name: str  # nombre como lo escribio el usuario (minusculas, con tildes)
    quantity: float  # cantidad de unidades/porciones (si grams es None)
    grams: float | None  # gramos explicitos si el usuario uso una unidad de peso/volumen


def _parse_amount(token: str) -> float | None:
    token = token.replace(",", ".")
    if re.fullmatch(r"\d+/\d+", token):
        num, den = token.split("/")
        return float(num) / float(den) if float(den) else None
    if re.fullmatch(r"\d+(?:\.\d+)?", token):
        return float(token)
    return _NUMBER_WORDS.get(token)


def _strip_filler(text: str) -> str:
    changed = True
    while changed:
        changed = False
        for filler in _FILLER:
            if normalize(text).startswith(filler + " "):
                text = text[len(filler) + 1:].strip()
                changed = True
    return text


def parse_item(part: str) -> MealItem | None:
    # Minusculas pero con tildes, para mostrar "café" y no "cafe".
    # strip_accents conserva la longitud, asi que normalize() sirve para comparar.
    text = _strip_filler(" ".join(part.lower().split()).strip(" .!?:"))
    # "200g" -> "200 g"
    text = re.sub(r"^(\d+(?:[.,]\d+)?)([a-z]+)\b", r"\1 \2", text)
    tokens = text.split()
    if not tokens:
        return None

    quantity, grams = 1.0, None
    amount = _parse_amount(strip_accents(tokens[0]))
    if amount is not None and len(tokens) > 1:
        tokens = tokens[1:]
        unit = strip_accents(tokens[0])
        if unit in UNIT_GRAMS and len(tokens) > 1:
            grams = amount * UNIT_GRAMS[unit]
            tokens = tokens[1:]
        elif unit in PORTION_UNITS and len(tokens) > 1:
            quantity = amount
            tokens = tokens[1:]
        else:
            quantity = amount
        if tokens and tokens[0] in ("de", "of") and len(tokens) > 1:
            tokens = tokens[1:]

    name = " ".join(tokens).strip()
    if not re.search(r"[a-z]", normalize(name)) or quantity <= 0 or (grams is not None and grams <= 0):
        return None
    return MealItem(name=name, quantity=quantity, grams=grams)


def _split_with(item: MealItem) -> list[MealItem]:
    """"pan con manteca" -> pan + manteca; "cafe con leche" queda entero (esta en el catalogo)."""
    if not _WITH.search(item.name) or exact_food(item.name):
        return [item]
    first, *rest = [p.strip() for p in _WITH.split(item.name) if p.strip()]
    extras = [MealItem(name=name, quantity=1.0, grams=None) for name in rest]
    return [MealItem(name=first, quantity=item.quantity, grams=item.grams), *extras]


def parse_meal(text: str) -> list[MealItem]:
    items: list[MealItem] = []
    for part in _SPLIT.split(" " + text + " "):
        item = parse_item(part)
        if item:
            items.extend(_split_with(item))
    return items[:MAX_ITEMS]
