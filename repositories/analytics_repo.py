"""All SQL statements for dashboard analytics and CSV exports."""


def totals_by_kind(connection, user_id, date_from, date_to):
    """Return total income and expense for the user in a date range."""
    row = connection.execute(
        """
        SELECT
            COALESCE(SUM(CASE WHEN kind = 'income' THEN amount_paisa END), 0)
                AS income_paisa,
            COALESCE(SUM(CASE WHEN kind = 'expense' THEN amount_paisa END), 0)
                AS expense_paisa
        FROM transactions
        WHERE user_id = ? AND tx_date BETWEEN ? AND ?
        """,
        (user_id, date_from, date_to),
    ).fetchone()
    return {
        "income_paisa": int(row["income_paisa"]),
        "expense_paisa": int(row["expense_paisa"]),
    }


def spending_by_category(connection, user_id, date_from, date_to):
    """Return expense totals per category for the user in a date range."""
    rows = connection.execute(
        """
        SELECT c.name AS category_name, SUM(t.amount_paisa) AS total_paisa
        FROM transactions t
        JOIN categories c ON c.id = t.category_id AND c.user_id = t.user_id
        WHERE t.user_id = ? AND t.kind = 'expense'
            AND t.tx_date BETWEEN ? AND ?
        GROUP BY c.id, c.name
        ORDER BY total_paisa DESC, c.name COLLATE NOCASE
        """,
        (user_id, date_from, date_to),
    ).fetchall()
    return [dict(row) for row in rows]


def monthly_series(connection, user_id, date_from, date_to):
    """Return income and expense totals per month for a date range."""
    rows = connection.execute(
        """
        SELECT
            substr(tx_date, 1, 7) AS month,
            COALESCE(SUM(CASE WHEN kind = 'income' THEN amount_paisa END), 0)
                AS income_paisa,
            COALESCE(SUM(CASE WHEN kind = 'expense' THEN amount_paisa END), 0)
                AS expense_paisa
        FROM transactions
        WHERE user_id = ? AND tx_date BETWEEN ? AND ?
        GROUP BY substr(tx_date, 1, 7)
        ORDER BY month
        """,
        (user_id, date_from, date_to),
    ).fetchall()
    return [dict(row) for row in rows]


def recent_transactions(connection, user_id, date_from, date_to):
    """Return the user's five latest transactions in a date range."""
    rows = connection.execute(
        """
        SELECT t.tx_date, t.description, t.kind, t.amount_paisa,
            c.name AS category_name
        FROM transactions t
        JOIN categories c ON c.id = t.category_id AND c.user_id = t.user_id
        WHERE t.user_id = ? AND t.tx_date BETWEEN ? AND ?
        ORDER BY t.tx_date DESC, t.id DESC
        LIMIT 5
        """,
        (user_id, date_from, date_to),
    ).fetchall()
    return [dict(row) for row in rows]
