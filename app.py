"""Hisaab entry point and navigation."""

import html

import streamlit as st

from core.config import get_db_path
from repositories.database import init_db
from scripts import seed_demo
from services.auth_service import get_current_user
from ui.theme import load_css

st.set_page_config(page_title="Hisaab", layout="wide", initial_sidebar_state="expanded")
load_css()

HIDE_SIDEBAR_CSS = """
<style>
[data-testid="stSidebar"],
[data-testid="stSidebarCollapsedControl"],
[data-testid="stSidebarCollapseButton"] {
  display: none !important;
}
</style>
"""

dashboard_page = st.Page("pages/dashboard.py", title="Dashboard")
transactions_page = st.Page("pages/transactions.py", title="Transactions")
budgets_page = st.Page("pages/budgets.py", title="Budgets")
categories_page = st.Page("pages/categories.py", title="Categories")
app_pages = [dashboard_page, transactions_page, budgets_page, categories_page]
app_labels = ["Dashboard", "Transactions", "Budgets", "Categories"]


def current_user():
    """Return the signed-in user for the stored token, or None."""
    token = st.session_state.get("token")
    if not token:
        return None
    try:
        return get_current_user(token)
    except Exception:
        st.session_state.pop("token", None)
        st.session_state.pop("user", None)
        return None


init_db(get_db_path())
seed_demo.seed_if_empty()
user = current_user()

if user is None:
    st.markdown(HIDE_SIDEBAR_CSS, unsafe_allow_html=True)
    st.navigation([st.Page("pages/login.py", title="Sign in")], position="hidden").run()
else:
    st.session_state["user"] = user
    nav = st.navigation(app_pages, position="hidden")
    with st.sidebar:
        st.markdown('<div class="sidebar-wordmark">Hisaab</div>', unsafe_allow_html=True)
        for page, label in zip(app_pages, app_labels):
            st.page_link(page, label=label, use_container_width=True)
        with st.container(key="sidebar_bottom"):
            safe_name = html.escape(user["username"])
            st.markdown(
                f'<div class="sidebar-user">Signed in as <strong>{safe_name}</strong></div>',
                unsafe_allow_html=True,
            )
            st.markdown('<div class="sidebar-signout-gap"></div>', unsafe_allow_html=True)
            if st.button("Sign out", type="secondary", use_container_width=True):
                st.session_state.clear()
                st.rerun()
    nav.run()

