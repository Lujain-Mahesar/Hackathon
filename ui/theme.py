"""Inject the shared stylesheet into the Streamlit app."""

from pathlib import Path

import streamlit as st

CSS_FILE = Path(__file__).resolve().parent.parent / "assets" / "style.css"


def load_css():
    """Add assets/style.css to the current page."""
    css = CSS_FILE.read_text(encoding="utf-8")
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)
