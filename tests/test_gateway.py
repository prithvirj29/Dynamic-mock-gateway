"""
Test suite for the Dynamic Mocking Gateway.

Covers:
  - rule-based matching (default rule, query-based override, body-based override)
  - sequence/state-machine routes (cycling behavior)
  - config validation errors
"""

import json
import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.config_loader import load_config
from app.main import create_app, _sequence_state
from app.models import GatewayConfig


@pytest.fixture()
def client(tmp_path, monkeypatch):
    config_path = Path(__file__).parent.parent / "config.json"
    monkeypatch.setenv("MOCK_CONFIG_PATH", str(config_path))
    _sequence_state.clear()
    app = create_app(str(config_path))
    return TestClient(app)


def test_health_check(client):
    resp = client.get("/_gateway/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_default_rule_matches_when_no_conditions_specified(client):
    resp = client.get("/users/1")
    assert resp.status_code == 200
    assert resp.json() == {"id": 1, "name": "Mock User"}


def test_query_param_rule_overrides_default(client):
    resp = client.get("/users/1?fail=true")
    assert resp.status_code == 500
    assert resp.json()["error"] == "internal error"


def test_post_body_rule_matches_on_field_value(client):
    resp = client.post("/orders", json={"amount": -1})
    assert resp.status_code == 400
    assert resp.json()["error"] == "invalid amount"


def test_post_body_default_rule_when_no_match(client):
    resp = client.post("/orders", json={"amount": 50})
    assert resp.status_code == 201
    assert resp.json()["order_id"] == "mock-123"


def test_sequence_route_cycles_through_responses(client):
    first = client.get("/flaky-service")
    second = client.get("/flaky-service")
    third = client.get("/flaky-service")
    fourth = client.get("/flaky-service")  # should cycle back to index 0

    assert first.status_code == 500
    assert second.status_code == 500
    assert third.status_code == 200
    assert fourth.status_code == 500


def test_config_loader_rejects_missing_file(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_config(tmp_path / "does_not_exist.json")


def test_config_loader_validates_schema(tmp_path):
    bad_config = tmp_path / "bad.json"
    bad_config.write_text(json.dumps({"routes": [{"path": "/x", "method": "GET"}]}))
    with pytest.raises(Exception):
        # A route with neither 'rules' nor 'sequence' should fail validation
        load_config(bad_config)


def test_config_loader_parses_valid_config():
    config_path = Path(__file__).parent.parent / "config.json"
    config: GatewayConfig = load_config(config_path)
    assert len(config.routes) == 3
    paths = {r.path for r in config.routes}
    assert "/users/{user_id}" in paths
