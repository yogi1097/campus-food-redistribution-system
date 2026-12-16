from pathlib import Path

import streamlit as st

_FONT_LINK = (
    '<link rel="preconnect" href="https://fonts.googleapis.com">'
    '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
    '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap">'
)


def load_css() -> None:
    here = Path(__file__).parent
    css = " ".join((here / name).read_text(encoding="utf-8") for name in ("global.css", "pages.css"))
    # The <style> block must be the first thing in its own call, so blank lines inside the CSS
    # can't end the HTML block early.
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)
    st.markdown(_FONT_LINK, unsafe_allow_html=True)