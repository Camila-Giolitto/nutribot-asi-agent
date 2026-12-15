"""Cliente minimo de USDA FoodData Central (valores cada 100 g)."""

from __future__ import annotations

import logging
import threading
from dataclasses import dataclass

import requests

log = logging.getLogger(__name__)

SEARCH_URL = "https://api.nal.usda.gov/fdc/v1/foods/search"
# Estos tipos de datos reportan nutrientes cada 100 g.
DATA_TYPES = ["Foundation", "SR Legacy", "Survey (FNDDS)"]
TIMEOUT = (3.0, 5.0)  # (conexion, lectura) en segundos

# Ids de nutrientes de FDC. Energia: 1008 (kcal); Foundation a veces solo trae
# la energia Atwater (2047/2048).
_ENERGY_IDS = (1008, 2047, 2048)
_MACRO_IDS = {"protein": 1003, "carbs": 1005, "fat": 1004}


class USDAError(Exception):
    """USDA no respondio o respondio con error (red, timeout, cuota)."""


@dataclass(frozen=True)
class Nutrients:
    description: str
    fdc_id: int
    kcal: float
    protein: float
    carbs: float
    fat: float


def parse_food(food: dict) -> Nutrients | None:
    """Extrae kcal y macros (por 100 g) de un resultado de /foods/search."""
    values: dict[int, float] = {}
    for n in food.get("foodNutrients", []):
        nid, value = n.get("nutrientId"), n.get("value")
        if nid is None or value is None:
            continue
        if nid in _ENERGY_IDS and str(n.get("unitName", "")).upper() != "KCAL":
            continue
        values.setdefault(nid, float(value))
    kcal = next((values[i] for i in _ENERGY_IDS if i in values), None)
    if kcal is None:
        return None
    return Nutrients(
        description=str(food.get("description", "")),
        fdc_id=int(food.get("fdcId", 0)),
        kcal=kcal,
        **{name: values.get(nid, 0.0) for name, nid in _MACRO_IDS.items()},
    )


class USDAClient:
    def __init__(self, api_key: str, session: requests.Session | None = None):
        self._api_key = api_key
        self._session = session or requests.Session()
        self._cache: dict[str, Nutrients | None] = {}
        self._lock = threading.Lock()

    def search(self, query: str) -> Nutrients | None:
        """Mejor coincidencia para `query`, o None si no hay. Lanza USDAError si falla la API."""
        key = query.strip().lower()
        with self._lock:
            if key in self._cache:
                return self._cache[key]
        try:
            resp = self._session.post(
                SEARCH_URL,
                # La clave va en un header para que nunca aparezca en URLs ni logs.
                headers={"X-Api-Key": self._api_key},
                json={"query": key, "dataType": DATA_TYPES, "pageSize": 5},
                timeout=TIMEOUT,
            )
            resp.raise_for_status()
            foods = resp.json().get("foods", [])
        except (requests.RequestException, ValueError) as exc:
            log.warning("USDA request failed: %s", type(exc).__name__)
            raise USDAError(type(exc).__name__) from None
        result = next((n for n in map(parse_food, foods) if n), None)
        with self._lock:
            self._cache[key] = result
        return result
