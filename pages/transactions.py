"""Transactions page: add, filter, list, edit and delete."""

import datetime

import pandas as pd
import streamlit as st

from pages._auth_guard import require_login
from services import category_service, transaction_service
from services.errors import NotFoundError

INCOME_COLOR = "#3C7A5A"
EXPENSE_COLOR = "#B4533A"
MUTED_COLOR = "#6E766F"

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


def signed_money(transaction):
    """Show an amount with a plus or minus sign."""
    sign = "+" if transaction["kind"] == "income" else "-"
    return f"{sign} {format_money(transaction['amount_paisa'])}"


def color_amount_column(series):
    """Return CSS colours for the amount column."""
    return [
        f"color: {INCOME_COLOR}; font-weight: 600"
        if str(value).startswith("+")
        else f"color: {EXPENSE_COLOR}; font-weight: 600"
        for value in series
    ]


def color_description_column(series):
    """Return muted CSS for empty description cells."""
    return [
        f"color: {MUTED_COLOR}" if str(value) == "-" else ""
        for value in series
    ]


def kind_from_label(label):
    """Map the radio label to a kind value."""
    return "income" if label == "Income" else "expense"


flash = st.session_state.pop("tx_flash", None)
if flash:
    st.success(flash)

st.title("Transactions")
st.caption("Record money in and money out. Amounts are stored in paisa.")

all_categories = category_service.list_categories(token)
category_names = {category["id"]: category["name"] for category in all_categories}

st.subheader("Add transaction")
with st.form("add_transaction"):
    first_row = st.columns([2.2, 1.4, 1.6, 1.6], vertical_alignment="bottom")
    kind_label = first_row[0].radio("Type", ["Expense", "Income"], horizontal=True)
    kind = kind_from_label(kind_label)
    kind_categories = [
        category for category in all_categories if category["kind"] == kind
    ]

    amount = first_row[1].number_input(
        "Amount (Rs)", min_value=0.0, step=100.0, format="%.2f"
    )
    if kind_categories:
        category_id = first_row[2].selectbox(
            "Category",
            [category["id"] for category in kind_categories],
            format_func=lambda value: category_names.get(value, "Unknown"),
        )
    else:
        category_id = None
        first_row[2].info(f"No {kind} categories yet.")
    tx_date = first_row[3].date_input("Date", value=datetime.date.today())

    second_row = st.columns([5, 1], vertical_alignment="bottom")
    with second_row[0]:
        description = st.text_input("Description", placeholder="Groceries at Imtiaz")
    with second_row[1]:
        submitted = st.form_submit_button(
            "Add", type="primary", use_container_width=True
        )

if submitted:
    if category_id is None:
        st.error("Add a category first on the Categories page.")
    else:
        try:
            transaction_service.add_transaction(
                token,
                category_id,
                rupees_to_paisa(amount),
                description,
                tx_date.isoformat(),
                kind,
            )
            st.session_state["tx_flash"] = "Transaction added."
            st.rerun()
        except (ValueError, NotFoundError) as error:
            st.error(str(error))

with st.expander("Filters", expanded=True):
    filter_row = st.columns(5, vertical_alignment="bottom")
    date_from = filter_row[0].date_input("From", value=None, key="filter_from")
    date_to = filter_row[1].date_input("To", value=None, key="filter_to")
    category_filter = filter_row[2].selectbox(
        "Category",
        [None] + [category["id"] for category in all_categories],
        format_func=lambda value: "All categories"
        if value is None
        else category_names.get(value, "Unknown"),
        key="filter_category",
    )
    kind_filter_label = filter_row[3].selectbox(
        "Type", ["All", "Income", "Expense"], key="filter_kind"
    )
    search_text = filter_row[4].text_input("Search description", key="filter_search")

kind_filter = None if kind_filter_label == "All" else kind_from_label(kind_filter_label)
filters_active = any(
    [
        date_from is not None,
        date_to is not None,
        category_filter is not None,
        kind_filter is not None,
        bool(search_text.strip()),
    ]
)

