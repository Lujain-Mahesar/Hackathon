"""Login and create-account page."""

import streamlit as st

from services.auth_service import login, register

LEFT_PANEL_HTML = """
<div class="hisaab-left">
  <div class="hisaab-wordmark">Hisaab</div>
  <div class="hisaab-left-main">
    <h1>Know where your money goes.</h1>
    <p class="hisaab-left-copy">
      A private ledger for your income, spending and savings.
    </p>
    <svg class="hisaab-bars" viewBox="0 0 320 120" aria-hidden="true">
      <rect x="4" y="74" width="24" height="46" rx="4" fill="#B4533A"></rect>
      <rect x="44" y="58" width="24" height="62" rx="4" fill="#C79A3B"></rect>
      <rect x="84" y="66" width="24" height="54" rx="4" fill="#B4533A"></rect>
      <rect x="124" y="42" width="24" height="78" rx="4" fill="#C79A3B"></rect>
      <rect x="164" y="50" width="24" height="70" rx="4" fill="#B4533A"></rect>
      <rect x="204" y="28" width="24" height="92" rx="4" fill="#C79A3B"></rect>
      <rect x="244" y="34" width="24" height="86" rx="4" fill="#B4533A"></rect>
      <rect x="284" y="14" width="24" height="106" rx="4" fill="#C79A3B"></rect>
      <path d="M8 96 C 60 70, 110 104, 160 58 S 260 44, 312 18"
            fill="none" stroke="#F5F0E6" stroke-width="2" stroke-linecap="round"></path>
    </svg>
  </div>
  <div class="hisaab-left-note">
    Fictional demo data only. Your records stay on this computer.
  </div>
</div>
"""


def show_login_form():
    """Render the sign-in form."""
    with st.form("login_form"):
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Sign in", type="primary", use_container_width=True)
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
        username = st.text_input("Username")
        password = st.text_input("Password (at least 8 characters)", type="password")
        submitted = st.form_submit_button(
            "Create account", type="primary", use_container_width=True
        )
    if submitted:
        try:
            register(username, password)
        except ValueError as error:
            st.error(str(error))
            return
        st.success("Account created. Switch to Sign in to continue.")


st.markdown(LEFT_PANEL_HTML, unsafe_allow_html=True)

with st.container(key="login_wrap"):
    st.markdown('<div class="login-mobile-wordmark">Hisaab</div>', unsafe_allow_html=True)
    with st.container(key="login_card"):
        st.markdown('<div class="login-card-title">Welcome to Hisaab</div>', unsafe_allow_html=True)
        st.markdown(
            '<div class="login-card-subtitle">A private ledger for your everyday money.</div>',
            unsafe_allow_html=True,
        )
        sign_in_tab, create_tab = st.tabs(["Sign in", "Create account"])
        with sign_in_tab:
            show_login_form()
        with create_tab:
            show_register_form()
