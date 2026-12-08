"""Registration, login and current-user rules."""

import sqlite3

from core.config import get_db_path
from core.security import create_token, decode_token, hash_password, verify_password
from repositories.database import get_connection
from repositories import user_repo
from services import category_service


def register(username, password):
    """Create a new account and return its id."""
    username = (username or "").strip()
    if len(username) < 3:
        raise ValueError("Username must be at least 3 characters.")
    if len(password or "") < 8:
        raise ValueError("Password must be at least 8 characters.")

    connection = get_connection(get_db_path())
    try:
        if user_repo.get_user_by_username(connection, username):
            raise ValueError("That username is already taken.")
        user_id = user_repo.create_user(connection, username, hash_password(password))
        category_service.create_default_categories(connection, user_id)
        connection.commit()
        return user_id
    except sqlite3.IntegrityError as error:
        connection.rollback()
        raise ValueError("That username is already taken.") from error
    finally:
        connection.close()


def login(username, password):
    """Check credentials and return a signed token."""
    connection = get_connection(get_db_path())
    try:
        user = user_repo.get_user_by_username(connection, (username or "").strip())
    finally:
        connection.close()
    if not user or not verify_password(password or "", user["password_hash"]):
        raise ValueError("Invalid username or password.")
    return create_token(user["id"])


def get_current_user(token):
    """Return the user for a valid token."""
    claims = decode_token(token)
    user_id = int(claims["sub"])
    connection = get_connection(get_db_path())
    try:
        user = user_repo.get_user_by_id(connection, user_id)
    finally:
        connection.close()
    if not user:
        raise ValueError("This account no longer exists.")
    return user
