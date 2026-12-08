"""Shared pytest fixtures."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from repositories.database import init_db
from services.auth_service import login, register


@pytest.fixture(autouse=True)
def temp_database(tmp_path, monkeypatch):
    """Give every test a fresh temporary database and test-only secret."""
    db_path = tmp_path / "hisaab_test.db"
    monkeypatch.setenv("DATABASE_PATH", str(db_path))
    monkeypatch.setenv("JWT_SECRET", "test-only-secret-do-not-use-in-production")
    init_db(str(db_path))
    yield str(db_path)


@pytest.fixture
def user_token():
    """Register the first demo user and return a token."""
    register("aisha_khan", "password123")
    return login("aisha_khan", "password123")


@pytest.fixture
def other_token():
    """Register a second demo user and return a token."""
    register("bilal_ahmed", "password123")
    return login("bilal_ahmed", "password123")
