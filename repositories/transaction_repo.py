"""All SQL statements for transactions."""


def create_transaction(
    connection, user_id, category_id, amount_paisa, kind, description, tx_date
):
    """Insert a transaction and return the new id."""
    cursor = connection.execute(
        """
        INSERT INTO transactions
            (user_id, category_id, amount_paisa, kind, description, tx_date)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (user_id, category_id, amount_paisa, kind, description, tx_date),
    )
    return cursor.lastrowid


def list_transactions(
    connection, user_id, date_from=None, date_to=None, category_id=None, kind=None, text=None
):
    """Return the user's transactions with optional filters."""
    conditions = ["t.user_id = ?"]
    params = [user_id]

    if date_from:
        conditions.append("t.tx_date >= ?")
        params.append(date_from)
    if date_to:
        conditions.append("t.tx_date <= ?")
        params.append(date_to)
    if category_id:
        conditions.append("t.category_id = ?")
        params.append(category_id)
    if kind:
        conditions.append("t.kind = ?")
        params.append(kind)
    if text:
        conditions.append("LOWER(t.description) LIKE ?")
        params.append(f"%{text.lower()}%")

    where = " AND ".join(conditions)
    rows = connection.execute(
        f"""
        SELECT t.*, c.name AS category_name
        FROM transactions t
        JOIN categories c ON c.id = t.category_id AND c.user_id = t.user_id
        WHERE {where}
        ORDER BY t.tx_date DESC, t.id DESC
        """,
        params,
    ).fetchall()
    return [dict(row) for row in rows]


def get_transaction(connection, user_id, transaction_id):
    """Return one transaction that belongs to the user, or None."""
    row = connection.execute(
        """
        SELECT t.*, c.name AS category_name
        FROM transactions t
        JOIN categories c ON c.id = t.category_id AND c.user_id = t.user_id
        WHERE t.id = ? AND t.user_id = ?
        """,
        (transaction_id, user_id),
    ).fetchone()
    return dict(row) if row else None


def update_transaction(
    connection,
    user_id,
    transaction_id,
    category_id,
    amount_paisa,
    kind,
    description,
    tx_date,
):
    """Update a transaction and return the number of changed rows."""
    cursor = connection.execute(
        """
        UPDATE transactions
        SET category_id = ?, amount_paisa = ?, kind = ?, description = ?, tx_date = ?
        WHERE id = ? AND user_id = ?
        """,
        (
            category_id,
            amount_paisa,
            kind,
            description,
            tx_date,
            transaction_id,
            user_id,
        ),
    )
    return cursor.rowcount


def delete_transaction(connection, user_id, transaction_id):
    """Delete a transaction and return the number of changed rows."""
    cursor = connection.execute(
        "DELETE FROM transactions WHERE id = ? AND user_id = ?",
        (transaction_id, user_id),
    )
    return cursor.rowcount


def count_for_category(connection, user_id, category_id):
    """Count the user's transactions that use one category."""
    row = connection.execute(
        """
        SELECT COUNT(*) AS total FROM transactions
        WHERE user_id = ? AND category_id = ?
        """,
        (user_id, category_id),
    ).fetchone()
    return row["total"]


def delete_for_user(connection, user_id):
    """Delete all of one user's transactions and return the number of rows."""
    cursor = connection.execute(
        "DELETE FROM transactions WHERE user_id = ?",
        (user_id,),
    )
    return cursor.rowcount
