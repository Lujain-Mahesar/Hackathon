"""Security rule tests for every token-protected service."""

import csv
import datetime
import io
from datetime import datetime as dt
from datetime import timedelta, timezone

import jwt
import pytest

from core.config import get_db_path, get_jwt_secret
from core.security import (
    ExpiredTokenError,
    InvalidSignatureError,
    MalformedTokenError,
    MissingTokenError,
    create_token,
)
from repositories import user_repo
from repositories.database import get_connection
from services import (
    analytics_service,
    budget_service,
    category_service,
    transaction_service,
)
from services.errors import NotFoundError

ALGORITHM = "HS256"
CURRENT_MONTH = datetime.date.today().strftime("%Y-%m")
TODAY = datetime.date.today().isoformat()


def _expired_token():
    """Return a signed token whose expiry is in the past."""
    now = dt.now(timezone.utc)
    payload = {
        "sub": "1",
        "iat": int((now - timedelta(minutes=120)).timestamp()),
        "exp": int((now - timedelta(minutes=60)).timestamp()),
    }
    return jwt.encode(payload, get_jwt_secret(), algorithm=ALGORITHM)


def _wrong_signature_token():
    """Return a token signed with a different secret."""
    now = dt.now(timezone.utc)
    payload = {
        "sub": "1",
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=60)).timestamp()),
    }
    return jwt.encode(payload, "wrong-test-secret", algorithm=ALGORITHM)


TOKEN_CASES = [
    pytest.param(lambda: None, MissingTokenError, id="missing"),
    pytest.param(
        lambda: "not-a-real-token", MalformedTokenError, id="malformed"
    ),
    pytest.param(_expired_token, ExpiredTokenError, id="expired"),
    pytest.param(
        _wrong_signature_token, InvalidSignatureError, id="wrong-signature"
    ),
]

SERVICE_CALLS = [
    (category_service.list_categories, ()),
    (category_service.get_category, (1,)),
    (category_service.create_category, ("Security Test", "income")),
    (category_service.rename_category, (1, "Renamed")),
    (category_service.delete_category, (1,)),
    (transaction_service.add_transaction, (1, 10000, "Security test", TODAY, "expense")),
    (
        transaction_service.edit_transaction,
        (1, 1, 10000, "Security test", TODAY, "expense"),
    ),
    (transaction_service.delete_transaction, (1,)),
    (transaction_service.list_transactions, ()),
    (transaction_service.get_transaction, (1,)),
    (budget_service.set_budget, (1, CURRENT_MONTH, 100000)),
    (budget_service.delete_budget, (1,)),
    (budget_service.get_budget_status, (CURRENT_MONTH,)),
    (analytics_service.get_summary, (CURRENT_MONTH,)),
    (analytics_service.get_category_breakdown, (CURRENT_MONTH,)),
    (analytics_service.get_monthly_trend, ()),
    (analytics_service.get_budget_alerts, (CURRENT_MONTH,)),
    (analytics_service.get_recent_transactions, ()),
    (analytics_service.export_csv, (f"{CURRENT_MONTH}-01", TODAY)),
]

SERVICE_IDS = [call[0].__name__ for call in SERVICE_CALLS]


@pytest.mark.parametrize("token_factory, expected_error", TOKEN_CASES)
@pytest.mark.parametrize("function, args", SERVICE_CALLS, ids=SERVICE_IDS)
def test_every_service_rejects_bad_tokens(
    token_factory, expected_error, function, args
):
    with pytest.raises(expected_error):
        function(token_factory(), *args)


@pytest.mark.parametrize("function, args", SERVICE_CALLS, ids=SERVICE_IDS)
def test_every_service_rejects_a_deleted_user_token(function, args):
    with pytest.raises(ValueError, match="no longer exists"):
        function(create_token(999999), *args)


def _find_category(token, name):
    """Return the named category for this user."""
    for category in category_service.list_categories(token):
        if category["name"] == name:
            return category
    raise AssertionError(f"Category {name} not found")


def test_user_b_cannot_read_edit_or_delete_user_a_categories(
    user_token, other_token
):
    private_category = category_service.create_category(
        user_token, "Private A Category", "income"
    )
    other_names = {
        category["name"]
        for category in category_service.list_categories(other_token)
    }
    assert "Private A Category" not in other_names
    with pytest.raises(NotFoundError):
        category_service.get_category(other_token, private_category)
    with pytest.raises(NotFoundError):
        category_service.rename_category(
            other_token, private_category, "Hijacked"
        )
    with pytest.raises(NotFoundError):
        category_service.delete_category(other_token, private_category)
    saved = category_service.get_category(user_token, private_category)
    assert saved["name"] == "Private A Category"


