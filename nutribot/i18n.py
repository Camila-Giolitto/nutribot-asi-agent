"""Deteccion de idioma (ES/EN) y todos los textos que ve el usuario."""

from __future__ import annotations

import re
import unicodedata

SUPPORTED = ("es", "en")

_ES_WORDS = {
    "hola", "buenas", "buenos", "dias", "tardes", "noches", "quiero", "necesito",
    "comida", "comi", "desayuno", "almuerzo", "cena", "como", "que", "de", "con",
    "y", "el", "la", "los", "las", "un", "una", "mi", "para", "por", "ayuda",
    "perfil", "bajar", "peso", "ganar", "musculo", "dieta", "gracias", "soy",
    "tengo", "huevos", "tostada", "cafe", "leche", "pollo", "arroz", "si",
}
_EN_WORDS = {
    "hi", "hello", "hey", "good", "morning", "want", "need", "food", "ate",
    "breakfast", "lunch", "dinner", "what", "how", "of", "with", "and", "the",
    "a", "an", "my", "for", "help", "profile", "lose", "weight", "gain",
    "muscle", "diet", "thanks", "thank", "i", "am", "have", "eggs", "toast",
    "coffee", "milk", "chicken", "rice", "yes",
}


def strip_accents(text: str) -> str:
    decomposed = unicodedata.normalize("NFKD", text)
    return "".join(c for c in decomposed if not unicodedata.combining(c))


def normalize(text: str) -> str:
    """Minusculas, sin acentos y con espacios colapsados."""
    return " ".join(strip_accents(text).lower().split())


def detect_language(text: str) -> str:
    """Devuelve "es" o "en". Ante la duda, "en"."""
    if re.search(r"[ñ¿¡áéíóú]", text.lower()):
        return "es"
    words = re.findall(r"[a-z]+", normalize(text))
    es = sum(w in _ES_WORDS for w in words)
    en = sum(w in _EN_WORDS for w in words)
    return "es" if es > en else "en"


