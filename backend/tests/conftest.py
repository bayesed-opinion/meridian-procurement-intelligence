import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

# So `from app...` imports resolve regardless of the cwd pytest is invoked from.
BACKEND = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(BACKEND), str(BACKEND.parent / "scripts")]


@pytest.fixture(autouse=True)
def no_language_model(monkeypatch):
    """Tests never call Gemini. Every call fails at once, so the fallbacks are what is tested."""
    from app.utils import llm_client

    monkeypatch.setattr(llm_client, "_client", object())
    monkeypatch.setattr(llm_client, "LLM_MAX_ATTEMPTS", 0)


@pytest.fixture
async def seeded(no_language_model):
    """Demo rows in the test database. Seeding twice changes nothing."""
    from seed_database import seed_database

    await seed_database()


@pytest.fixture
def auth_headers():
    """A real token, signed the same way as the one Google sign-in returns."""
    from jose import jwt

    from app.config import get_settings

    expires = datetime.now(UTC) + timedelta(minutes=5)
    claims = {"sub": "00000000-0000-0000-0000-000000000010", "email": "tester@example.com", "exp": expires}
    token = jwt.encode(claims, get_settings().SECRET_KEY, algorithm="HS256")
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def client(auth_headers):
    from fastapi.testclient import TestClient

    from app.main import app

    return TestClient(app, headers=auth_headers)
