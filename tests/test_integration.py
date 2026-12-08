"""One full service flow from registration to dashboard export."""

import csv
import datetime
import io

from services import (
    analytics_service,
    budget_service,
    category_service,
    transaction_service,
)
from services.auth_service import login, register


def _find_category(token, name):
    """Return the named category for this user."""
    for category in category_service.list_categories(token):
        if category["name"] == name:
            return category
    raise AssertionError(f"Category {name} not found")


def test_full_flow_from_registration_to_csv_export():
    user_id = register("integration_user", "password123")
    token = login("integration_user", "password123")
    assert user_id > 0

    salary = _find_category(token, "Salary")
    food = _find_category(token, "Food")
    shopping = _find_category(token, "Shopping")
    today = datetime.date.today().isoformat()
    month = datetime.date.today().strftime("%Y-%m")

    transaction_service.add_transaction(
        token, salary["id"], 10000000, "Monthly salary", today, "income"
    )
    transaction_service.add_transaction(
        token, food["id"], 2700000, "Groceries", today, "expense"
    )
    transaction_service.add_transaction(
        token, shopping["id"], 1200000, "Clothes", today, "expense"
    )

    budget_service.set_budget(token, food["id"], month, 3000000)
    budget_service.set_budget(token, shopping["id"], month, 1000000)

    statuses = {
        row["category_name"]: row
        for row in budget_service.get_budget_status(token, month)
    }
    assert statuses["Food"]["percent_used"] == 90.0
    assert statuses["Food"]["status"] == "warning"
    assert statuses["Shopping"]["percent_used"] == 120.0
    assert statuses["Shopping"]["status"] == "over"

    summary = analytics_service.get_summary(token, month)
    assert summary["income_paisa"] == 10000000
    assert summary["expense_paisa"] == 3900000
    assert summary["net_paisa"] == 6100000
    assert summary["savings_rate"] == 61.0

    csv_text = analytics_service.export_csv(
        token, f"{month}-01", today
    )
    reader = csv.DictReader(io.StringIO(csv_text))
    assert reader.fieldnames == [
        "date",
        "type",
        "category",
        "description",
        "amount",
    ]
    rows = {
        (row["type"], row["category"], row["description"], row["amount"])
        for row in reader
    }
    assert rows == {
        ("income", "Salary", "Monthly salary", "100000.00"),
        ("expense", "Food", "Groceries", "27000.00"),
        ("expense", "Shopping", "Clothes", "12000.00"),
    }
