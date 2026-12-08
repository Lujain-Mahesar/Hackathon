"""Tests for budget limits and overspending status."""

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


def current_month():
    """Return the current month as YYYY-MM."""
    return datetime.date.today().strftime("%Y-%m")


def previous_month():
    """Return the month before the current month as YYYY-MM."""
    first_day = datetime.date.today().replace(day=1)
    return (first_day - datetime.timedelta(days=1)).strftime("%Y-%m")


def current_month_date(day):
    """Return an ISO date in the current month."""
    return datetime.date.today().replace(day=day).isoformat()


def previous_month_date(day):
    """Return an ISO date in the previous month."""
    first_day = datetime.date.today().replace(day=1)
    last_day = first_day - datetime.timedelta(days=1)
    return last_day.replace(day=day).isoformat()


@pytest.mark.parametrize(
    "spent, expected",
    [(7900, "ok"), (8000, "warning"), (10000, "warning"), (10100, "over")],
)
def test_calculate_status_boundaries(spent, expected):
    assert budget_service.calculate_status(spent, 10000) == expected


def test_set_budget_creates_then_updates(user_token):
    food = find_category(user_token, "Food")
    first_id = budget_service.set_budget(user_token, food["id"], current_month(), 500000)
    second_id = budget_service.set_budget(user_token, food["id"], current_month(), 750000)

    assert first_id == second_id
    budgets = budget_service.get_budget_status(user_token, current_month())
    assert len(budgets) == 1
    assert budgets[0]["limit_paisa"] == 750000


def test_budget_uses_only_selected_month_expenses(user_token):
    food = find_category(user_token, "Food")
    salary = find_category(user_token, "Salary")
    budget_service.set_budget(user_token, food["id"], current_month(), 100000)
    transaction_service.add_transaction(
        user_token, food["id"], 40000, "Current groceries", current_month_date(1), "expense"
    )
    transaction_service.add_transaction(
        user_token, food["id"], 10000, "Current lunch", current_month_date(1), "expense"
    )
    transaction_service.add_transaction(
        user_token,
        food["id"],
        99900,
        "Last month groceries",
        previous_month_date(15),
        "expense",
    )
    transaction_service.add_transaction(
        user_token, salary["id"], 500000, "Salary", current_month_date(1), "income"
    )

    budget = budget_service.get_budget_status(user_token, current_month())[0]
    assert budget["spent_paisa"] == 50000
    assert budget["remaining_paisa"] == 50000
    assert budget["percent_used"] == 50.0
    assert budget["status"] == "ok"


def test_budget_status_warning_and_over(user_token):
    food = find_category(user_token, "Food")
    transport = find_category(user_token, "Transport")
    budget_service.set_budget(user_token, food["id"], current_month(), 10000)
    budget_service.set_budget(user_token, transport["id"], current_month(), 10000)
    transaction_service.add_transaction(
        user_token, food["id"], 8000, "Food", current_month_date(1), "expense"
    )
    transaction_service.add_transaction(
        user_token, transport["id"], 10001, "Bus", current_month_date(1), "expense"
    )

    budgets = {
        budget["category_name"]: budget
        for budget in budget_service.get_budget_status(user_token, current_month())
    }
    assert budgets["Food"]["status"] == "warning"
    assert budgets["Food"]["percent_used"] == 80.0
    assert budgets["Transport"]["status"] == "over"
    assert budgets["Transport"]["remaining_paisa"] == -1


def test_delete_budget(user_token):
    food = find_category(user_token, "Food")
    budget_id = budget_service.set_budget(
        user_token, food["id"], current_month(), 500000
    )
    budget_service.delete_budget(user_token, budget_id)
    assert budget_service.get_budget_status(user_token, current_month()) == []
    with pytest.raises(NotFoundError):
        budget_service.delete_budget(user_token, budget_id)


def test_zero_or_negative_limit_is_rejected(user_token):
    food = find_category(user_token, "Food")
    with pytest.raises(ValueError):
        budget_service.set_budget(user_token, food["id"], current_month(), 0)
    with pytest.raises(ValueError):
        budget_service.set_budget(user_token, food["id"], current_month(), -100)


def test_income_category_cannot_get_a_budget(user_token):
    salary = find_category(user_token, "Salary")
    with pytest.raises(ValueError):
        budget_service.set_budget(user_token, salary["id"], current_month(), 500000)


def test_bad_month_is_rejected(user_token):
    food = find_category(user_token, "Food")
    with pytest.raises(ValueError):
        budget_service.set_budget(user_token, food["id"], "2026-13", 500000)
    with pytest.raises(ValueError):
        budget_service.set_budget(user_token, food["id"], "December", 500000)
