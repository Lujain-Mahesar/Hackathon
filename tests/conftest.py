"""Shared pytest fixtures."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from repositories.database import init_db


@pytest.fixture(autouse=True)
def temp_database(tmp_path, monkeypatch):
    """Give every test a fresh temporary database and test-only secret."""
    db_path = tmp_path / "hisaab_test.db"
    monkeypatch.setenv("DATABASE_PATH", str(db_path))
    monkeypatch.setenv("JWT_SECRET", "test-only-secret-do-not-use-in-production")
    init_db(str(db_path))
    yield str(db_path)
