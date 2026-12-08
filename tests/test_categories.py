"""Tests for category rules."""

import pytest

from services import category_service, transaction_service
from services.errors import NotFoundError


def find_category(token, name):
    """Return the user's category with this name."""
    for category in category_service.list_categories(token):
        if category["name"] == name:
            return category
    raise AssertionError(f"Category {name} not found")


def test_default_categories_are_created_on_registration(user_token):
    categories = category_service.list_categories(user_token)
    names = {category["name"] for category in categories}
    expected = {
        "Salary",
        "Freelance",
        "Food",
        "Transport",
        "Rent",
        "Utilities",
        "Education",
        "Shopping",
        "Health",
    }
    assert expected <= names
    assert find_category(user_token, "Salary")["kind"] == "income"
    assert find_category(user_token, "Food")["kind"] == "expense"


def test_create_and_rename_category(user_token):
    category_id = category_service.create_category(user_token, "Subscriptions", "expense")
    category_service.rename_category(user_token, category_id, "Streaming")
    assert category_service.get_category(user_token, category_id)["name"] == "Streaming"


def test_duplicate_category_name_is_rejected(user_token):
    category_service.create_category(user_token, "Gifts", "expense")
    with pytest.raises(ValueError):
        category_service.create_category(user_token, "Gifts", "expense")
    with pytest.raises(ValueError):
        category_service.create_category(user_token, "gifts", "expense")


def test_empty_category_name_is_rejected(user_token):
    with pytest.raises(ValueError):
        category_service.create_category(user_token, "   ", "expense")


def test_bad_category_kind_is_rejected(user_token):
    with pytest.raises(ValueError):
        category_service.create_category(user_token, "Bonus", "savings")


def test_deleting_category_in_use_is_blocked(user_token):
    category_id = category_service.create_category(user_token, "Travel", "expense")
    transaction_service.add_transaction(
        user_token, category_id, 50000, "Train to Lahore", "2026-01-10", "expense"
    )
    with pytest.raises(ValueError):
        category_service.delete_category(user_token, category_id)
    assert category_service.get_category(user_token, category_id)["name"] == "Travel"


def test_deleting_unused_category_works(user_token):
    category_id = category_service.create_category(user_token, "Temporary", "expense")
    category_service.delete_category(user_token, category_id)
    with pytest.raises(NotFoundError):
        category_service.get_category(user_token, category_id)
