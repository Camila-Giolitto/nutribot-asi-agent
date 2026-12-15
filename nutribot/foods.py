"""Diccionario ES/EN -> busqueda en USDA, porciones por defecto y unidades."""

from __future__ import annotations

import re
from dataclasses import dataclass

from .i18n import normalize


@dataclass(frozen=True)
class FoodInfo:
    query: str  # texto de busqueda en USDA (ingles)
    portion_g: float  # porcion tipica de 1 unidad


# Cada entrada: (busqueda USDA, gramos de una porcion), y sus nombres ES/EN.
_CATALOG: list[tuple[str, float, tuple[str, ...]]] = [
    ("egg whole cooked hard-boiled", 50, ("huevo", "egg", "huevo duro", "huevo revuelto", "boiled egg", "scrambled egg")),
    ("egg white raw", 33, ("clara", "clara de huevo", "egg white")),
    ("bread white toasted", 30, ("tostada", "toast", "pan tostado")),
    ("bread white commercially prepared", 30, ("pan", "bread", "pan blanco", "white bread")),
    ("bread whole wheat", 30, ("pan integral", "whole wheat bread", "wholemeal bread")),
    ("coffee brewed", 240, ("cafe", "coffee", "cafe negro", "black coffee")),
    ("coffee latte", 240, ("cafe con leche", "coffee with milk", "latte", "cortado")),
    ("tea brewed", 240, ("te", "tea", "infusion")),
    ("milk whole", 240, ("leche", "milk", "leche entera", "whole milk")),
    ("milk nonfat", 240, ("leche descremada", "skim milk")),
    ("yogurt plain whole milk", 170, ("yogur", "yogurt", "yoghurt")),
    ("yogurt greek plain", 170, ("yogur griego", "greek yogurt")),
    ("cheese cheddar", 30, ("queso", "cheese", "cheddar")),
    ("butter salted", 14, ("manteca", "mantequilla", "butter")),
    ("oil olive", 14, ("aceite", "aceite de oliva", "olive oil", "oil")),
    ("chicken breast meat only cooked roasted", 150, ("pollo", "chicken", "pechuga", "pechuga de pollo", "chicken breast")),
    ("beef ground cooked", 150, ("carne", "carne picada", "beef", "ground beef", "hamburguesa", "burger")),
    ("beef steak cooked", 200, ("bife", "steak", "churrasco", "asado")),
    ("pork chop cooked", 150, ("cerdo", "pork", "bondiola")),
    ("salmon cooked", 150, ("salmon",)),
    ("tuna canned in water", 100, ("atun", "tuna")),
    ("fish white cooked", 150, ("pescado", "fish", "merluza")),
    ("ham sliced", 30, ("jamon", "ham")),
    ("rice white long-grain regular enriched cooked", 160, ("arroz", "rice", "arroz blanco", "white rice")),
    ("rice brown cooked", 160, ("arroz integral", "brown rice")),
    ("pasta cooked", 180, ("fideos", "pasta", "tallarines", "spaghetti", "macarrones")),
    ("potato baked", 170, ("papa", "patata", "potato")),
    ("sweet potato cooked", 150, ("batata", "boniato", "camote", "sweet potato")),
    ("french fries", 120, ("papas fritas", "fries", "french fries")),
    ("oats", 40, ("avena", "oats", "oatmeal")),
    ("granola", 50, ("granola",)),
    ("lentils cooked", 180, ("lentejas", "lentils")),
    ("chickpeas cooked", 160, ("garbanzos", "chickpeas")),
    ("black beans cooked", 170, ("porotos", "frijoles", "judias", "beans", "black beans")),
    ("tofu", 120, ("tofu",)),
    ("banana raw", 120, ("banana", "platano", "banano")),
    ("apple raw", 180, ("manzana", "apple")),
    ("orange raw", 140, ("naranja", "orange")),
    ("strawberries raw", 150, ("frutillas", "fresas", "strawberries", "strawberry")),
    ("avocado raw", 150, ("palta", "aguacate", "avocado")),
    ("tomato raw", 120, ("tomate", "tomato")),
    ("lettuce raw", 50, ("lechuga", "lettuce")),
    ("salad greens mixed", 85, ("ensalada", "salad")),
    ("broccoli cooked", 90, ("brocoli", "broccoli")),
    ("carrot raw", 60, ("zanahoria", "carrot")),
    ("almonds", 30, ("almendras", "almonds")),
    ("walnuts", 30, ("nueces", "walnuts")),
    ("peanut butter", 32, ("mantequilla de mani", "mantequilla de cacahuate", "peanut butter")),
    ("pizza cheese", 110, ("pizza",)),
    ("empanada", 100, ("empanada",)),
    ("sugar", 4, ("azucar", "sugar")),
    ("honey", 21, ("miel", "honey")),
    ("orange juice", 240, ("jugo de naranja", "zumo de naranja", "orange juice")),
    ("soft drink cola", 355, ("gaseosa", "coca", "refresco", "soda", "cola")),
    ("beer", 355, ("cerveza", "beer")),
    ("wine red", 150, ("vino", "wine")),
    ("chocolate dark", 30, ("chocolate",)),
    ("cookies", 30, ("galletas", "galletitas", "cookies", "biscuits")),
    ("croissant", 60, ("medialuna", "croissant")),
]

