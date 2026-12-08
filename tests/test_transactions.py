"""Tests for transaction rules."""

import datetime

import pytest

from services import category_service, transaction_service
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


def tomorrow():
    """Return tomorrow's date as an ISO string."""
    return (datetime.date.today() + datetime.timedelta(days=1)).isoformat()


def yesterday():
    """Return yesterday's date as an ISO string."""
    return (datetime.date.today() - datetime.timedelta(days=1)).isoformat()


def test_add_and_list_transactions(user_token):
    food = find_category(user_token, "Food")
    salary = find_category(user_token, "Salary")
    expense_id = transaction_service.add_transaction(
        user_token, food["id"], 1250000, "Monthly groceries", today(), "expense"
    )
    income_id = transaction_service.add_transaction(
        user_token, salary["id"], 25000000, "Monthly salary", today(), "income"
    )

    transactions = transaction_service.list_transactions(user_token)
    ids = [transaction["id"] for transaction in transactions]
    assert expense_id in ids
    assert income_id in ids
    assert ids[0] == income_id
    assert transactions[0]["category_name"] == "Salary"


def test_amount_is_stored_as_integer_paisa(user_token):
    food = find_category(user_token, "Food")
    transaction_id = transaction_service.add_transaction(
        user_token, food["id"], 50000, "Lunch", today(), "expense"
    )
    saved = transaction_service.get_transaction(user_token, transaction_id)
    assert saved["amount_paisa"] == 50000
    assert isinstance(saved["amount_paisa"], int)


def test_edit_transaction(user_token):
    food = find_category(user_token, "Food")
    transport = find_category(user_token, "Transport")
    transaction_id = transaction_service.add_transaction(
        user_token, food["id"], 50000, "Lunch", today(), "expense"
    )
    transaction_service.edit_transaction(
        user_token,
        transaction_id,
        transport["id"],
        75000,
        "Bus card top up",
        today(),
        "expense",
    )
    saved = transaction_service.get_transaction(user_token, transaction_id)
    assert saved["amount_paisa"] == 75000
    assert saved["category_id"] == transport["id"]
    assert saved["description"] == "Bus card top up"


def test_delete_transaction(user_token):
    food = find_category(user_token, "Food")
    transaction_id = transaction_service.add_transaction(
        user_token, food["id"], 50000, "Lunch", today(), "expense"
    )
    transaction_service.delete_transaction(user_token, transaction_id)
    with pytest.raises(NotFoundError):
        transaction_service.get_transaction(user_token, transaction_id)


def test_zero_amount_is_rejected(user_token):
    food = find_category(user_token, "Food")
    with pytest.raises(ValueError):
        transaction_service.add_transaction(
            user_token, food["id"], 0, "Zero", today(), "expense"
        )


def test_negative_amount_is_rejected(user_token):
    food = find_category(user_token, "Food")
    with pytest.raises(ValueError):
        transaction_service.add_transaction(
            user_token, food["id"], -100, "Negative", today(), "expense"
        )


def test_future_date_is_rejected(user_token):
    food = find_category(user_token, "Food")
    with pytest.raises(ValueError):
        transaction_service.add_transaction(
            user_token, food["id"], 50000, "Later", tomorrow(), "expense"
        )


def test_invalid_date_is_rejected(user_token):
    food = find_category(user_token, "Food")
    with pytest.raises(ValueError):
        transaction_service.add_transaction(
            user_token, food["id"], 50000, "Bad date", "not-a-date", "expense"
        )


def test_wrong_category_kind_is_rejected(user_token):
    salary = find_category(user_token, "Salary")
    food = find_category(user_token, "Food")
    with pytest.raises(ValueError):
        transaction_service.add_transaction(
            user_token, salary["id"], 50000, "Wrong", today(), "expense"
        )
    with pytest.raises(ValueError):
        transaction_service.add_transaction(
            user_token, food["id"], 50000, "Wrong", today(), "income"
        )


def test_filters_by_kind_category_text_and_date(user_token):
    food = find_category(user_token, "Food")
    transport = find_category(user_token, "Transport")
    salary = find_category(user_token, "Salary")
    transaction_service.add_transaction(
        user_token, food["id"], 10000, "Coffee", today(), "expense"
    )
    transaction_service.add_transaction(
        user_token, transport["id"], 20000, "Bus ride", today(), "expense"
    )
    transaction_service.add_transaction(
        user_token, salary["id"], 300000, "Salary paid", today(), "income"
    )
    transaction_service.add_transaction(
        user_token, food["id"], 15000, "Lunch yesterday", yesterday(), "expense"
    )

    income_only = transaction_service.list_transactions(user_token, kind="income")
    assert len(income_only) == 1
    assert income_only[0]["description"] == "Salary paid"

    food_only = transaction_service.list_transactions(
        user_token, category_id=food["id"]
    )
    assert len(food_only) == 2

    coffee = transaction_service.list_transactions(user_token, text="cof")
    assert len(coffee) == 1
    assert coffee[0]["description"] == "Coffee"

    from_today = transaction_service.list_transactions(
        user_token, date_from=today()
    )
    descriptions = {transaction["description"] for transaction in from_today}
    assert "Lunch yesterday" not in descriptions
    assert len(from_today) == 3

    until_today = transaction_service.list_transactions(user_token, date_to=yesterday())
    assert len(until_today) == 1
    assert until_today[0]["description"] == "Lunch yesterday"
