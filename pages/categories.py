"""Categories page: add, rename and delete income and expense categories."""

import streamlit as st

from pages._auth_guard import require_login
from services import category_service
from services.errors import NotFoundError

user = require_login()
token = st.session_state["token"]


def show_category(category):
    """Show one category with rename and delete controls."""
    with st.expander(category["name"]):
        with st.form(f"rename_{category['id']}"):
            new_name = st.text_input("New name", value=category["name"])
            renamed = st.form_submit_button("Rename", type="primary")
        if renamed:
            try:
                category_service.rename_category(token, category["id"], new_name)
                st.session_state["cat_flash"] = "Category renamed."
                st.rerun()
            except (ValueError, NotFoundError) as error:
                st.error(str(error))

        confirm = st.checkbox(
            "I understand deleting this category cannot be undone.",
            key=f"confirm_category_{category['id']}",
        )
        if st.button(
            "Delete category",
            key=f"delete_category_{category['id']}",
            type="secondary",
        ):
            if not confirm:
                st.error("Tick the confirmation box before deleting.")
            else:
                try:
                    category_service.delete_category(token, category["id"])
                    st.session_state["cat_flash"] = "Category deleted."
                    st.rerun()
                except (ValueError, NotFoundError) as error:
                    st.error(str(error))


def show_column(kind, title):
    """Show one category column with its list and add form."""
    st.subheader(title)
    categories = category_service.list_categories(token, kind=kind)
    if not categories:
        st.info(f"No {kind} categories yet. Add one below.")
    for category in categories:
        show_category(category)

    with st.form(f"add_category_{kind}"):
        name = st.text_input("New category name")
        submitted = st.form_submit_button(
            "Add category", type="primary", use_container_width=True
        )
    if submitted:
        try:
            category_service.create_category(token, name, kind)
            st.session_state["cat_flash"] = "Category added."
            st.rerun()
        except (ValueError, NotFoundError) as error:
            st.error(str(error))


flash = st.session_state.pop("cat_flash", None)
if flash:
    st.success(flash)

st.title("Categories")
st.caption("Group your money with clear income and expense categories.")

income_column, expense_column = st.columns(2, gap="large")
with income_column:
    show_column("income", "Income")
with expense_column:
    show_column("expense", "Expense")