FOODS: dict[str, FoodInfo] = {
    normalize(name): FoodInfo(query, portion)
    for query, portion, names in _CATALOG
    for name in names
}

DEFAULT_PORTION_G = 100.0

# Gramos (o ml ~ g) por unidad de medida.
UNIT_GRAMS: dict[str, float] = {
    "g": 1, "gr": 1, "grs": 1, "gramo": 1, "gramos": 1, "gram": 1, "grams": 1,
    "kg": 1000, "kilo": 1000, "kilos": 1000,
    "ml": 1, "cc": 1, "l": 1000, "litro": 1000, "litros": 1000, "liter": 1000, "litre": 1000,
    "taza": 240, "tazas": 240, "cup": 240, "cups": 240,
    "vaso": 250, "vasos": 250, "glass": 250, "glasses": 250,
    "cucharada": 15, "cucharadas": 15, "tbsp": 15, "tablespoon": 15, "tablespoons": 15,
    "cucharadita": 5, "cucharaditas": 5, "tsp": 5, "teaspoon": 5, "teaspoons": 5,
    "oz": 28.35, "ounce": 28.35, "ounces": 28.35,
}
# Unidades que equivalen a "una porcion" del alimento (no a una cantidad fija de gramos).
PORTION_UNITS = {
    "rebanada", "rebanadas", "feta", "fetas", "slice", "slices",
    "porcion", "porciones", "portion", "portions", "serving", "servings",
    "plato", "platos", "plate", "plates", "unidad", "unidades", "piece", "pieces", "pieza", "piezas",
}


def _candidates(name: str) -> list[str]:
    """El nombre y sus formas en singular ("huevos" -> "huevo")."""
    words = name.split()
    out = [name]
    for i, word in enumerate(words):
        if len(word) <= 3:
            continue
        for cut in ("es", "s"):
            if word.endswith(cut):
                out.append(" ".join(words[:i] + [word[: -len(cut)]] + words[i + 1:]))
    # Todas las palabras en singular a la vez ("papas fritas" ya existe, pero "huevos duros" no).
    singular = [w[:-1] if len(w) > 3 and w.endswith("s") else w for w in words]
    out.append(" ".join(singular))
    return out


def exact_food(name: str) -> FoodInfo | None:
    """Busca el nombre (o su singular) tal cual en el catalogo."""
    for cand in _candidates(normalize(name)):
        if cand in FOODS:
            return FOODS[cand]
    return None


def lookup_food(name: str) -> tuple[FoodInfo, bool]:
    """Devuelve (info, conocido). Si no esta en el catalogo, busca el texto tal cual."""
    norm = normalize(name)
    exact = exact_food(norm)
    if exact:
        return exact, True
    # Clave mas larga contenida como palabras completas ("pechuga de pollo grillada" -> pollo).
    best = None
    for cand in _candidates(norm):
        for key in FOODS:
            if re.search(rf"\b{re.escape(key)}\b", cand) and (best is None or len(key) > len(best)):
                best = key
    if best:
        return FOODS[best], True
    return FoodInfo(norm, DEFAULT_PORTION_G), False
