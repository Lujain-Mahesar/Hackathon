"""Load configuration values from the environment."""

import os
import secrets
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

PROJECT_ROOT = Path(__file__).resolve().parent.parent
LOCAL_SECRET_FILE = PROJECT_ROOT / ".local_secret"


def get_db_path():
    """Return the SQLite database path from the environment."""
    return os.environ.get("DATABASE_PATH", str(PROJECT_ROOT / "hisaab.db"))


def get_jwt_secret():
    """Return the JWT secret, creating a local git-ignored one if needed."""
    secret = os.environ.get("JWT_SECRET")
    if secret:
        return secret
    if LOCAL_SECRET_FILE.exists():
        return LOCAL_SECRET_FILE.read_text(encoding="utf-8").strip()
    secret = secrets.token_hex(32)
    LOCAL_SECRET_FILE.write_text(secret, encoding="utf-8")
    return secret
