"""Student home view."""
import streamlit as st

from components.food_card import food_card_html
from components.footer import render_footer
from components.navbar import render_student_navbar
from db import repo
from utils.fmt import window_short
from utils.images import img_data_uri
from utils.state import go

HALLS = ["All Locations", *repo.HALLS]
_EMOJI = {"pizza": "🍕", "pasta": "🍝", "alfredo": "🍝", "salad": "🥗", "chicken": "🍗", "rice": "🍚", "bowl": "🍚"}


def _card_item(p: dict) -> dict:
    """Shape a posting row for the food card component."""
    lower = p["name"].lower()
    sold = p["availability"] == "sold"
    return {
        "id": p["id"], "name": p["name"], "hall": p["hall"], "price": p["price"],
        "remaining": p["remaining"], "status": p["availability"],
        "pickup": "N/A" if sold else window_short(p["pickup_start"], p["pickup_end"]),
        "allergens": p["allergen_list"], "image": p["image"],
        "emoji": next((e for k, e in _EMOJI.items() if k in lower), "🍽️"),
    }


_HISTORY = (
    '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="#6B7280" stroke-width="1.8" '
    'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    '<path d="M3 12a9 9 0 1 0 3-6.7L3 8"/><path d="M3 3v5h5"/><path d="M12 7v5l4 2"/></svg>'
)


def render() -> None:
    user = st.session_state.get("user")
    if not user:
        go("login")
        return

    render_student_navbar(active="home")

    with st.container(key="student_main"):
        first_name = user["name"].split()[0]
        st.markdown(
            f'<div class="ah-h1">Good Evening, {first_name}</div>'
            '<div class="ah-lead">Save food. Save money. Pick up tonight.</div>'
            '<div class="ah-banner"><span class="ah-banner-icon">i</span><div>'
            '<div class="ah-banner-title">Tonight’s surplus food is now available.</div>'
            '<div class="ah-banner-text">Items are first-come, first-served and quantities are limited.</div>'
            "</div></div>",
            unsafe_allow_html=True,
        )

        # Dining hall filter
        with st.container(key="hall_filter"):
            st.markdown('<span class="ah-filter-label">Dining hall</span>', unsafe_allow_html=True)
            for i, hall in enumerate(HALLS):
                is_active = st.session_state.hall_filter == hall
                if st.button(hall, key=f"hall_{i}", type="primary" if is_active else "secondary"):
                    st.session_state.hall_filter = hall
                    st.rerun()

        hall = st.session_state.hall_filter
        items = [_card_item(p) for p in repo.tonight_postings(None if hall == "All Locations" else hall)]
        count = len(items)
        st.markdown(
            '<div class="ah-section"><div class="ah-h2">Available Tonight</div>'
            f'<div class="ah-section-sub"><span class="ah-section-note">{_HISTORY}'
            "<span>Updated by CMU Dining staff</span></span>"
            f'<span>Showing {count} item{"s" if count != 1 else ""}</span></div></div>',
            unsafe_allow_html=True,
        )

        if not items:
            st.markdown(
                '<div class="ah-empty">No surplus food has been posted for this dining hall tonight.</div>',
                unsafe_allow_html=True,
            )

        for start in range(0, len(items), 3):
            cols = st.columns(3, gap="large")
            for col, item in zip(cols, items[start:start + 3]):
                with col:
                    with st.container(key=f"foodcard_{item['status']}_{item['id']}"):
                        st.markdown(
                            food_card_html(item, img_data_uri("foods", item["image"]) if item["image"] else None),
                            unsafe_allow_html=True,
                        )
                        sold = item["status"] == "sold"
                        if st.button(
                            "Not Available" if sold else "View & Order",
                            key=f"order_{item['id']}",
                            disabled=sold,
                            use_container_width=True,
                        ):
                            go("item_detail", selected_item=item["id"])

    render_footer(top_gap=72)