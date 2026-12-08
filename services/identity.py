"""Token-to-user identity checks shared by services."""

from core.config import get_db_path
from core.security import decode_token
from repositories import user_repo
from repositories.database import get_connection


def current_user_id(token):
    """Return a valid token's user id and reject deleted users."""
    user_id = int(decode_token(token)["sub"])
    connection = get_connection(get_db_path())
    try:
        user = user_repo.get_user_by_id(connection, user_id)
    finally:
        connection.close()
    if not user:
        raise ValueError("This account no longer exists.")
    return user_id
