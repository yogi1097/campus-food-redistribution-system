"""Order confirmation view (student): status tracker, pickup ticket, payment receipt."""
from html import escape

import streamlit as st

from components.html import html

from components.footer import render_footer
from components.icons import icon, solid
from components.navbar import render_student_navbar
from db import repo
from utils.auth import refresh
from utils.fmt import clock, money, time_of, when_label, window_long
from utils.images import img_data_uri
from utils.qr import qr_svg
from utils.state import go

_HEADERS = {
    "preparing": ("Order Confirmed", "Your food has been reserved. Pick it up during the scheduled pickup window.", "ok"),
    "ready": ("Order Confirmed", "Your food has been reserved. Pick it up during the scheduled pickup window.", "ok"),
    "picked_up": ("Order Picked Up", "Thanks for helping reduce food waste at CMU. Enjoy your meal!", "ok"),
    "expired": ("Order Expired", "This order wasn't collected before the pickup deadline.", "bad"),
    "cancelled": ("Order Cancelled", "Dining staff cancelled this order.", "bad"),
}


def _banner(o: dict) -> str:
    s = o["status"]
    if s in ("preparing", "ready"):
        return ('<div class="ah-okbar">' + solid("info_circle", 18, "#16A34A") +
                "<span>Order successfully placed. Your order will remain reserved until the pickup deadline.</span></div>")
    if s == "picked_up":
        return ('<div class="ah-okbar">' + solid("check_circle", 18, "#16A34A") +
                f"<span>Picked up at {time_of(o['picked_up_at'])}. This order is complete.</span></div>")
    if s == "expired":
        return ('<div class="ah-warnbar">' + solid("warning", 18, "#D97706") +
                "<span>The pickup window ended and the food was released to other students.</span></div>")
    return ('<div class="ah-errbar">' + solid("alert_circle", 18, "#DC2626") +
            "<span>This item became unavailable, so dining staff cancelled the order.</span></div>")


def _step(state: str, label: str, sub: str, glyph: str) -> str:
    return (f'<div class="ah-step ah-step--{state}"><span class="ah-step-dot">{glyph}</span>'
            f'<span class="ah-step-label">{label}</span><span class="ah-step-sub">{sub}</span></div>')


def _tracker(o: dict) -> str:
    s = o["status"]
    done = icon("check", 18, "#fff", 3)
    placed, paid = time_of(o["placed_at"]), time_of(o["paid_at"])
    if s == "preparing":
        steps = [_step("done", "Order Confirmed", placed, done), _step("done", "Payment Confirmed", paid, done),
                 _step("current", "Preparing", "Processing...", icon("loader", 18, "#fff", 2.4)),
                 _step("todo", "Ready for Pickup", "--:--", icon("walk", 18, "#6B7280", 1.8))]
        fill, note = 66.6, ('<div class="ah-infobar">' + solid("info_circle", 16, "#2563EB") +
                            "<span>Your order is being prepared.</span></div>")
    elif s == "ready":
        steps = [_step("done", "Order Confirmed", placed, done), _step("done", "Payment Confirmed", paid, done),
                 _step("done", "Preparing", paid, done),
                 _step("current", "Ready for Pickup", time_of(o["ready_at"]), icon("walk", 18, "#fff", 2))]
        fill, note = 100, ('<div class="ah-okbar ah-okbar--sm">' + solid("check_circle", 16, "#16A34A") +
                           "<span>Your order is ready! Show your pickup code at the counter.</span></div>")
    elif s == "picked_up":
        steps = [_step("done", "Order Confirmed", placed, done), _step("done", "Payment Confirmed", paid, done),
                 _step("done", "Preparing", time_of(o["ready_at"]), done),
                 _step("done", "Picked Up", time_of(o["picked_up_at"]), done)]
        fill, note = 100, ""
    else:
        steps = [_step("done", "Order Confirmed", placed, done), _step("done", "Payment Confirmed", paid, done),
                 _step("todo", "Preparing", "--:--", icon("loader", 18, "#6B7280", 1.8)),
                 _step("stop", "Expired" if s == "expired" else "Cancelled", time_of(o["closed_at"]),
                       icon("x", 18, "#fff", 3))]
        fill, note = 100, ""
    return (
        f'<div class="ah-tracker" style="--fill:{fill}%"><div class="ah-track-line"><i></i></div>'
        + "".join(steps) + f"</div>{note}"
    )


