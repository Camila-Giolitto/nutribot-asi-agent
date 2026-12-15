"""Analiza una comida: parsea, busca cada item en USDA (en paralelo) y suma."""

from __future__ import annotations

import logging
from concurrent.futures import ThreadPoolExecutor, wait
from dataclasses import dataclass, field
from typing import Callable

from .foods import lookup_food
from .meal_parser import MealItem, parse_meal
from .usda import Nutrients, USDAError

# Funcion de busqueda: query -> Nutrients | None (lanza USDAError si falla).
Lookup = Callable[[str], Nutrients | None]

log = logging.getLogger(__name__)

TOTAL_TIMEOUT = 10.0  # segundos para todas las busquedas juntas (el agente corta a los 15)


@dataclass(frozen=True)
class ItemResult:
    name: str
    grams: float
    estimated: bool  # porcion por defecto (el usuario no dio gramos)
    status: str  # "ok" | "not_found" | "error"
    kcal: float = 0.0
    protein: float = 0.0
    carbs: float = 0.0
    fat: float = 0.0


@dataclass
class MealResult:
    items: list[ItemResult] = field(default_factory=list)

    def _sum(self, attr: str) -> float:
        return sum(getattr(i, attr) for i in self.items if i.status == "ok")

    @property
    def kcal(self) -> float:
        return self._sum("kcal")

    @property
    def protein(self) -> float:
        return self._sum("protein")

    @property
    def carbs(self) -> float:
        return self._sum("carbs")

    @property
    def fat(self) -> float:
        return self._sum("fat")

    @property
    def found_any(self) -> bool:
        return any(i.status == "ok" for i in self.items)


def _grams_for(item: MealItem, portion_g: float) -> tuple[float, bool]:
    if item.grams is not None:
        return item.grams, False
    return item.quantity * portion_g, True


def _scale(item: MealItem, grams: float, estimated: bool, n: Nutrients) -> ItemResult:
    f = grams / 100.0
    return ItemResult(
        name=item.name, grams=grams, estimated=estimated, status="ok",
        kcal=n.kcal * f, protein=n.protein * f, carbs=n.carbs * f, fat=n.fat * f,
    )


def analyze_items(items: list[MealItem], lookup: Lookup, total_timeout: float = TOTAL_TIMEOUT) -> MealResult:
    if not items:
        return MealResult()
    infos = [lookup_food(item.name)[0] for item in items]
    pool = ThreadPoolExecutor(max_workers=min(5, len(items)))
    try:
        futures = [pool.submit(lookup, info.query) for info in infos]
        wait(futures, timeout=total_timeout)
        results = []
        for item, info, fut in zip(items, infos, futures):
            grams, estimated = _grams_for(item, info.portion_g)
            nutrients, status = None, "error"
            if fut.done() and not fut.cancelled():
                try:
                    nutrients = fut.result()
                    status = "ok" if nutrients else "not_found"
                except USDAError:
                    status = "error"
                except Exception:  # un bug en un item no tumba toda la respuesta
                    log.exception("Unexpected error looking up a food item")
                    status = "error"
            if nutrients:
                results.append(_scale(item, grams, estimated, nutrients))
            else:
                results.append(ItemResult(item.name, grams, estimated, status))
        return MealResult(results)
    finally:
        # No esperamos a las busquedas lentas: la respuesta tiene que salir ya.
        pool.shutdown(wait=False, cancel_futures=True)


def analyze_meal(text: str, lookup: Lookup, total_timeout: float = TOTAL_TIMEOUT) -> MealResult:
    return analyze_items(parse_meal(text), lookup, total_timeout)
