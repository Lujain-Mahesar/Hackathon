"""Budgets page: set monthly limits and see overspending warnings."""

import datetime
import html

import streamlit as st

from pages._auth_guard import require_login
from services import budget_service, category_service
from services.errors import NotFoundError

OK_COLOR = "#3C7A5A"
WARNING_COLOR = "#C79A3B"
OVER_COLOR = "#B4533A"
STATUS_COLORS = {"ok": OK_COLOR, "warning": WARNING_COLOR, "over": OVER_COLOR}
STATUS_LABELS = {"ok": "On track", "warning": "Warning", "over": "Over budget"}
MONTHS = [
    "January",
    "February",
    "March",
    "April",
    "May",
    "June",
    "July",
    "August",
    "September",
    "October",
    "November",
    "December",
]

user = require_login()
token = st.session_state["token"]


def rupees_to_paisa(rupees):
    """Turn a rupee amount from the form into integer paisa."""
    return int(round(float(rupees) * 100))


def group_indian(rupees):
    """Format a whole number with Indian digit grouping."""
    text = str(abs(int(rupees)))
    if len(text) <= 3:
        return text
    last_three = text[-3:]
    rest = text[:-3]
    groups = []
    while len(rest) > 2:
        groups.insert(0, rest[-2:])
        rest = rest[:-2]
    if rest:
        groups.insert(0, rest)
    return ",".join(groups + [last_three])


def format_money(paisa):
    """Format integer paisa as Rs 12,500 or Rs 12,500.50."""
    paisa = abs(int(paisa))
    rupees, paise = divmod(paisa, 100)
    grouped = group_indian(rupees)
    if paise:
        return f"Rs {grouped}.{paise:02d}"
    return f"Rs {grouped}"


def percent_text(value):
    """Format a percentage without unnecessary decimals."""
    return f"{value:.0f}%"


def show_budget_row(budget):
    """Show one budget row with a progress bar, status and delete button."""
    color = STATUS_COLORS[budget["status"]]
    percent = min(max(budget["percent_used"], 0), 100)
    over_text = ""
    if budget["status"] == "over":
        over_text = (
            '<div class="budget-over">Over by '
            f'{format_money(budget["spent_paisa"] - budget["limit_paisa"])}</div>'
        )

    with st.container(key=f"budget_row_{budget['id']}"):
        row = st.columns([2, 5, 1.5, 1.2], vertical_alignment="center")
        row[0].markdown(f"**{html.escape(budget['category_name'])}**")
        row[1].markdown(
            '<div class="budget-bar">'
            f'<div class="budget-fill" style="width:{percent}%;background:{color};"></div>'
            "</div>"
            f'<div class="budget-caption">{format_money(budget["spent_paisa"])} '
            f'of {format_money(budget["limit_paisa"])}</div>',
            unsafe_allow_html=True,
        )
        row[2].markdown(
            f'<div class="budget-status" style="color:{color}">'
            f'{STATUS_LABELS[budget["status"]]}</div>{over_text}',
            unsafe_allow_html=True,
        )
        with row[3]:
            if st.button(
                "Delete",
                key=f"delete_budget_{budget['id']}",
                type="secondary",
                width=80,
            ):
                try:
                    budget_service.delete_budget(token, budget["id"])
                    st.session_state["budget_flash"] = "Budget deleted."
                    st.rerun()
                except (ValueError, NotFoundError) as error:
                    st.error(str(error))


flash = st.session_state.pop("budget_flash", None)
if flash:
    st.success(flash)

st.title("Budgets")
st.caption("Set a monthly limit for each expense category and watch your pace.")

today = datetime.date.today()
years = list(range(today.year - 5, today.year + 2))
month_row = st.columns([1, 1], vertical_alignment="bottom")
month_name = month_row[0].selectbox("Month", MONTHS, index=today.month - 1)
year = month_row[1].selectbox(
    "Year", years, index=years.index(today.year)
)
month = f"{year}-{MONTHS.index(month_name) + 1:02d}"

budgets = budget_service.get_budget_status(token, month)
alerts = [
    f"{budget['category_name']} is at {percent_text(budget['percent_used'])} of its budget."
    for budget in budgets
    if budget["status"] in ("warning", "over")
]
if alerts:
    st.warning(" ".join(alerts))

expense_categories = category_service.list_categories(token, kind="expense")
category_names = {
    category["id"]: category["name"] for category in expense_categories
}

with st.form("set_budget"):
    form_row = st.columns([2.4, 2.0, 1.2], vertical_alignment="bottom")
    if expense_categories:
        category_id = form_row[0].selectbox(
            "Category",
            [category["id"] for category in expense_categories],
            format_func=lambda value: category_names.get(value, "Unknown"),
        )
    else:
        category_id = None
        form_row[0].info("No expense categories yet.")
    limit = form_row[1].number_input(
        "Monthly limit (Rs)", min_value=0.0, step=500.0, format="%.2f"
    )
    submitted = form_row[2].form_submit_button(
        "Save budget", type="primary", use_container_width=True
    )

if submitted:
    if category_id is None:
        st.error("Add an expense category first on the Categories page.")
    else:
        try:
            budget_service.set_budget(
                token, category_id, month, rupees_to_paisa(limit)
            )
            st.session_state["budget_flash"] = "Budget saved."
            st.rerun()
        except (ValueError, NotFoundError) as error:
            st.error(str(error))

st.subheader("Monthly budgets")
if not budgets:
    st.info("No budgets for this month. Set one above.")
else:
    for budget in budgets:
        show_budget_row(budget)
