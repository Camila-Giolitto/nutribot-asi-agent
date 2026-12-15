import pytest

from nutribot.i18n import TEXTS, detect_language, normalize, t


@pytest.mark.parametrize("text", ["Hola!", "quiero bajar de peso", "¿qué tal?", "comí 2 huevos con tostada"])
def test_detects_spanish(text):
    assert detect_language(text) == "es"


@pytest.mark.parametrize("text", ["Hi there", "I want to lose weight", "hello", "I ate 2 eggs and toast", ""])
def test_detects_english_or_defaults_to_english(text):
    assert detect_language(text) == "en"


def test_both_languages_have_the_same_keys():
    assert TEXTS["es"].keys() == TEXTS["en"].keys()


def test_t_formats_and_falls_back_to_english():
    assert "18" in t("es", "bad_age", min=18, max=99)
    assert t("fr", "ask_age") == TEXTS["en"]["ask_age"]


def test_normalize_strips_accents_and_case():
    assert normalize("  Café  CON  Leche ") == "cafe con leche"
