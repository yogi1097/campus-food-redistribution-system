"""Footer component."""
import streamlit as st

COPYRIGHT_YEAR = 2026

_BOLT = (
    '<svg width="14" height="14" viewBox="0 0 24 24" fill="#F59E0B" aria-hidden="true">'
    '<path d="M13 2 4 14h6l-1 8 9-12h-6z"/></svg>'
)


def render_footer(top_gap: int = 64) -> None:
    """Shared footer used on every screen."""
    html = "".join(
        [
            f'<div class="ah-footer" style="margin-top:{top_gap}px">',
            '<div class="ah-footer-top">',
            '<div class="ah-footer-left">',
            '<div class="ah-footer-brand"><span class="ah-logo">C</span>',
            '<span class="ah-footer-name">CMU Dining Services</span></div>',
            '<div class="ah-footer-links">',
            '<a href="#">About</a><a href="#">Food Safety</a>',
            '<a href="#">Help Center</a><a href="#">Contact CMU Dining</a>',
            "</div></div>",
            f'<div class="ah-footer-note">{_BOLT}<span>Availability is updated in real time. '
            "Placing an order reserves the selected quantity for a limited time. "
            "Please ensure you can pick up your order during the specified window.</span></div>",
            "</div>",
            '<div class="ah-footer-bottom">',
            f"<span>© {COPYRIGHT_YEAR} Central Michigan University Dining Services. All rights reserved.</span>",
            '<div class="ah-footer-legal">',
            '<a href="#">Privacy Policy</a><a href="#">Terms of Use</a><a href="#">Accessibility</a>',
            "</div></div></div>",
        ]
    )
    st.markdown(html, unsafe_allow_html=True)