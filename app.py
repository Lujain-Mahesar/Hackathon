"""Hisaab entry point and navigation."""

import streamlit as st

from core.config import get_db_path
from repositories.database import init_db
from services.auth_service import get_current_user

st.set_page_config(page_title="Hisaab", layout="wide")

login_page = st.Page("pages/login.py", title="Sign in")
dashboard_page = st.Page("pages/dashboard.py", title="Dashboard")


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
user = current_user()

if user is None:
    st.navigation([login_page]).run()
else:
    st.session_state["user"] = user
    with st.sidebar:
        st.caption(f"Signed in as {user['username']}")
        if st.button("Sign out"):
            st.session_state.clear()
            st.rerun()
    st.navigation([dashboard_page]).run()
