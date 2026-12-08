"""Transaction rules: add, edit, delete and list."""

import datetime

from core.config import get_db_path
from repositories import category_repo, transaction_repo
from repositories.database import get_connection
from services.errors import NotFoundError
from services.identity import current_user_id

VALID_KINDS = ("income", "expense")


def _user_id(token):
    """Return the user id from a valid token for an existing account."""
    return current_user_id(token)


def _valid_amount(amount_paisa):
    """Return the amount or raise a friendly error."""
    if not isinstance(amount_paisa, int) or isinstance(amount_paisa, bool):
        raise ValueError("Amount must be a whole number of paisa.")
    if amount_paisa <= 0:
        raise ValueError("Amount must be greater than zero.")
    return amount_paisa


def _valid_date(tx_date):
    """Return a valid ISO date string that is not in the future."""
    try:
        parsed = datetime.date.fromisoformat(str(tx_date))
    except (TypeError, ValueError) as error:
        raise ValueError("Date must be a valid date (YYYY-MM-DD).") from error
    if parsed > datetime.date.today():
        raise ValueError("Date cannot be in the future.")
    return parsed.isoformat()


def _valid_kind(kind):
    """Return the kind or raise a friendly error."""
    if kind not in VALID_KINDS:
        raise ValueError("Type must be income or expense.")
    return kind


def _owned_category(connection, user_id, category_id, kind):
    """Return the user's category and check it matches the kind."""
    category = category_repo.get_category(connection, user_id, category_id)
    if not category:
        raise NotFoundError("Category not found.")
    if category["kind"] != kind:
        raise ValueError("Category does not match the transaction type.")
    return category


def add_transaction(token, category_id, amount_paisa, description, tx_date, kind):
    """Add a transaction for the signed-in user and return its id."""
    user_id = _user_id(token)
    _valid_amount(amount_paisa)
    tx_date = _valid_date(tx_date)
    kind = _valid_kind(kind)
    connection = get_connection(get_db_path())
    try:
        _owned_category(connection, user_id, category_id, kind)
        transaction_id = transaction_repo.create_transaction(
            connection,
            user_id,
            category_id,
            amount_paisa,
            kind,
            (description or "").strip(),
            tx_date,
        )
        connection.commit()
        return transaction_id
    finally:
        connection.close()


def edit_transaction(
    token, transaction_id, category_id, amount_paisa, description, tx_date, kind
):
    """Edit a transaction that belongs to the signed-in user."""
    user_id = _user_id(token)
    _valid_amount(amount_paisa)
    tx_date = _valid_date(tx_date)
    kind = _valid_kind(kind)
    connection = get_connection(get_db_path())
    try:
        if not transaction_repo.get_transaction(connection, user_id, transaction_id):
            raise NotFoundError("Transaction not found.")
        _owned_category(connection, user_id, category_id, kind)
        transaction_repo.update_transaction(
            connection,
            user_id,
            transaction_id,
            category_id,
            amount_paisa,
            kind,
            (description or "").strip(),
            tx_date,
        )
        connection.commit()
    finally:
        connection.close()


def delete_transaction(token, transaction_id):
    """Delete a transaction that belongs to the signed-in user."""
    user_id = _user_id(token)
    connection = get_connection(get_db_path())
    try:
        if not transaction_repo.get_transaction(connection, user_id, transaction_id):
            raise NotFoundError("Transaction not found.")
        transaction_repo.delete_transaction(connection, user_id, transaction_id)
        connection.commit()
    finally:
        connection.close()


def list_transactions(
    token, date_from=None, date_to=None, category_id=None, kind=None, text=None
):
    """Return the signed-in user's transactions, newest first."""
    user_id = _user_id(token)
    if kind is not None:
        _valid_kind(kind)
    connection = get_connection(get_db_path())
    try:
        return transaction_repo.list_transactions(
            connection,
            user_id,
            date_from=date_from,
            date_to=date_to,
            category_id=category_id,
            kind=kind,
            text=text,
        )
    finally:
        connection.close()


def get_transaction(token, transaction_id):
    """Return one transaction or raise NotFoundError."""
    user_id = _user_id(token)
    connection = get_connection(get_db_path())
    try:
        transaction = transaction_repo.get_transaction(
            connection, user_id, transaction_id
        )
    finally:
        connection.close()
    if not transaction:
        raise NotFoundError("Transaction not found.")
    return transaction