TEXTS: dict[str, dict[str, str]] = {
    "es": {
        "welcome": (
            "¡Hola! Soy **NutriBot** 🥗. Analizo tus comidas con datos de USDA "
            "FoodData Central y te doy recomendaciones según tu objetivo.\n\n"
            "Primero, unas preguntas rápidas sobre ti."
        ),
        "disclaimer": (
            "⚠️ _NutriBot es informativo y no reemplaza el consejo de un "
            "médico o nutricionista._"
        ),
        "ask_profile": (
            "Cuéntame en un mensaje tu **sexo, edad, peso y altura**.\n"
            "Por ejemplo: _mujer, 30 años, 60 kg, 165 cm_"
        ),
        "noted": "Anotado: {items}.",
        "sex_male": "hombre",
        "sex_female": "mujer",
        "unit_years": "años",
        "ask_sex": "¿Cuál es tu sexo biológico? (hombre / mujer)",
        "ask_age": "¿Qué edad tienes? (en años)",
        "ask_weight": "¿Cuánto pesas? (en kg, por ejemplo 70)",
        "ask_height": "¿Cuánto mides? (en cm, por ejemplo 170)",
        "ask_goal": (
            "¿Cuál es tu objetivo?\n"
            "1. Ganar masa muscular\n"
            "2. Dieta equilibrada\n"
            "3. Bajar de peso"
        ),
        "bad_sex": "No te entendí. Responde *hombre* o *mujer*.",
        "bad_age": "Necesito una edad entre {min} y {max} años, solo el número.",
        "bad_weight": "Necesito un peso entre {min} y {max} kg, por ejemplo 70.",
        "bad_height": "Necesito una altura entre {min} y {max} cm, por ejemplo 170.",
        "bad_goal": "Elige 1, 2 o 3 (ganar masa muscular, dieta equilibrada o bajar de peso).",
        "profile_done": (
            "¡Listo! Tu objetivo: **{goal}**.\n\n"
            "📊 Calorías estimadas (Mifflin-St Jeor):\n"
            "• Metabolismo basal: {bmr} kcal\n"
            "• Gasto diario (actividad ligera ×{factor}): {tdee} kcal\n"
            "• **Meta diaria: {target} kcal** · proteína ~{protein} g\n\n"
            "Ahora cuéntame qué comiste, por ejemplo: _2 huevos, tostada, café con leche_."
        ),
        "ask_meal": "Cuéntame qué comiste, por ejemplo: _2 huevos, tostada, café con leche_.",
        "no_items": "No encontré alimentos en tu mensaje. Escríbelos separados por comas, por ejemplo: _200 g de pollo, arroz, ensalada_.",
        "meal_header": "🍽️ **NutriBot · Tu comida**",
        "item_ok": "• {name} ({grams} g{est}): {kcal} kcal · P {protein} g · C {carbs} g · G {fat} g",
        "item_estimated": ", porción estimada",
        "item_not_found": "• {name}: no lo encontré en USDA",
        "item_error": "• {name}: USDA no respondió a tiempo",
        "meal_total": "**Total: {kcal} kcal** · Proteína {protein} g · Carbohidratos {carbs} g · Grasas {fat} g",
        "meal_share": "Es el {pct}% de tu meta diaria de {target} kcal.",
        "recs_header": "💡 **Recomendaciones**",
        "footer": "Escribe otra comida, *objetivo* para cambiar de objetivo o *perfil* para empezar de nuevo.",
        "help": (
            "Puedes escribir:\n"
            "• Una comida, por ejemplo _150 g de arroz, 1 manzana_\n"
            "• *objetivo* para cambiar de objetivo\n"
            "• *perfil* para cargar tu perfil de nuevo"
        ),
        "internal_error": "Uy, algo falló procesando tu mensaje. Intenta de nuevo en un momento.",
        "goal_gain": "ganar masa muscular",
        "goal_balanced": "dieta equilibrada",
        "goal_lose": "bajar de peso",
        # Recomendaciones
        "rec_gain_protein": "Esta comida tiene {protein} g de proteína; apunta a ~{per_meal} g por comida. Suma huevo, pollo, atún, yogur griego o legumbres.",
        "rec_gain_kcal": "Para ganar masa necesitas superávit: esta comida aporta {kcal} kcal, poco para una de tus 4 comidas (~{per_meal} kcal). Agrega frutos secos, avena o una porción más de carbohidrato.",
        "rec_gain_carbs": "Come carbohidratos (arroz, papa, avena, fruta) antes y después de entrenar para rendir y recuperarte.",
        "rec_gain_spread": "Reparte tus ~{protein_day} g de proteína diaria en 4 comidas y prioriza el entrenamiento de fuerza.",
        "rec_lose_big": "Esta comida aporta {kcal} kcal, el {pct}% de tu meta diaria. Reduce la porción de carbohidratos o grasas y suma verduras para llenarte con menos calorías.",
        "rec_lose_fat": "El {fat_pct}% de las calorías viene de grasas. Prueba cocinar a la plancha o al horno y medir el aceite con cuchara.",
        "rec_lose_protein": "Suma proteína magra (pollo, pescado, huevo, legumbres): con {protein} g esta comida te va a dejar con hambre antes.",
        "rec_lose_veg": "Llena la mitad del plato con verduras: aportan fibra y volumen con muy pocas calorías.",
        "rec_lose_drinks": "Prefiere agua o infusiones sin azúcar; las bebidas calóricas suman sin saciar.",
        "rec_bal_carbs": "El {carb_pct}% de las calorías son carbohidratos. Equilibra con una fuente de proteína y verduras.",
        "rec_bal_protein": "Agrega proteína (huevo, legumbres, pescado, lácteos): esta comida tiene solo {protein} g.",
        "rec_bal_plate": "Usa el método del plato: ½ verduras, ¼ proteína y ¼ carbohidratos integrales.",
        "rec_bal_fiber": "Incluye fruta, legumbres o cereales integrales para llegar a 25-30 g de fibra al día.",
    },
    "en": {
        "welcome": (
            "Hi! I'm **NutriBot** 🥗. I analyze your meals with USDA FoodData "
            "Central data and give you tips based on your goal.\n\n"
            "First, a few quick questions about you."
        ),
        "disclaimer": (
            "⚠️ _NutriBot is for information only and is not a substitute for "
            "advice from a doctor or dietitian._"
        ),
        "ask_profile": (
            "Tell me your **sex, age, weight and height** in one message.\n"
            "For example: _female, 30 years, 60 kg, 165 cm_"
        ),
        "noted": "Got it: {items}.",
        "sex_male": "male",
        "sex_female": "female",
        "unit_years": "years",
        "ask_sex": "What is your biological sex? (male / female)",
        "ask_age": "How old are you? (in years)",
        "ask_weight": "What is your weight? (in kg, e.g. 70)",
        "ask_height": "What is your height? (in cm, e.g. 170)",
        "ask_goal": (
            "What is your goal?\n"
            "1. Build muscle\n"
            "2. Balanced diet\n"
            "3. Lose weight"
        ),
        "bad_sex": "Sorry, I didn't get that. Please answer *male* or *female*.",
        "bad_age": "I need an age between {min} and {max} years, just the number.",
        "bad_weight": "I need a weight between {min} and {max} kg, e.g. 70.",
        "bad_height": "I need a height between {min} and {max} cm, e.g. 170.",
        "bad_goal": "Please choose 1, 2 or 3 (build muscle, balanced diet or lose weight).",
        "profile_done": (
            "Done! Your goal: **{goal}**.\n\n"
            "📊 Estimated calories (Mifflin-St Jeor):\n"
            "• Basal metabolic rate: {bmr} kcal\n"
            "• Daily expenditure (light activity ×{factor}): {tdee} kcal\n"
            "• **Daily target: {target} kcal** · protein ~{protein} g\n\n"
            "Now tell me what you ate, e.g. _2 eggs, toast, coffee with milk_."
        ),
        "ask_meal": "Tell me what you ate, e.g. _2 eggs, toast, coffee with milk_.",
        "no_items": "I couldn't find any foods in your message. List them separated by commas, e.g. _200 g chicken, rice, salad_.",
        "meal_header": "🍽️ **NutriBot · Your meal**",
        "item_ok": "• {name} ({grams} g{est}): {kcal} kcal · P {protein} g · C {carbs} g · F {fat} g",
        "item_estimated": ", estimated portion",
        "item_not_found": "• {name}: not found in USDA",
        "item_error": "• {name}: USDA didn't answer in time",
        "meal_total": "**Total: {kcal} kcal** · Protein {protein} g · Carbs {carbs} g · Fat {fat} g",
        "meal_share": "That's {pct}% of your daily target of {target} kcal.",
        "recs_header": "💡 **Tips**",
        "footer": "Send another meal, *goal* to change your goal, or *profile* to start over.",
        "help": (
            "You can send:\n"
            "• A meal, e.g. _150 g rice, 1 apple_\n"
            "• *goal* to change your goal\n"
            "• *profile* to set up your profile again"
        ),
        "internal_error": "Oops, something went wrong with your message. Please try again in a moment.",
        "goal_gain": "build muscle",
        "goal_balanced": "balanced diet",
        "goal_lose": "lose weight",
        "rec_gain_protein": "This meal has {protein} g of protein; aim for ~{per_meal} g per meal. Add eggs, chicken, tuna, Greek yogurt or legumes.",
        "rec_gain_kcal": "Building muscle needs a surplus: this meal gives {kcal} kcal, low for one of your 4 meals (~{per_meal} kcal). Add nuts, oats or another serving of carbs.",
        "rec_gain_carbs": "Eat carbs (rice, potatoes, oats, fruit) before and after training to perform and recover.",
        "rec_gain_spread": "Spread your ~{protein_day} g of daily protein over 4 meals and prioritize strength training.",
        "rec_lose_big": "This meal gives {kcal} kcal, {pct}% of your daily target. Cut the carb or fat portion and add vegetables to feel full on fewer calories.",
        "rec_lose_fat": "{fat_pct}% of the calories come from fat. Try grilling or baking and measuring oil with a spoon.",
        "rec_lose_protein": "Add lean protein (chicken, fish, eggs, legumes): with {protein} g this meal won't keep you full for long.",
        "rec_lose_veg": "Fill half your plate with vegetables: they add fiber and volume for very few calories.",
        "rec_lose_drinks": "Choose water or unsweetened tea; caloric drinks add up without filling you.",
        "rec_bal_carbs": "{carb_pct}% of the calories are carbs. Balance it with a protein source and vegetables.",
        "rec_bal_protein": "Add protein (eggs, legumes, fish, dairy): this meal has only {protein} g.",
        "rec_bal_plate": "Use the plate method: ½ vegetables, ¼ protein and ¼ whole-grain carbs.",
        "rec_bal_fiber": "Include fruit, legumes or whole grains to reach 25-30 g of fiber a day.",
    },
}


def t(lang: str, key: str, **kwargs: object) -> str:
    lang = lang if lang in TEXTS else "en"
    text = TEXTS[lang][key]
    return text.format(**kwargs) if kwargs else text
