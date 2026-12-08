"""All SQL statements for monthly budgets."""


def create_budget(connection, user_id, category_id, month, limit_paisa):
    """Insert a budget and return the new id."""
    cursor = connection.execute(
        """
        INSERT INTO budgets (user_id, category_id, month, limit_paisa)
        VALUES (?, ?, ?, ?)
        """,
        (user_id, category_id, month, limit_paisa),
    )
    return cursor.lastrowid


def update_budget(connection, user_id, budget_id, limit_paisa):
    """Update a budget limit and return the number of changed rows."""
    cursor = connection.execute(
        """
        UPDATE budgets SET limit_paisa = ?
        WHERE id = ? AND user_id = ?
        """,
        (limit_paisa, budget_id, user_id),
    )
    return cursor.rowcount


def delete_budget(connection, user_id, budget_id):
    """Delete a budget and return the number of changed rows."""
    cursor = connection.execute(
        "DELETE FROM budgets WHERE id = ? AND user_id = ?",
        (budget_id, user_id),
    )
    return cursor.rowcount


def list_by_month(connection, user_id, month):
    """Return the user's budgets for one month with category names."""
    rows = connection.execute(
        """
        SELECT b.*, c.name AS category_name
        FROM budgets b
        JOIN categories c ON c.id = b.category_id AND c.user_id = b.user_id
        WHERE b.user_id = ? AND b.month = ?
        ORDER BY c.name COLLATE NOCASE
        """,
        (user_id, month),
    ).fetchall()
    return [dict(row) for row in rows]


def get_budget(connection, user_id, budget_id):
    """Return one budget that belongs to the user, or None."""
    row = connection.execute(
        """
        SELECT b.*, c.name AS category_name
        FROM budgets b
        JOIN categories c ON c.id = b.category_id AND c.user_id = b.user_id
        WHERE b.id = ? AND b.user_id = ?
        """,
        (budget_id, user_id),
    ).fetchone()
    return dict(row) if row else None


def get_by_category_month(connection, user_id, category_id, month):
    """Return the user's budget for one category and month, or None."""
    row = connection.execute(
        """
        SELECT * FROM budgets
        WHERE user_id = ? AND category_id = ? AND month = ?
        """,
        (user_id, category_id, month),
    ).fetchone()
    return dict(row) if row else None


def spent_by_category(connection, user_id, month):
    """Return expense totals for each category in one month."""
    rows = connection.execute(
        """
        SELECT category_id, SUM(amount_paisa) AS spent
        FROM transactions
        WHERE user_id = ? AND kind = 'expense' AND substr(tx_date, 1, 7) = ?
        GROUP BY category_id
        """,
        (user_id, month),
    ).fetchall()
    return {row["category_id"]: row["spent"] for row in rows}


def delete_for_user(connection, user_id):
    """Delete all of one user's budgets and return the number of rows."""
    cursor = connection.execute(
        "DELETE FROM budgets WHERE user_id = ?",
        (user_id,),
    )
    return cursor.rowcount
