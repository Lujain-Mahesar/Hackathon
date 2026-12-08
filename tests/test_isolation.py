"""Isolation tests: one user must never touch another user's records."""

import datetime

import pytest

from services import budget_service, category_service, transaction_service
from services.errors import NotFoundError


def find_category(token, name):
    """Return the user's category with this name."""
    for category in category_service.list_categories(token):
        if category["name"] == name:
            return category
    raise AssertionError(f"Category {name} not found")


def today():
    """Return today's date as an ISO string."""
    return datetime.date.today().isoformat()


def test_user_b_cannot_list_or_read_user_a_category(user_token, other_token):
    private_category = category_service.create_category(
        user_token, "Side Project", "income"
    )
    other_names = {
        category["name"] for category in category_service.list_categories(other_token)
    }
    assert "Side Project" not in other_names
    with pytest.raises(NotFoundError):
        category_service.get_category(other_token, private_category)


def test_user_b_cannot_rename_or_delete_user_a_category(user_token, other_token):
    private_category = category_service.create_category(
        user_token, "Side Project", "income"
    )
    with pytest.raises(NotFoundError):
        category_service.rename_category(other_token, private_category, "Hijacked")
    with pytest.raises(NotFoundError):
        category_service.delete_category(other_token, private_category)
    assert (
        category_service.get_category(user_token, private_category)["name"]
        == "Side Project"
    )


def test_user_b_cannot_list_or_read_user_a_transaction(user_token, other_token):
    food = find_category(user_token, "Food")
    private_transaction = transaction_service.add_transaction(
        user_token, food["id"], 12345, "Private lunch", today(), "expense"
    )
    with pytest.raises(NotFoundError):
        transaction_service.get_transaction(other_token, private_transaction)
    other_ids = {
        transaction["id"]
        for transaction in transaction_service.list_transactions(other_token)
    }
    assert private_transaction not in other_ids


def test_user_b_cannot_edit_or_delete_user_a_transaction(user_token, other_token):
    food_a = find_category(user_token, "Food")
    food_b = find_category(other_token, "Food")
    private_transaction = transaction_service.add_transaction(
        user_token, food_a["id"], 12345, "Private lunch", today(), "expense"
    )

    with pytest.raises(NotFoundError):
        transaction_service.edit_transaction(
            other_token,
            private_transaction,
            food_b["id"],
            99999,
            "Hijacked",
            today(),
            "expense",
        )
    with pytest.raises(NotFoundError):
        transaction_service.delete_transaction(other_token, private_transaction)

    saved = transaction_service.get_transaction(user_token, private_transaction)
    assert saved["amount_paisa"] == 12345
    assert saved["description"] == "Private lunch"


def test_user_b_cannot_use_user_a_category(user_token, other_token):
    private_category = category_service.create_category(
        user_token, "Private Expense", "expense"
    )
    with pytest.raises(NotFoundError):
        transaction_service.add_transaction(
            other_token, private_category, 10000, "Nope", today(), "expense"
        )


def test_user_b_cannot_list_or_delete_user_a_budget(user_token, other_token):
    month = datetime.date.today().strftime("%Y-%m")
    food = find_category(user_token, "Food")
    private_budget = budget_service.set_budget(
        user_token, food["id"], month, 500000
    )
    assert budget_service.get_budget_status(other_token, month) == []
    with pytest.raises(NotFoundError):
        budget_service.delete_budget(other_token, private_budget)
    assert len(budget_service.get_budget_status(user_token, month)) == 1


def test_user_b_cannot_use_user_a_category_for_budget(user_token, other_token):
    month = datetime.date.today().strftime("%Y-%m")
    private_category = category_service.create_category(
        user_token, "Private Budget", "expense"
    )
    with pytest.raises(NotFoundError):
        budget_service.set_budget(other_token, private_category, month, 500000)
