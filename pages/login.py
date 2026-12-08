"""Sign in and create-account page."""

import streamlit as st

from services.auth_service import login, register


def show_login_form():
    """Render the sign-in form."""
    with st.form("login_form"):
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Sign in")
    if submitted:
        try:
            token = login(username, password)
        except ValueError as error:
            st.error(str(error))
            return
        st.session_state["token"] = token
        st.rerun()


def show_register_form():
    """Render the create-account form."""
    with st.form("register_form"):
        username = st.text_input("Choose a username")
        password = st.text_input("Choose a password", type="password")
        submitted = st.form_submit_button("Create account")
    if submitted:
        try:
            register(username, password)
            token = login(username, password)
        except ValueError as error:
            st.error(str(error))
            return
        st.session_state["token"] = token
        st.rerun()


st.title("Hisaab")
st.caption("Smart personal finance and expense management.")

sign_in_tab, create_tab = st.tabs(["Sign in", "Create account"])
with sign_in_tab:
    show_login_form()
with create_tab:
    show_register_form()
