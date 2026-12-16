"""My Orders (student): every reservation, newest first."""
from html import escape

import streamlit as st

from components.html import html

from components.footer import render_footer
from components.navbar import render_student_navbar
from db import repo
from utils.fmt import day_label, money, window_short
from utils.images import img_data_uri
from utils.state import go

STATUS_PILL = {
    "preparing": ("PREPARING", "amber"), "ready": ("READY FOR PICKUP", "blue"),
    "picked_up": ("PICKED UP", "green"), "expired": ("EXPIRED", "gray"), "cancelled": ("CANCELLED", "red"),
}


def _row(o: dict) -> str:
    uri = img_data_uri("foods", o["image"]) if o.get("image") else None
    thumb = f'<img src="{uri}" alt="">' if uri else "<span>🍽️</span>"
    label, tone = STATUS_PILL[o["status"]]
    when = "Tonight" if o["service_date"] == repo._today() else day_label(o["service_date"])
    return (
        f'<div class="ah-mo-row"><div class="ah-od-thumb ah-od-thumb--sm">{thumb}</div>'
        f'<div class="ah-mo-main"><div class="ah-mo-top"><b>{escape(o["item_name"])}</b>'
        f'<span class="ah-spill ah-spill--{tone}">{label}</span></div>'
        f'<div class="ah-mo-meta">#{repo.order_code(o["id"])} · {escape(o["hall"])} · {when}, '
        f'{window_short(o["pickup_start"], o["pickup_end"])} · Qty {o["qty"]}</div></div>'
        f'<div class="ah-mo-total">{money(o["total"])}</div></div>'
    )


def render() -> None:
    user = st.session_state.user
    render_student_navbar(active="orders")
    orders = repo.orders_for_user(user["id"])
    active, history = repo.split_student_orders(orders)

    with st.container(key="myorders_main", gap=None):
        html('<div class="ah-h1">My Orders</div>'
                f'<div class="ah-lead">{len(active)} active reservation{"s" if len(active) != 1 else ""} '
                "tonight. Open an order to see its pickup code.</div>")
        if not orders:
            html('<div class="ah-card ah-mt24"><div class="ah-empty">You haven\'t reserved anything yet. '
                    "Tonight's surplus food is on the home page.</div></div>")
            if st.button("Browse Available Food", key="mo_browse", type="primary"):
                go("student_home")
        active_tab, history_tab = st.tabs([
            f"Active Orders ({len(active)})", f"Order History ({len(history)})"
        ])
        for tab, group, empty in (
            (active_tab, active, "No active reservations tonight."),
            (history_tab, history, "No past orders yet."),
        ):
            with tab:
                if not group:
                    st.info(empty)
                for o in group:
                    with st.container(key=f"morow_{o['id']}", gap=None):
                        html(_row(o))
                        if st.button("View", key=f"mo_view_{o['id']}"):
                            go("order_confirmation", current_order=o["id"])

    render_footer(top_gap=72)
