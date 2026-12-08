"""Dashboard calculations and CSV export rules."""

import calendar
import csv
import datetime
import io

from core.config import get_db_path
from repositories import analytics_repo, transaction_repo
from repositories.database import get_connection
from services import budget_service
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


def _valid_date(value):
    """Return an ISO date string or raise a friendly error."""
    if isinstance(value, datetime.date):
        return value.isoformat()
    try:
        return datetime.date.fromisoformat(str(value)).isoformat()
    except (TypeError, ValueError) as error:
        raise ValueError("Dates must use the YYYY-MM-DD format.") from error


def _month_range(month):
    """Return the first and last ISO date for a YYYY-MM month."""
    month = _valid_month(month)
    year, month_number = (int(part) for part in month.split("-"))
    last_day = calendar.monthrange(year, month_number)[1]
    return f"{month}-01", f"{month}-{last_day:02d}"


def _previous_month(month):
    """Return the YYYY-MM month before the given month."""
    year, month_number = (int(part) for part in _valid_month(month).split("-"))
    if month_number == 1:
        return f"{year - 1}-12"
    return f"{year}-{month_number - 1:02d}"


def _last_months(count):
    """Return the last count months, ending with the current month."""
    today = datetime.date.today()
    month_index = today.year * 12 + today.month - 1
    months = []
    for offset in range(count - 1, -1, -1):
        value = month_index - offset
        months.append(f"{value // 12}-{value % 12 + 1:02d}")
    return months


def savings_rate(income_paisa, expense_paisa):
    """Return the percent of income saved, or zero without income."""
    if income_paisa <= 0:
        return 0.0
    return round((income_paisa - expense_paisa) / income_paisa * 100, 1)


def percent_change(current, previous):
    """Return percent change, or None when only the previous value is zero."""
    if previous == 0:
        return 0.0 if current == 0 else None
    return round((current - previous) / previous * 100, 1)


def _month_totals(connection, user_id, month):
    """Return summary numbers for one month."""
    date_from, date_to = _month_range(month)
    totals = analytics_repo.totals_by_kind(
        connection, user_id, date_from, date_to
    )
    income_paisa = totals["income_paisa"]
    expense_paisa = totals["expense_paisa"]
    return {
        "income_paisa": income_paisa,
        "expense_paisa": expense_paisa,
        "net_paisa": income_paisa - expense_paisa,
        "savings_rate": savings_rate(income_paisa, expense_paisa),
    }


def get_summary(token, month):
    """Return this month's totals, last month's totals and percent changes."""
    user_id = _user_id(token)
    month = _valid_month(month)
    previous_month = _previous_month(month)
    connection = get_connection(get_db_path())
    try:
        current = _month_totals(connection, user_id, month)
        previous = _month_totals(connection, user_id, previous_month)
    finally:
        connection.close()

    return {
        **current,
        "previous_month": previous_month,
        "previous_income_paisa": previous["income_paisa"],
        "previous_expense_paisa": previous["expense_paisa"],
        "previous_net_paisa": previous["net_paisa"],
        "previous_savings_rate": previous["savings_rate"],
        "income_change": percent_change(
            current["income_paisa"], previous["income_paisa"]
        ),
        "expense_change": percent_change(
            current["expense_paisa"], previous["expense_paisa"]
        ),
        "net_change": percent_change(
            current["net_paisa"], previous["net_paisa"]
        ),
        "savings_rate_change": percent_change(
            current["savings_rate"], previous["savings_rate"]
        ),
    }


def get_category_breakdown(token, month):
    """Return this month's expense totals by category."""
    user_id = _user_id(token)
    date_from, date_to = _month_range(month)
    connection = get_connection(get_db_path())
    try:
        return analytics_repo.spending_by_category(
            connection, user_id, date_from, date_to
        )
    finally:
        connection.close()


def get_monthly_trend(token):
    """Return income and expense totals for the last six months."""
    user_id = _user_id(token)
    months = _last_months(6)
    date_from = f"{months[0]}-01"
    date_to = _month_range(months[-1])[1]
    connection = get_connection(get_db_path())
    try:
        rows = analytics_repo.monthly_series(
            connection, user_id, date_from, date_to
        )
    finally:
        connection.close()

    by_month = {row["month"]: row for row in rows}
    return [
        {
            "month": month,
            "income_paisa": by_month.get(month, {}).get("income_paisa", 0),
            "expense_paisa": by_month.get(month, {}).get("expense_paisa", 0),
        }
        for month in months
    ]


def get_budget_alerts(token, month):
    """Return only the budget rows that are warning or over."""
    budgets = budget_service.get_budget_status(token, month)
    return [
        budget for budget in budgets if budget["status"] in ("warning", "over")
    ]


def get_recent_transactions(token):
    """Return the signed-in user's five latest transactions."""
    user_id = _user_id(token)
    today = datetime.date.today().isoformat()
    connection = get_connection(get_db_path())
    try:
        return analytics_repo.recent_transactions(
            connection, user_id, "1900-01-01", today
        )
    finally:
        connection.close()


def export_csv(token, date_from, date_to):
    """Return the user's transactions in a date range as CSV text."""
    user_id = _user_id(token)
    date_from = _valid_date(date_from)
    date_to = _valid_date(date_to)
    if date_from > date_to:
        raise ValueError("From date must be before To date.")

    connection = get_connection(get_db_path())
    try:
        rows = transaction_repo.list_transactions(
            connection,
            user_id,
            date_from=date_from,
            date_to=date_to,
        )
    finally:
        connection.close()

    output = io.StringIO()
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(
        ["date", "type", "category", "description", "amount"]
    )
    for row in rows:
        writer.writerow(
            [
                row["tx_date"],
                row["kind"],
                row["category_name"],
                row["description"],
                f"{row['amount_paisa'] / 100:.2f}",
            ]
        )
    return output.getvalue()
