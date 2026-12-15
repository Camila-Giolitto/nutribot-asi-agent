import json

from nutribot.conversation import handle
from nutribot.i18n import t


def run(messages, lookup, state=None):
    replies = []
    for text in messages:
        state, reply = handle(state, text, lookup)
        json.dumps(state)  # debe poder guardarse en ctx.storage
        replies.append(reply)
    return state, replies


def test_full_flow_in_spanish(lookup):
    state, replies = run(
        ["Hola", "mujer", "30", "60 kg", "165", "3", "2 huevos, tostada, café con leche"], lookup
    )
    assert state["lang"] == "es"
    assert state["profile"] == {"sex": "female", "age": 30, "weight": 60.0, "height": 165.0}
    assert state["goal"] == "lose" and state["step"] == "meal"
    assert t("es", "ask_sex") in replies[0] and "no reemplaza" in replies[0]
    assert "Meta diaria" in replies[5]
    meal = replies[6]
    assert "Huevos" in meal and "Total:" in meal and "Recomendaciones" in meal
    assert "no reemplaza" in meal
    tips = [line for line in meal.splitlines() if line[:2] in ("1.", "2.", "3.", "4.")]
    assert 2 <= len(tips) <= 3


def test_full_flow_in_english(lookup):
    state, replies = run(
        ["Hi", "male", "25", "80", "180", "build muscle", "200g chicken and rice"], lookup
    )
    assert state["lang"] == "en" and state["goal"] == "gain"
    assert "Daily target" in replies[5]
    assert "Total:" in replies[6] and "Tips" in replies[6]


def test_invalid_answers_repeat_the_question(lookup):
    state, replies = run(["hola", "tal vez", "mujer", "doscientos"], lookup)
    assert replies[1] == t("es", "bad_sex")
    assert "entre 15 y 100" in replies[3]
    assert state["step"] == "age"


def test_perfil_resets_but_keeps_language(lookup):
    state, _ = run(["hola", "mujer", "30", "60", "165", "2"], lookup)
    state, reply = handle(state, "Perfil", lookup)
    assert state == {"lang": "es", "step": "sex", "profile": {}, "goal": None}
    assert reply == t("es", "ask_sex")
    state, reply = handle({**state, "lang": "en"}, "profile", lookup)
    assert reply == t("en", "ask_sex")


def test_goal_command_changes_goal(lookup):
    state, _ = run(["hi", "female", "30", "60", "165", "1"], lookup)
    state, reply = handle(state, "goal", lookup)
    assert state["step"] == "goal"
    state, _ = handle(state, "3", lookup)
    assert state["goal"] == "lose" and state["profile"]["age"] == 30


def test_meal_with_nothing_found_or_no_items(lookup):
    state, _ = run(["hi", "female", "30", "60", "165", "2"], lookup)
    _, reply = handle(state, "unicorn steak", lookup)
    assert "not found" in reply and "Total" not in reply
    _, reply = handle(state, "123", lookup)
    assert reply == t("en", "no_items")


def test_handle_does_not_mutate_previous_state(lookup):
    state, _ = run(["hola", "mujer"], lookup)
    snapshot = json.dumps(state)
    handle(state, "30", lookup)
    assert json.dumps(state) == snapshot
