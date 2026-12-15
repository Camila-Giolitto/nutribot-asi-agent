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
    assert t("es", "ask_profile") in replies[0] and "no reemplaza" in replies[0]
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
    assert reply == t("es", "ask_profile")
    state, reply = handle({**state, "lang": "en"}, "profile", lookup)
    assert reply == t("en", "ask_profile")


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


def test_whole_profile_in_one_message(lookup):
    state, replies = run(["hola", "soy mujer, 30 años, 60 kg y 1,65"], lookup)
    assert state["profile"] == {"sex": "female", "age": 30, "weight": 60.0, "height": 165.0}
    assert state["step"] == "goal"
    assert replies[1].startswith("Anotado: mujer · 30 años · 60 kg · 165 cm.")
    assert t("es", "ask_goal") in replies[1]


def test_profile_and_goal_in_one_message_goes_straight_to_meals(lookup):
    state, replies = run(["hi", "male, 25 years old, 80kg, 180cm, I want to build muscle"], lookup)
    assert state["step"] == "meal" and state["goal"] == "gain"
    assert "Got it: male · 25 years · 80 kg · 180 cm." in replies[1]
    assert "Daily target" in replies[1]


def test_partial_profile_asks_only_what_is_missing(lookup):
    state, replies = run(["hola", "mujer, 30"], lookup)
    assert state["profile"] == {"sex": "female", "age": 30}
    assert replies[1] == "Anotado: mujer · 30 años.\n\n" + t("es", "ask_weight")
    state, reply = handle(state, "1,65 m y 60 kg", lookup)
    assert state["profile"]["height"] == 165.0 and state["profile"]["weight"] == 60.0
    assert state["step"] == "goal"


def test_one_answer_per_question_still_works(lookup):
    state, replies = run(["hola", "mujer", "30", "60", "165"], lookup)
    assert replies[1:] == [t("es", "ask_age"), t("es", "ask_weight"), t("es", "ask_height"),
                           "Anotado: mujer · 30 años · 60 kg · 165 cm.\n\n" + t("es", "ask_goal")]


def test_old_stored_state_keeps_working(lookup):
    old = {"lang": "en", "step": "weight", "profile": {"sex": "male", "age": 40}, "goal": None}
    state, reply = handle(old, "82", lookup)
    assert state["profile"]["weight"] == 82.0 and reply == t("en", "ask_height")


def test_first_message_with_full_profile_and_goal_gives_targets_right_away(lookup):
    state, reply = handle(None, "Female, 30, 60 kg, 165 cm, I want to lose weight", lookup)
    assert state["lang"] == "en" and state["step"] == "meal" and state["goal"] == "lose"
    assert "NutriBot" in reply and "Got it: female · 30 years · 60 kg · 165 cm." in reply
    assert "Daily target" in reply


def test_goal_alone_is_kept_and_asks_for_the_profile(lookup):
    state, reply = handle(None, "Hola, quiero bajar de peso", lookup)
    assert state["goal"] == "lose" and state["step"] == "sex"
    assert reply.endswith(t("es", "ask_profile"))
    state, reply = handle(state, "mujer 30 60 165", lookup)
    assert state["step"] == "meal" and "Meta diaria" in reply
