"""Small guard helpers shared by protected pages."""

import streamlit as st

from services.auth_service import get_current_user


def require_login():
    """Return the signed-in user or stop when the token is missing or invalid."""
    token = st.session_state.get("token")
    if not token:
        st.warning("Please sign in to continue.")
        st.stop()
    try:
        user = get_current_user(token)
    except Exception:
        st.session_state.pop("token", None)
        st.session_state.pop("user", None)
        st.warning("Your session has expired. Please sign in again.")
        st.stop()
    st.session_state["user"] = user
    return user
