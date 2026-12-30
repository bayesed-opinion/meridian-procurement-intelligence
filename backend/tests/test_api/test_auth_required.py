"""Every route needs a signed-in user, except the health check and Google sign-in."""

import re

import pytest
from fastapi.testclient import TestClient

from app.main import app

PUBLIC = {"/api/v1/health", "/api/v1/auth/google"}
ANY_ID = "00000000-0000-0000-0000-000000000001"

visitor = TestClient(app, raise_server_exceptions=False)
ROUTES = sorted(
    (method.upper(), path)
    for path, methods in app.openapi()["paths"].items()
    for method in methods
    if path not in PUBLIC
)


def test_all_routers_are_covered():
    sections = {path.split("/")[3] for _, path in ROUTES}
    assert sections == {
        "audit", "auth", "collusion", "contracts", "dashboard",
        "ghostpo", "invoices", "negotiation-sim", "vendors", "voice",
    }


@pytest.mark.parametrize(("method", "path"), ROUTES)
def test_request_without_a_token_is_refused(method, path):
    url = re.sub(r"\{[^}]+\}", ANY_ID, path)
    assert visitor.request(method, url).status_code == 401


def test_request_with_a_made_up_token_is_refused():
    response = visitor.post(
        "/api/v1/collusion/analyze", json={}, headers={"Authorization": "Bearer not-a-token"}
    )
    assert response.status_code == 401


def test_request_with_a_valid_token_is_accepted(client):
    assert client.post("/api/v1/collusion/analyze", json={}).status_code == 200


def test_health_check_stays_open():
    assert visitor.get("/api/v1/health").status_code == 200
