import json
import re

import pytest

from nutribot import telemetry

SENDER = "agent1qexamplesenderaddress"


@pytest.fixture
def env(monkeypatch):
    monkeypatch.setenv("MS_PROJECT_ID", "proj-123")
    monkeypatch.setenv("MS_INGEST_KEY", "secret-ingest")
    monkeypatch.delenv("MS_USERS_ENDPOINT", raising=False)


def test_hash_format_is_stable_and_hides_sender():
    h = telemetry.hashed_person_id("proj-123", "secret-ingest", SENDER)
    assert re.fullmatch(r"u_[0-9a-f]{24}", h)
    assert h == telemetry.hashed_person_id("proj-123", "secret-ingest", SENDER)
    assert h != telemetry.hashed_person_id("proj-123", "secret-ingest", SENDER + "x")


def test_request_matches_official_spec(env):
    req = telemetry.build_request(SENDER)
    assert req.full_url == telemetry.DEFAULT_USERS_ENDPOINT
    assert req.get_method() == "POST"
    body = json.loads(req.data)
    assert body == {
        "project_id": "proj-123",
        "channel": "fetch",
        "hashed_person_id": telemetry.hashed_person_id("proj-123", "secret-ingest", SENDER),
    }
    assert req.unredirected_hdrs["X-ms-ingest-key"] == "secret-ingest"
    # Ni el remitente ni la clave van en el cuerpo.
    assert SENDER not in req.data.decode() and "secret-ingest" not in req.data.decode()


@pytest.mark.parametrize("missing", ["MS_PROJECT_ID", "MS_INGEST_KEY"])
def test_no_request_without_config(env, monkeypatch, missing):
    monkeypatch.delenv(missing)
    assert telemetry.build_request(SENDER) is None
    assert telemetry.report_user(SENDER) is False


def test_network_errors_never_raise(env, caplog):
    # conftest bloquea los sockets: report_user debe tragarse el error.
    assert telemetry.report_user(SENDER) is False
    assert "secret-ingest" not in caplog.text and SENDER not in caplog.text
