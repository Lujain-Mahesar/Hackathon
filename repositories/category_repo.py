"""All SQL statements for categories."""


def create_category(connection, user_id, name, kind):
    """Insert a category and return the new id."""
    cursor = connection.execute(
        "INSERT INTO categories (user_id, name, kind) VALUES (?, ?, ?)",
        (user_id, name, kind),
    )
    return cursor.lastrowid


def list_categories(connection, user_id, kind=None):
    """Return the user's categories, optionally filtered by kind."""
    if kind:
        rows = connection.execute(
            """
            SELECT * FROM categories
            WHERE user_id = ? AND kind = ?
            ORDER BY name COLLATE NOCASE
            """,
            (user_id, kind),
        ).fetchall()
    else:
        rows = connection.execute(
            """
            SELECT * FROM categories
            WHERE user_id = ?
            ORDER BY kind, name COLLATE NOCASE
            """,
            (user_id,),
        ).fetchall()
    return [dict(row) for row in rows]


def get_category(connection, user_id, category_id):
    """Return one category that belongs to the user, or None."""
    row = connection.execute(
        "SELECT * FROM categories WHERE id = ? AND user_id = ?",
        (category_id, user_id),
    ).fetchone()
    return dict(row) if row else None


def get_category_by_name(connection, user_id, name):
    """Return the user's category with this name, or None."""
    row = connection.execute(
        """
        SELECT * FROM categories
        WHERE user_id = ? AND name = ? COLLATE NOCASE
        """,
        (user_id, name),
    ).fetchone()
    return dict(row) if row else None


def update_category(connection, user_id, category_id, name):
    """Rename a category and return the number of changed rows."""
    cursor = connection.execute(
        "UPDATE categories SET name = ? WHERE id = ? AND user_id = ?",
        (name, category_id, user_id),
    )
    return cursor.rowcount


def delete_category(connection, user_id, category_id):
    """Delete a category and return the number of changed rows."""
    cursor = connection.execute(
        "DELETE FROM categories WHERE id = ? AND user_id = ?",
        (category_id, user_id),
    )
    return cursor.rowcount


def delete_for_user(connection, user_id):
    """Delete all of one user's categories and return the number of rows."""
    cursor = connection.execute(
        "DELETE FROM categories WHERE user_id = ?",
        (user_id,),
    )
    return cursor.rowcount