transactions = transaction_service.list_transactions(
    token,
    date_from=date_from.isoformat() if date_from else None,
    date_to=date_to.isoformat() if date_to else None,
    category_id=category_filter,
    kind=kind_filter,
    text=search_text.strip() or None,
)

st.subheader("Recent transactions")
if not transactions:
    if filters_active:
        st.info("No transactions match these filters.")
    else:
        st.info("No transactions yet. Add your first one above.")
else:
    rows = []
    for transaction in transactions:
        rows.append(
            {
                "Date": transaction["tx_date"],
                "Description": transaction["description"] or "-",
                "Category": transaction["category_name"],
                "Amount": signed_money(transaction),
            }
        )
    frame = pd.DataFrame(rows)
    styled = frame.style.apply(color_amount_column, subset=["Amount"]).apply(
        color_description_column, subset=["Description"]
    )
    st.dataframe(
        styled,
        hide_index=True,
        use_container_width=True,
        column_config={
            "Date": st.column_config.TextColumn("Date"),
            "Description": st.column_config.TextColumn("Description", width="large"),
            "Category": st.column_config.TextColumn("Category"),
            "Amount": st.column_config.TextColumn("Amount"),
        },
    )

    with st.expander("Edit or delete a transaction", expanded=False):
        labels = {
            transaction["id"]: (
                f"{transaction['tx_date']} · {transaction['category_name']} · "
                f"{signed_money(transaction)}"
            )
            for transaction in transactions
        }
        selected_id = st.selectbox(
            "Choose a transaction",
            list(labels.keys()),
            format_func=lambda value: labels.get(value, "Unknown"),
            key="edit_transaction_id",
        )
        chosen = transaction_service.get_transaction(token, selected_id)
        edit_kind = chosen["kind"]
        edit_categories = [
            category for category in all_categories if category["kind"] == edit_kind
        ]

        with st.form("edit_transaction"):
            fields_row = st.columns([1, 1, 1], vertical_alignment="bottom")
            edit_amount = fields_row[0].number_input(
                "Amount (Rs)",
                min_value=0.0,
                step=100.0,
                value=chosen["amount_paisa"] / 100,
                format="%.2f",
            )
            edit_category = fields_row[1].selectbox(
                "Category",
                [category["id"] for category in edit_categories],
                index=[category["id"] for category in edit_categories].index(
                    chosen["category_id"]
                ),
                format_func=lambda value: category_names.get(value, "Unknown"),
            )
            edit_date = fields_row[2].date_input(
                "Date", value=datetime.date.fromisoformat(chosen["tx_date"])
            )
            edit_description = st.text_input(
                "Description", value=chosen["description"] or ""
            )

            actions_row = st.columns([1.2, 1.2, 3], vertical_alignment="center")
            saved = actions_row[0].form_submit_button(
                "Save changes", type="primary", width=180
            )
            deleted = actions_row[1].form_submit_button(
                "Delete", type="secondary", width=180
            )
            confirm_delete = actions_row[2].checkbox(
                "I understand deleting this transaction cannot be undone.",
                key=f"confirm_delete_{selected_id}",
            )

        if saved:
            try:
                transaction_service.edit_transaction(
                    token,
                    selected_id,
                    edit_category,
                    rupees_to_paisa(edit_amount),
                    edit_description,
                    edit_date.isoformat(),
                    edit_kind,
                )
                st.session_state["tx_flash"] = "Transaction updated."
                st.rerun()
            except (ValueError, NotFoundError) as error:
                st.error(str(error))

        if deleted:
            if not confirm_delete:
                st.error("Tick the confirmation box before deleting.")
            else:
                try:
                    transaction_service.delete_transaction(token, selected_id)
                    st.session_state["tx_flash"] = "Transaction deleted."
                    st.rerun()
                except (ValueError, NotFoundError) as error:
                    st.error(str(error))
