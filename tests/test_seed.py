"""Tests for the repeatable demo data seed."""

import datetime

from core.config import get_db_path
from repositories import transaction_repo, user_repo
from repositories.database import get_connection
from scripts import seed_demo
from services import budget_service
from services.auth_service import login, register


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


def test_seed_if_empty_populates_a_fresh_database():
    counts = seed_demo.seed_if_empty()

    connection = get_connection(get_db_path())
    try:
        ayesha = user_repo.get_user_by_username(connection, "ayesha")
        bilal = user_repo.get_user_by_username(connection, "bilal")
    finally:
        connection.close()

    assert counts is not None
    assert counts["ayesha"] > 0
    assert counts["bilal"] > 0
    assert ayesha is not None
    assert bilal is not None


def test_seed_if_empty_skips_when_users_already_exist():
    register("existing_user", "password123")

    result = seed_demo.seed_if_empty()

    connection = get_connection(get_db_path())
    try:
        existing = user_repo.get_user_by_username(connection, "existing_user")
        ayesha = user_repo.get_user_by_username(connection, "ayesha")
        user_count = user_repo.count_users(connection)
    finally:
        connection.close()

    assert result is None
    assert existing is not None
    assert ayesha is None
    assert user_count == 1


def test_seed_if_empty_does_not_reset_existing_demo_data():
    seed_demo.seed()
    connection = get_connection(get_db_path())
    try:
        ayesha = user_repo.get_user_by_username(connection, "ayesha")
        connection.execute(
            "DELETE FROM transactions WHERE user_id = ?", (ayesha["id"],)
        )
        connection.commit()
        remaining = len(transaction_repo.list_transactions(connection, ayesha["id"]))
    finally:
        connection.close()

    result = seed_demo.seed_if_empty()

    connection = get_connection(get_db_path())
    try:
        after = len(transaction_repo.list_transactions(connection, ayesha["id"]))
    finally:
        connection.close()

    assert result is None
    assert remaining == 0
    assert after == 0