def _status_card(o: dict) -> str:
    return (
        '<div class="ah-card ah-card--flush">'
        '<div class="ah-oc-head"><div><div class="ah-kicker">ORDER NUMBER</div>'
        f'<div class="ah-oc-num">#{repo.order_code(o["id"])}</div></div>'
        f'<div class="ah-oc-meta">Placed: {time_of(o["placed_at"])}<br>Dining Hall: {escape(o["hall"])}</div></div>'
        f'<div class="ah-oc-track">{_tracker(o)}</div></div>'
    )


def _details_card(o: dict) -> str:
    uri = img_data_uri("foods", o["image"]) if o.get("image") else None
    thumb = f'<img src="{uri}" alt="">' if uri else '<span>🍽️</span>'
    chips = "".join(f'<span class="ah-gchip">{escape(a.upper())}</span>' for a in o["allergen_list"])
    allergens = f'<div class="ah-od-allergens"><b>ALLERGENS:</b>{chips}</div>' if chips else ""
    return (
        '<div class="ah-card">'
        f'<div class="ah-card-title">{icon("list", 20, "#B00000", 2.2)}<span>Order Details</span></div>'
        f'<div class="ah-od-item"><div class="ah-od-thumb">{thumb}</div>'
        f'<div class="ah-od-info"><div class="ah-od-name">{escape(o["item_name"])}</div>'
        f'<div class="ah-od-line">Dining Hall: <b>{escape(o["hall"])}</b></div>'
        f'<div class="ah-od-line">Pickup Window: <b>{window_long(o["pickup_start"], o["pickup_end"])}</b></div>'
        f"{allergens}</div>"
        f'<div class="ah-od-price"><b>{money(o["total"])}</b><span>Qty: {o["qty"]}</span></div></div>'
        '<div class="ah-totals">'
        f'<div><span>Subtotal</span><span>{money(o["total"])}</span></div>'
        '<div><span>Service Fee</span><span>$0.00</span></div>'
        f'<div class="ah-totals-sum"><span>Total Paid</span><span>{money(o["total"])}</span></div>'
        "</div></div>"
    )


def _payment_card(o: dict) -> str:
    refunded = o["status"] == "cancelled"
    pill = ('<span class="ah-pill ah-pill--gray">REFUNDED</span>' if refunded else
            f'<span class="ah-pill ah-pill--paid">{solid("check_circle", 14, "#16A34A")}PAID</span>')
    brand = escape(o.get("card_brand") or "Card")
    return (
        '<div class="ah-card">'
        f'<div class="ah-card-title">{solid("card", 22, "#B00000")}<span>Payment Information</span></div>'
        '<div class="ah-pay-grid">'
        f'<div><div class="ah-kicker">STATUS</div>{pill}</div>'
        f'<div><div class="ah-kicker">PAYMENT METHOD</div><div class="ah-pay-val">'
        f'<span class="ah-cardlogo">{brand.upper()[:4]}</span>{brand} ending in {escape(o.get("card_last4") or "----")}'
        "</div></div>"
        f'<div><div class="ah-kicker">TRANSACTION ID</div><div class="ah-pay-val">{escape(o.get("txn_id") or "-")}</div></div>'
        f'<div><div class="ah-kicker">DATE &amp; TIME</div><div class="ah-pay-val">{when_label(o["paid_at"])}</div></div>'
        "</div></div>"
    )


