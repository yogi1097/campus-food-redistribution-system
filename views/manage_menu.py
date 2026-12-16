"""Manage Menu (dining staff): post tonight's surplus food and adjust or close postings."""
from datetime import time
from html import escape

import streamlit as st

from components.html import html

from components.footer import render_footer
from components.navbar import render_staff_navbar
from db import repo
from utils.state import sticky_selectbox
from utils.fmt import money, window_short
from utils.images import ROOT, img_data_uri

FOOD_DIR = ROOT / "assets" / "images" / "foods"


def _photos() -> list[str]:
    return sorted(p.stem for p in FOOD_DIR.iterdir() if p.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp"))


def _post_form(user: dict) -> None:
    with st.container(key="mm_form", gap=None):
        html('<div class="ah-card-h">Post Surplus Food</div>'
                '<div class="ah-mm-hint">Students see new items on the home page right away.</div>')
        with st.form("post_item", clear_on_submit=True, border=False):
            name = st.text_input("Item name", placeholder="e.g. Chicken Alfredo")
            hall = st.selectbox("Dining hall", repo.HALLS,
                                index=repo.HALLS.index(st.session_state.get("staff_station", repo.HALLS[0])))
            with st.container(horizontal=True, gap="small"):
                price = st.number_input("Price ($)", min_value=0.0, max_value=20.0, value=2.0, step=0.25,
                                        format="%.2f")
                qty = st.number_input("Servings", min_value=1, max_value=200, value=6, step=1)
            with st.container(horizontal=True, gap="small"):
                start = st.time_input("Pickup from", value=time(20, 0), step=900)
                end = st.time_input("Pickup until", value=time(21, 0), step=900)
            allergens = st.multiselect("Allergens", repo.ALLERGENS, placeholder="None")
            photo = st.selectbox("Photo", ["No photo", *_photos()])
            submitted = st.form_submit_button("Post to Students", type="primary", width="stretch")
        if submitted:
            if not name.strip():
                st.error("Give the item a name before posting.")
            elif end <= start:
                st.error("The pickup window must end after it starts.")
            else:
                repo.create_posting(
                    hall=hall, name=name, price=price, qty=qty, pickup_start=start.strftime("%H:%M"),
                    pickup_end=end.strftime("%H:%M"), allergens=allergens,
                    image=None if photo == "No photo" else photo, user_id=user["id"])
                st.toast(f"{name.strip()} posted: {qty} servings at {hall}.")
                st.rerun()


def _postings() -> None:
    hall = st.session_state.get("staff_station", repo.HALLS[0])
    posts = repo.tonight_postings(hall, include_closed=True)
    with st.container(key="mm_list", gap=None):
        html(f'<div class="ah-card-h">Tonight at {escape(hall)}</div>'
                '<div class="ah-mm-hint">Adjust servings as food is added or runs out. Closing an item hides it '
                "from students; existing orders are kept.</div>")
        if not posts:
            html('<div class="ah-empty">Nothing posted at this dining hall tonight.</div>')
        for p in posts:
            uri = img_data_uri("foods", p["image"]) if p["image"] else None
            thumb = f'<img src="{uri}" alt="">' if uri else "<span>🍽️</span>"
            closed = p["status"] == "closed"
            tag = ('<span class="ah-spill ah-spill--gray">CLOSED</span>' if closed else
                   {"sold": '<span class="ah-spill ah-spill--red">SOLD OUT</span>',
                    "low": f'<span class="ah-spill ah-spill--amber">ONLY {p["remaining"]} LEFT</span>',
                    "available": '<span class="ah-spill ah-spill--green">AVAILABLE</span>'}[p["availability"]])
            with st.container(key=f"mmrow_{p['id']}", horizontal=True, vertical_alignment="center", gap="small"):
                html(
                    f'<div class="ah-mo-row ah-mo-row--bare"><div class="ah-od-thumb ah-od-thumb--sm">{thumb}</div>'
                    f'<div class="ah-mo-main"><div class="ah-mo-top"><b>{escape(p["name"])}</b>{tag}</div>'
                    f'<div class="ah-mo-meta">{money(p["price"])} · {p["remaining"]} of {p["qty_posted"]} left · '
                    f'Pickup {window_short(p["pickup_start"], p["pickup_end"])}</div></div></div>'
                )
                if st.button("", key=f"mm_minus_{p['id']}", icon=":material/remove:", help="One fewer serving",
                             disabled=p["remaining"] <= 0):
                    repo.adjust_quantity(p["id"], -1)
                    st.rerun()
                if st.button("", key=f"mm_plus_{p['id']}", icon=":material/add:", help="One more serving"):
                    repo.adjust_quantity(p["id"], 1)
                    st.rerun()
                if st.button("Reopen" if closed else "Close", key=f"mm_close_{p['id']}"):
                    repo.set_posting_status(p["id"], "open" if closed else "closed")
                    st.rerun()


def render() -> None:
    user = st.session_state.user
    st.session_state.setdefault("staff_station", user.get("station") or repo.HALLS[0])
    alerts = len(repo.needs_attention(repo.tonight_orders(st.session_state.staff_station)))
    render_staff_navbar(active="manage_menu", alerts=alerts)

    with st.container(key="menu_main", gap=None):
        with st.container(key="mm_titlebar", horizontal=True, vertical_alignment="bottom", gap=None):
            html('<div><div class="ah-h1 ah-h1--xl">Manage Tonight\'s Menu</div>'
                    '<div class="ah-lead ah-lead--sm">Post leftover food at closing time. Students claim it '
                    "first-come, first-served.</div></div>")
            sticky_selectbox("STATION:", repo.HALLS, "staff_station", label_visibility="collapsed")
        left, right = st.columns([470, 905], gap="medium")
        with left:
            _post_form(user)
        with right:
            _postings()

    render_footer(top_gap=72)
