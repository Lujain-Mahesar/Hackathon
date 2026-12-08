"""Placeholder dashboard for signed-in users."""

import streamlit as st

from pages._auth_guard import require_login

user = require_login()
st.title("Dashboard coming soon")
st.write(f"Welcome back, {user['username']}.")
