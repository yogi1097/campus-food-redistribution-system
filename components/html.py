"""Render a block of trusted, app-generated HTML.

st.markdown keeps inline SVG (st.html strips it). "$" is escaped so prices are never read
as LaTeX math. Strings must not contain blank lines, which would end the HTML block."""
import streamlit as st


def html(markup: str) -> None:
    st.markdown(markup.replace("$", "&#36;"), unsafe_allow_html=True)
