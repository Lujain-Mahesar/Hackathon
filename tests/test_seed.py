"""Tests for the repeatable demo data seed."""

import datetime

from core.config import get_db_path
from repositories import transaction_repo, user_repo
from repositories.database import get_connection
from scripts import seed_demo
from services import budget_service
from services.auth_service import login


def test_seed_creates_two_users_with_repeatable_financial_data():
    counts = seed_demo.seed()
    ayesha_token = login("ayesha", seed_demo.DEMO_PASSWORD)
    login("bilal", seed_demo.DEMO_PASSWORD)

    connection = get_connection(get_db_path())
    try:
        ayesha = user_repo.get_user_by_username(connection, "ayesha")
        bilal = user_repo.get_user_by_username(connection, "bilal")
        assert ayesha is not None
        assert bilal is not None
        ayesha_transactions = transaction_repo.list_transactions(
            connection, ayesha["id"]
        )
        bilal_transactions = transaction_repo.list_transactions(
            connection, bilal["id"]
        )
        budget_months = connection.execute(
            "SELECT DISTINCT month FROM budgets WHERE user_id = ?",
            (ayesha["id"],),
        ).fetchall()
    finally:
        connection.close()

    assert len(ayesha_transactions) == counts["ayesha"]
    assert len(bilal_transactions) == counts["bilal"]
    assert len(ayesha_transactions) > 100
    assert len({row["tx_date"][:7] for row in ayesha_transactions}) >= 6
    assert all(
        isinstance(row["amount_paisa"], int) and row["amount_paisa"] > 0
        for row in ayesha_transactions
    )
    assert all(row["user_id"] == ayesha["id"] for row in ayesha_transactions)
    assert all(row["user_id"] == bilal["id"] for row in bilal_transactions)
    ayesha_ids = {row["id"] for row in ayesha_transactions}
    bilal_ids = {row["id"] for row in bilal_transactions}
    assert ayesha_ids.isdisjoint(bilal_ids)
    assert len({row["month"] for row in budget_months}) >= 6

    month = datetime.date.today().strftime("%Y-%m")
    statuses = {
        row["category_name"]: row["status"]
        for row in budget_service.get_budget_status(ayesha_token, month)
    }
    assert statuses["Food"] == "warning"
    assert statuses["Shopping"] == "over"


def test_seed_is_safe_to_run_twice():
    first_counts = seed_demo.seed()
    second_counts = seed_demo.seed()
    assert second_counts == first_counts

    connection = get_connection(get_db_path())
    try:
        users = [
            user_repo.get_user_by_username(connection, "ayesha"),
            user_repo.get_user_by_username(connection, "bilal"),
        ]
        transaction_counts = [
            len(transaction_repo.list_transactions(connection, user["id"]))
            for user in users
        ]
    finally:
        connection.close()

    assert transaction_counts == [
        second_counts["ayesha"],
        second_counts["bilal"],
    ]
