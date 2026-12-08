"""Tests for dashboard analytics and CSV export."""

import csv
import datetime
import io

from services import analytics_service, category_service, transaction_service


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
    """Return the previous month as YYYY-MM."""
    first_day = datetime.date.today().replace(day=1)
    return (first_day - datetime.timedelta(days=1)).strftime("%Y-%m")


def month_date(month, day):
    """Return an ISO date in the given month."""
    year, month_number = (int(part) for part in month.split("-"))
    return datetime.date(year, month_number, day).isoformat()


def current_month_range():
    """Return the first day and today for the current month."""
    today = datetime.date.today()
    return today.replace(day=1).isoformat(), today.isoformat()


def test_savings_rate_zero_income_normal_and_negative():
    assert analytics_service.savings_rate(0, 50000) == 0.0
    assert analytics_service.savings_rate(100000, 40000) == 60.0
    assert analytics_service.savings_rate(100000, 130000) == -30.0


def test_percent_change_previous_zero_increase_and_decrease():
    assert analytics_service.percent_change(50000, 0) == 100.0
    assert analytics_service.percent_change(0, 0) == 0.0
    assert analytics_service.percent_change(150, 100) == 50.0
    assert analytics_service.percent_change(80, 100) == -20.0


def test_summary_monthly_totals(user_token):
    food = find_category(user_token, "Food")
    salary = find_category(user_token, "Salary")
    current = current_month()
    previous = previous_month()
    transaction_service.add_transaction(
        user_token, salary["id"], 100000, "Salary", month_date(current, 1), "income"
    )
    transaction_service.add_transaction(
        user_token, food["id"], 30000, "Groceries", month_date(current, 1), "expense"
    )
    transaction_service.add_transaction(
        user_token, food["id"], 20000, "Lunch", month_date(current, 1), "expense"
    )
    transaction_service.add_transaction(
        user_token, food["id"], 15000, "Old lunch", month_date(previous, 15), "expense"
    )

    summary = analytics_service.get_summary(user_token, current)
    assert summary["income_paisa"] == 100000
    assert summary["expense_paisa"] == 50000
    assert summary["net_paisa"] == 50000
    assert summary["savings_rate"] == 50.0
    assert summary["previous_expense_paisa"] == 15000
    assert summary["previous_net_paisa"] == -15000


def test_category_breakdown_and_monthly_totals(user_token):
    food = find_category(user_token, "Food")
    transport = find_category(user_token, "Transport")
    salary = find_category(user_token, "Salary")
    current = current_month()
    previous = previous_month()
    transaction_service.add_transaction(
        user_token, salary["id"], 100000, "Salary", month_date(current, 1), "income"
    )
    transaction_service.add_transaction(
        user_token, food["id"], 40000, "Groceries", month_date(current, 1), "expense"
    )
    transaction_service.add_transaction(
        user_token, transport["id"], 10000, "Bus", month_date(current, 1), "expense"
    )
    transaction_service.add_transaction(
        user_token, food["id"], 70000, "Old groceries", month_date(previous, 15), "expense"
    )

    breakdown = analytics_service.get_category_breakdown(user_token, current)
    assert [(row["category_name"], row["total_paisa"]) for row in breakdown] == [
        ("Food", 40000),
        ("Transport", 10000),
    ]

    trend = analytics_service.get_monthly_trend(user_token)
    assert len(trend) == 6
    by_month = {row["month"]: row for row in trend}
    assert by_month[current]["income_paisa"] == 100000
    assert by_month[current]["expense_paisa"] == 50000
    assert by_month[previous]["expense_paisa"] == 70000


def test_csv_export_has_expected_header_and_only_this_users_rows(
    user_token, other_token
):
    salary = find_category(user_token, "Salary")
    food = find_category(user_token, "Food")
    other_food = find_category(other_token, "Food")
    date_from, date_to = current_month_range()
    transaction_service.add_transaction(
        user_token, salary["id"], 250000, "A private salary", date_to, "income"
    )
    transaction_service.add_transaction(
        user_token, food["id"], 50000, "A private lunch", date_to, "expense"
    )
    transaction_service.add_transaction(
        other_token, other_food["id"], 70000, "B private lunch", date_to, "expense"
    )

    text = analytics_service.export_csv(user_token, date_from, date_to)
    rows = list(csv.reader(io.StringIO(text)))
    assert rows[0] == ["date", "type", "category", "description", "amount"]
    descriptions = [row[3] for row in rows[1:]]
    amounts = [row[4] for row in rows[1:]]
    assert "A private salary" in descriptions
    assert "A private lunch" in descriptions
    assert "B private lunch" not in descriptions
    assert "2500.00" in amounts
    assert "500.00" in amounts


def test_other_user_never_sees_analytics(user_token, other_token):
    food = find_category(user_token, "Food")
    salary = find_category(user_token, "Salary")
    date_from, date_to = current_month_range()
    transaction_service.add_transaction(
        user_token, salary["id"], 500000, "A salary", date_to, "income"
    )
    transaction_service.add_transaction(
        user_token, food["id"], 200000, "A groceries", date_to, "expense"
    )

    summary = analytics_service.get_summary(other_token, current_month())
    assert summary["income_paisa"] == 0
    assert summary["expense_paisa"] == 0
    assert summary["net_paisa"] == 0
    assert analytics_service.get_category_breakdown(
        other_token, current_month()
    ) == []
    assert analytics_service.get_recent_transactions(other_token) == []
    assert all(
        row["income_paisa"] == 0 and row["expense_paisa"] == 0
        for row in analytics_service.get_monthly_trend(other_token)
    )

    other_csv = analytics_service.export_csv(
        other_token, date_from, date_to
    )
    assert "A salary" not in other_csv
    assert "A groceries" not in other_csv
