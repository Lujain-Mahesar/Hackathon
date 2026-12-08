"""All SQL statements for users."""


def create_user(connection, username, password_hash):
    """Insert a user and return the new id."""
    cursor = connection.execute(
        "INSERT INTO users (username, password_hash) VALUES (?, ?)",
        (username, password_hash),
    )
    return cursor.lastrowid


def get_user_by_username(connection, username):
    """Return the user with this username, or None."""
    row = connection.execute(
        "SELECT * FROM users WHERE username = ?",
        (username,),
    ).fetchone()
    return dict(row) if row else None


def get_user_by_id(connection, user_id):
    """Return the user with this id, or None."""
    row = connection.execute(
        "SELECT * FROM users WHERE id = ?",
        (user_id,),
    ).fetchone()
    return dict(row) if row else None
