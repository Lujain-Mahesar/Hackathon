"""Budget rules: set limits, delete them and calculate spending status."""

import datetime

from core.config import get_db_path
from repositories import budget_repo, category_repo
from repositories.database import get_connection
from services.errors import NotFoundError
from services.identity import current_user_id


def _user_id(token):
    """Return the user id from a valid token for an existing account."""
    return current_user_id(token)


def _valid_month(month):
    """Return a YYYY-MM month string or raise a friendly error."""
    text = str(month or "")
    if len(text) != 7:
        raise ValueError("Month must use the YYYY-MM format.")
    try:
        datetime.datetime.strptime(text, "%Y-%m")
    except ValueError as error:
        raise ValueError("Month must use the YYYY-MM format.") from error
    return text


def _valid_limit(limit_paisa):
    """Return a positive whole-paisa limit or raise a friendly error."""
    if not isinstance(limit_paisa, int) or isinstance(limit_paisa, bool):
        raise ValueError("Budget limit must be a whole number of paisa.")
    if limit_paisa <= 0:
        raise ValueError("Budget limit must be greater than zero.")
    return limit_paisa


def _expense_category(connection, user_id, category_id):
    """Return the user's expense category or raise a friendly error."""
    category = category_repo.get_category(connection, user_id, category_id)
    if not category:
        raise NotFoundError("Category not found.")
    if category["kind"] != "expense":
        raise ValueError("Budgets can only use expense categories.")
    return category


def calculate_status(spent_paisa, limit_paisa):
    """Return ok below 80%, warning from 80% to 100%, and over above 100%."""
    _valid_limit(limit_paisa)
    if spent_paisa * 100 < limit_paisa * 80:
        return "ok"
    if spent_paisa <= limit_paisa:
        return "warning"
    return "over"


def set_budget(token, category_id, month, limit_paisa):
    """Create or update a budget and return its id."""
    user_id = _user_id(token)
    month = _valid_month(month)
    _valid_limit(limit_paisa)
    connection = get_connection(get_db_path())
    try:
        _expense_category(connection, user_id, category_id)
        existing = budget_repo.get_by_category_month(
            connection, user_id, category_id, month
        )
        if existing:
            budget_repo.update_budget(connection, user_id, existing["id"], limit_paisa)
            budget_id = existing["id"]
        else:
            budget_id = budget_repo.create_budget(
                connection, user_id, category_id, month, limit_paisa
            )
        connection.commit()
        return budget_id
    finally:
        connection.close()


def delete_budget(token, budget_id):
    """Delete a budget that belongs to the signed-in user."""
    user_id = _user_id(token)
    connection = get_connection(get_db_path())
    try:
        if not budget_repo.get_budget(connection, user_id, budget_id):
            raise NotFoundError("Budget not found.")
        budget_repo.delete_budget(connection, user_id, budget_id)
        connection.commit()
    finally:
        connection.close()


def get_budget_status(token, month):
    """Return the user's budgets for a month with spending and status."""
    user_id = _user_id(token)
    month = _valid_month(month)
    connection = get_connection(get_db_path())
    try:
        budgets = budget_repo.list_by_month(connection, user_id, month)
        spent = budget_repo.spent_by_category(connection, user_id, month)
    finally:
        connection.close()

    results = []
    for budget in budgets:
        spent_paisa = spent.get(budget["category_id"], 0)
        limit_paisa = budget["limit_paisa"]
        results.append(
            {
                **budget,
                "spent_paisa": spent_paisa,
                "remaining_paisa": limit_paisa - spent_paisa,
                "percent_used": round(spent_paisa / limit_paisa * 100, 1),
                "status": calculate_status(spent_paisa, limit_paisa),
            }
        )
    return results
