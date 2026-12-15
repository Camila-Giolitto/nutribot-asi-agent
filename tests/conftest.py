import socket

import pytest

from nutribot.usda import Nutrients, USDAError

# Valores por 100 g, aproximados a USDA, solo para tests.
FAKE_DB = {
    "egg whole cooked hard-boiled": Nutrients("Egg, whole, cooked", 1, 155, 12.6, 1.1, 10.6),
    "bread white toasted": Nutrients("Bread, white, toasted", 2, 293, 9.0, 54.4, 4.0),
    "coffee latte": Nutrients("Coffee, with milk", 3, 30, 1.6, 2.4, 1.6),
    "chicken breast meat only cooked roasted": Nutrients("Chicken breast, roasted", 4, 165, 31.0, 0.0, 3.6),
    "rice white long-grain regular enriched cooked": Nutrients("Rice, white, cooked", 5, 130, 2.7, 28.2, 0.3),
    "bread white commercially prepared": Nutrients("Bread, white", 6, 266, 8.9, 49.4, 3.3),
    "butter salted": Nutrients("Butter, salted", 7, 717, 0.9, 0.1, 81.1),
}


class FakeLookup:
    """Reemplaza a USDAClient.search: sin red, registra las busquedas."""

    def __init__(self, db=None, fail=()):
        self.db = FAKE_DB if db is None else db
        self.fail = set(fail)
        self.queries = []

    def __call__(self, query):
        self.queries.append(query)
        if query in self.fail:
            raise USDAError("Timeout")
        return self.db.get(query)


@pytest.fixture
def lookup():
    return FakeLookup()


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    """Cualquier intento de abrir un socket hace fallar el test."""
    def guard(*args, **kwargs):
        raise RuntimeError("Network access is not allowed in tests")
    monkeypatch.setattr(socket.socket, "connect", guard)
