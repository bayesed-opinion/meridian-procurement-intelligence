import pytest
from pydantic import ValidationError

from app.config import DEFAULT_SECRET_KEY, Settings


@pytest.mark.parametrize("key", ["", DEFAULT_SECRET_KEY])
def test_production_refuses_a_missing_or_default_secret(key):
    with pytest.raises(ValidationError, match="SECRET_KEY"):
        Settings(_env_file=None, APP_ENV="production", SECRET_KEY=key)


def test_production_accepts_a_private_secret():
    assert Settings(_env_file=None, APP_ENV="production", SECRET_KEY="x" * 40).SECRET_KEY == "x" * 40


def test_development_works_without_setup():
    assert Settings(_env_file=None, APP_ENV="development", SECRET_KEY=DEFAULT_SECRET_KEY)
