"""Maquina de estados de la conversacion. Pura: no conoce uagents ni la red.

handle(state, text, lookup) -> (nuevo_estado, respuesta)

El estado es un dict serializable a JSON (se guarda en ctx.storage):
    {"lang": "es", "step": "sex"|"age"|"weight"|"height"|"goal"|"meal",
     "profile": {"sex":..., "age":..., "weight":..., "height":...}, "goal": ...}
"""

from __future__ import annotations

import re

from .i18n import detect_language, normalize, t
from .nutrition import Lookup, MealResult, analyze_meal
from .profile import (
    ACTIVITY_FACTOR, AGE_RANGE, HEIGHT_RANGE, WEIGHT_RANGE,
    daily_targets, parse_age, parse_goal, parse_height, parse_sex, parse_weight,
)
from .recommendations import recommend

_RESET = {"perfil", "profile", "reset", "reiniciar", "restart", "start", "empezar"}
_GOAL_CMD = {"objetivo", "meta", "goal"}
_HELP = {"ayuda", "help", "?"}

# step -> (parser, campo del perfil, siguiente paso, clave de error, rango)
_PROFILE_STEPS = {
    "sex": (parse_sex, "sex", "age", "bad_sex", None),
    "age": (parse_age, "age", "weight", "bad_age", AGE_RANGE),
    "weight": (parse_weight, "weight", "height", "bad_weight", WEIGHT_RANGE),
    "height": (parse_height, "height", "goal", "bad_height", HEIGHT_RANGE),
}
_ASK = {"sex": "ask_sex", "age": "ask_age", "weight": "ask_weight", "height": "ask_height", "goal": "ask_goal"}


def _command(text: str) -> str:
    return re.sub(r"[^a-z?]", "", normalize(text))


def _fmt(x: float) -> str:
    return f"{x:.0f}" if x >= 10 or x == 0 else f"{x:.1f}"


def _new_state(lang: str) -> dict:
    return {"lang": lang, "step": "sex", "profile": {}, "goal": None}


def _profile_summary(state: dict) -> str:
    lang, goal = state["lang"], state["goal"]
    tg = daily_targets(state["profile"], goal)
    return t(
        lang, "profile_done",
        goal=t(lang, f"goal_{goal}"), bmr=tg.bmr, tdee=tg.tdee, factor=ACTIVITY_FACTOR,
        target=tg.calories, protein=tg.protein_g,
    )


def format_meal(state: dict, meal: MealResult) -> str:
    lang = state["lang"]
    lines = [t(lang, "meal_header")]
    for item in meal.items:
        name = item.name.capitalize()
        if item.status == "ok":
            lines.append(t(
                lang, "item_ok", name=name, grams=_fmt(item.grams),
                est=t(lang, "item_estimated") if item.estimated else "",
                kcal=_fmt(item.kcal), protein=_fmt(item.protein), carbs=_fmt(item.carbs), fat=_fmt(item.fat),
            ))
        else:
            lines.append(t(lang, "item_not_found" if item.status == "not_found" else "item_error", name=name))

    if meal.found_any:
        targets = daily_targets(state["profile"], state["goal"])
        lines += [
            "",
            t(lang, "meal_total", kcal=_fmt(meal.kcal), protein=_fmt(meal.protein),
              carbs=_fmt(meal.carbs), fat=_fmt(meal.fat)),
            t(lang, "meal_share", pct=round(100 * meal.kcal / targets.calories), target=targets.calories),
            "",
            t(lang, "recs_header"),
            *[f"{i}. {rec}" for i, rec in enumerate(recommend(state["goal"], meal, targets, lang), 1)],
        ]
    lines += ["", t(lang, "footer"), t(lang, "disclaimer")]
    return "\n".join(lines)


def handle(state: dict | None, text: str, lookup: Lookup) -> tuple[dict, str]:
    text = (text or "").strip()

    if not state:
        state = _new_state(detect_language(text))
        return state, "\n\n".join([t(state["lang"], "welcome"), t(state["lang"], "disclaimer"), t(state["lang"], "ask_sex")])

    state = {**state, "profile": dict(state.get("profile") or {})}
    lang, step, cmd = state["lang"], state["step"], _command(text)

    if cmd in _RESET:
        state = _new_state(lang)
        return state, t(lang, "ask_sex")
    if cmd in _HELP:
        return state, t(lang, "help") + "\n\n" + t(lang, _ASK.get(step, "ask_meal"))
    if cmd in _GOAL_CMD and step == "meal":
        state["step"] = "goal"
        return state, t(lang, "ask_goal")

    if step in _PROFILE_STEPS:
        parser, field, next_step, err_key, bounds = _PROFILE_STEPS[step]
        value = parser(text)
        if value is None:
            params = {"min": bounds[0], "max": bounds[1]} if bounds else {}
            return state, t(lang, err_key, **params)
        state["profile"][field] = value
        state["step"] = next_step
        return state, t(lang, _ASK[next_step])

    if step == "goal":
        goal = parse_goal(text)
        if goal is None:
            return state, t(lang, "bad_goal")
        state["goal"], state["step"] = goal, "meal"
        return state, _profile_summary(state)

    # step == "meal"
    meal = analyze_meal(text, lookup)
    if not meal.items:
        return state, t(lang, "no_items")
    return state, format_meal(state, meal)