def test_user_b_cannot_read_edit_or_delete_user_a_transactions(
    user_token, other_token
):
    food_a = _find_category(user_token, "Food")
    food_b = _find_category(other_token, "Food")
    private_transaction = transaction_service.add_transaction(
        user_token, food_a["id"], 12345, "Private A lunch", TODAY, "expense"
    )
    other_ids = {
        transaction["id"]
        for transaction in transaction_service.list_transactions(other_token)
    }
    assert private_transaction not in other_ids
    with pytest.raises(NotFoundError):
        transaction_service.get_transaction(other_token, private_transaction)
    with pytest.raises(NotFoundError):
        transaction_service.edit_transaction(
            other_token,
            private_transaction,
            food_b["id"],
            99999,
            "Hijacked",
            TODAY,
            "expense",
        )
    with pytest.raises(NotFoundError):
        transaction_service.delete_transaction(other_token, private_transaction)
    saved = transaction_service.get_transaction(user_token, private_transaction)
    assert saved["description"] == "Private A lunch"
    assert saved["amount_paisa"] == 12345


def test_user_b_cannot_read_edit_or_delete_user_a_budgets(user_token, other_token):
    food_a = _find_category(user_token, "Food")
    private_budget = budget_service.set_budget(
        user_token, food_a["id"], CURRENT_MONTH, 500000
    )
    assert budget_service.get_budget_status(other_token, CURRENT_MONTH) == []
    with pytest.raises(NotFoundError):
        budget_service.delete_budget(other_token, private_budget)
    with pytest.raises(NotFoundError):
        budget_service.set_budget(
            other_token, food_a["id"], CURRENT_MONTH, 100000
        )
    saved = budget_service.get_budget_status(user_token, CURRENT_MONTH)
    assert [row["id"] for row in saved] == [private_budget]


def test_bilal_data_never_appears_in_aisha_analytics_or_csv(
    user_token, other_token
):
    salary_a = _find_category(user_token, "Salary")
    food_a = _find_category(user_token, "Food")
    salary_b = _find_category(other_token, "Salary")
    food_b = _find_category(other_token, "Food")
    transaction_service.add_transaction(
        user_token, salary_a["id"], 500000, "A salary", TODAY, "income"
    )
    transaction_service.add_transaction(
        user_token, food_a["id"], 125000, "A groceries", TODAY, "expense"
    )
    transaction_service.add_transaction(
        other_token, salary_b["id"], 900000, "B salary", TODAY, "income"
    )
    transaction_service.add_transaction(
        other_token, food_b["id"], 225000, "B groceries", TODAY, "expense"
    )

    summary = analytics_service.get_summary(user_token, CURRENT_MONTH)
    assert summary["income_paisa"] == 500000
    assert summary["expense_paisa"] == 125000
    assert summary["net_paisa"] == 375000

    breakdown = analytics_service.get_category_breakdown(
        user_token, CURRENT_MONTH
    )
    assert breakdown == [{"category_name": "Food", "total_paisa": 125000}]

    trend = {
        row["month"]: row
        for row in analytics_service.get_monthly_trend(user_token)
    }
    assert trend[CURRENT_MONTH]["income_paisa"] == 500000
    assert trend[CURRENT_MONTH]["expense_paisa"] == 125000

    recent = analytics_service.get_recent_transactions(user_token)
    assert {row["description"] for row in recent} == {"A salary", "A groceries"}

    csv_text = analytics_service.export_csv(
        user_token, f"{CURRENT_MONTH}-01", TODAY
    )
    rows = list(csv.DictReader(io.StringIO(csv_text)))
    assert {row["description"] for row in rows} == {
        "A salary",
        "A groceries",
    }
    assert "B salary" not in csv_text
    assert "B groceries" not in csv_text

    other_summary = analytics_service.get_summary(
        other_token, CURRENT_MONTH
    )
    assert other_summary["income_paisa"] == 900000
    assert other_summary["expense_paisa"] == 225000


def test_sql_injection_text_stays_plain_and_tables_remain(user_token):
    payload = "'; DROP TABLE users; --"
    food = _find_category(user_token, "Food")
    transaction_id = transaction_service.add_transaction(
        user_token, food["id"], 10000, payload, TODAY, "expense"
    )
    saved = transaction_service.get_transaction(user_token, transaction_id)
    assert saved["description"] == payload

    found = transaction_service.list_transactions(user_token, text=payload)
    assert len(found) == 1
    assert found[0]["description"] == payload

    connection = get_connection(get_db_path())
    try:
        rows = connection.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table'"
        ).fetchall()
    finally:
        connection.close()
    table_names = {row["name"] for row in rows}
    assert {"users", "categories", "transactions", "budgets"} <= table_names


def test_passwords_are_stored_as_bcrypt_hashes(user_token):
    connection = get_connection(get_db_path())
    try:
        user = user_repo.get_user_by_username(connection, "aisha_khan")
    finally:
        connection.close()
    assert user["password_hash"].startswith("$2b$")
    assert user["password_hash"] != "password123"