def _location_card(o: dict) -> str:
    end = clock(o["pickup_end"])
    return (
        '<div class="ah-card">'
        '<div class="ah-card-h">Pickup Location</div>'
        f'<div class="ah-loc-row"><span class="ah-loc-ic">{solid("pin", 18, "#B00000")}</span>'
        f'<div><b>{escape(o["hall"])}</b><span>After Hours Pickup Counter</span></div></div>'
        f'<div class="ah-loc-row"><span class="ah-loc-ic">{solid("clock", 18, "#B00000")}</span>'
        f'<div><b>{window_long(o["pickup_start"], o["pickup_end"])}</b><span>Pickup Window</span></div></div>'
        '<div class="ah-sep"></div>'
        f'<div class="ah-loc-row"><span class="ah-loc-ic ah-loc-ic--red">{solid("hourglass", 18, "#B00000")}</span>'
        f'<div><b class="ah-red">Deadline: {end}</b><span>Reservation expires</span></div></div>'
        f'<div class="ah-amberbox">{solid("warning", 18, "#F59E0B")}<span>Please arrive before <b>{end}</b>. '
        "Orders not collected by the deadline will be released and are non-refundable.</span></div></div>"
    )


@st.dialog("Pickup code", width="medium")
def _fullscreen_code(code: str) -> None:
    html(f'<div class="ah-qr-full">{qr_svg(code, 300)}<div class="ah-code ah-code--xl">{code}</div>'
            "<p>Show this code to dining staff when collecting your order.</p></div>")


@st.fragment(run_every=20)
def _live_status(order_id: int) -> None:
    """Re-reads the order every 20 s so the tracker follows staff updates without a manual refresh."""
    o = repo.get_order(order_id)
    html(_status_card(o))


def _notifications(user: dict) -> None:
    with st.container(key="notif_card", gap=None):
        html('<div class="ah-card-h">Notification Settings</div>')
        status_on = st.checkbox("Order status updates", value=bool(user["notify_status"]), key="nt_status")
        ready_on = st.checkbox("Ready-for-pickup notification", value=bool(user["notify_ready"]), key="nt_ready")
        if (int(status_on), int(ready_on)) != (user["notify_status"], user["notify_ready"]):
            repo.set_notifications(user["id"], status_on, ready_on)
            st.session_state.user = refresh(user)
            st.toast("Notification preferences saved.")


def render() -> None:
    user = st.session_state.user
    order_id = st.session_state.get("current_order")
    o = repo.get_order(order_id) if order_id else None
    if not o or o["user_id"] != user["id"]:
        mine = repo.orders_for_user(user["id"])
        if not mine:
            go("my_orders")
        o = repo.get_order(mine[0]["id"])
        st.session_state.current_order = o["id"]

    render_student_navbar(active="orders")
    code = repo.order_code(o["id"])
    title, sub, tone = _HEADERS[o["status"]]
    head_icon = solid("check_circle", 30, "#16A34A") if tone == "ok" else solid("alert_circle", 30, "#DC2626")

    with st.container(key="confirm_main", gap=None):
        html(
            f'<div class="ah-oc-title"><span class="ah-oc-badge ah-oc-badge--{tone}">{head_icon}</span>'
            f'<div class="ah-oc-h">{title}</div></div><div class="ah-oc-sub">{sub}</div>{_banner(o)}'
        )
        left, right = st.columns([905, 470], gap="medium")
        with left:
            with st.container(key="oc_left", gap=None):
                _live_status(o["id"])
                html(_details_card(o) + _payment_card(o))
                with st.container(key="oc_actions", horizontal=True, gap="medium"):
                    if st.button("View My Orders", key="oc_my_orders", type="primary", width="stretch"):
                        go("my_orders")
                    if st.button("Back to Available Food", key="oc_back", width="stretch"):
                        go("student_home")
                if o["status"] in repo.ACTIVE:
                    html(f'<div class="ah-oc-note">{solid("alert_circle", 14, "#DC2626")}'
                            "<span>This order can no longer be cancelled.</span></div>")
        with right:
            with st.container(key="oc_right", gap=None):
                html(_location_card(o))
                with st.container(key="code_card", gap=None):
                    html(
                        '<div class="ah-card-h ah-center">Your Pickup Code</div>'
                        f'<div class="ah-qr-frame"><div class="ah-qr-inner">{qr_svg(code, 156)}</div></div>'
                        f'<div class="ah-code">{code}</div>'
                        '<div class="ah-code-hint">Show this code to dining staff when collecting your order.</div>'
                    )
                    if st.button("Show Full Screen Code", key="oc_fullscreen", width="stretch", icon=":material/fullscreen:"):
                        _fullscreen_code(code)
                _notifications(user)

    render_footer(top_gap=72)
