"""Staff dashboard: manage tonight's student orders (fulfillment pipeline)."""
from html import escape

import streamlit as st

from components.html import html

from components.footer import render_footer
from components.icons import icon, solid
from components.navbar import render_staff_navbar
from db import repo
from utils.state import sticky_selectbox
from utils.fmt import ago, clock, time_of
from utils.images import img_data_uri, slugify

PAGE_SIZE = 8
PILL = {"preparing": ("PREPARING", "amber"), "ready": ("READY", "blue"), "picked_up": ("PICKED UP", "green"),
        "expired": ("EXPIRED", "gray"), "cancelled": ("CANCELLED", "red")}
FILTERS = {"All statuses": None, "Preparing": "preparing", "Ready": "ready", "Picked up": "picked_up",
           "Expired / cancelled": "closed"}


def _actor() -> str:
    first, _, last = st.session_state.user["name"].partition(" ")
    return f"{first} {last[:1]}." if last else first


def _avatar(name: str, size: str = "") -> str:
    uri = img_data_uri("avatars", slugify(name))
    if uri:
        return f'<span class="ah-avatar {size}"><img src="{uri}" alt=""></span>'
    initials = "".join(p[0] for p in name.split()[:2]).upper()
    return f'<span class="ah-avatar ah-avatar--initials {size}">{initials}</span>'


def _stat(label: str, value: int, tone: str, glyph: str) -> str:
    return (f'<div class="ah-sc ah-sc--{tone}"><div><div class="ah-sc-label">{label}</div>'
            f'<div class="ah-sc-value">{value}</div></div><span class="ah-sc-ic">{glyph}</span></div>')


# ---------------------------------------------------------------- dialogs
@st.dialog("Verify pickup")
def _verify_dialog(order: dict) -> None:
    code = repo.order_code(order["id"])
    html(f'<p class="ah-dlg-p">Check that the student ID matches <b>{escape(order["student_name"])}</b>, '
            "then scan or type the pickup code shown on their phone.</p>")
    entered = st.text_input("Pickup code", placeholder="AHF-00000", key=f"vp_code_{order['id']}")
    if st.button("Confirm Pickup", type="primary", width="stretch", key=f"vp_go_{order['id']}"):
        if repo.parse_code(entered) != order["id"]:
            st.error(f"That code doesn't match {code}. Ask the student to show their pickup code again.")
        elif repo.verify_pickup(order["id"], _actor()):
            st.session_state.staff_flash = code
            st.rerun()
        else:
            st.error("This order is no longer waiting for pickup.")


@st.dialog("Modify order")
def _modify_dialog(order: dict) -> None:
    html(f'<p class="ah-dlg-p"><b>{escape(order["item_name"])}</b> is no longer available for '
            f'{escape(order["student_name"])}. Swap in another item from tonight\'s menu, or cancel the order.</p>')
    options = [p for p in repo.tonight_postings(order["hall"]) if p["remaining"] >= order["qty"]]
    if options:
        choice = st.selectbox("Substitute item", options, format_func=lambda p: f"{p['name']} ({p['remaining']} left)",
                              key=f"md_pick_{order['id']}")
        if st.button("Swap Item", type="primary", width="stretch", key=f"md_swap_{order['id']}"):
            error = repo.substitute_order(order["id"], choice["id"], _actor())
            if error:
                st.error(error)
            else:
                st.rerun()
    else:
        st.info("Nothing else at this dining hall has enough servings left to substitute.")
    if st.button("Cancel Order", width="stretch", key=f"md_cancel_{order['id']}"):
        repo.cancel_order(order["id"], _actor())
        st.rerun()


@st.dialog("Contact student")
def _contact_dialog(order: dict) -> None:
    email = order.get("email") or "No email on file"
    html(f'<p class="ah-dlg-p"><b>{escape(order["student_name"])}</b><br>{escape(email)}<br>'
            f'Order {repo.order_code(order["id"])} · {escape(order["item_name"])}</p>')
    st.caption("Email and text delivery aren't connected in this prototype. Note the contact details above.")


# ---------------------------------------------------------------- sections
def _orders_table(orders: list[dict]) -> None:
    with st.container(key="ord_table", gap=None):
        with st.container(key="ord_head", horizontal=True, vertical_alignment="center", gap=None):
            html(f'<div class="ah-card-title ah-card-title--m0">{icon("list", 22, "#B00000", 2.4)}'
                    "<span>Tonight's Orders</span></div>")
            st.text_input("Search orders", key="ord_search", placeholder="Search orders...",
                          label_visibility="collapsed", icon=":material/search:")
            with st.popover("", icon=":material/filter_alt:", key="ord_filter_pop"):
                st.radio("Status", list(FILTERS), key="ord_status")

        q = (st.session_state.get("ord_search") or "").strip().lower()
        status = FILTERS[st.session_state.get("ord_status") or "All statuses"]
        rows = [o for o in orders
                if (not q or q in repo.order_code(o["id"]).lower() or q in o["student_name"].lower()
                    or q in o["item_name"].lower())
                and (status is None or o["status"] == status
                     or (status == "closed" and o["status"] in ("expired", "cancelled")))]

        html('<div class="ah-tr ah-tr--head"><span>ORDER ID</span><span>STUDENT</span><span>ITEMS</span>'
                '<span>TIME</span><span>STATUS</span><span class="ah-right">ACTIONS</span></div>')
        if not rows:
            html('<div class="ah-empty">No orders match this search.</div>')
        limit = st.session_state.setdefault("ord_limit", PAGE_SIZE)
        selected = st.session_state.staff_selected
        for o in rows[:limit]:
            sel = " is-sel" if o["id"] == selected else ""
            label, tone = PILL[o["status"]]
            item = escape(o["item_name"]) + (f" ×{o['qty']}" if o["qty"] > 1 else "")
            photo = img_data_uri("avatars", slugify(o["student_name"]))
            who = (f'{_avatar(o["student_name"], "ah-avatar--sm")}' if photo else "") + \
                f"<b>{escape(o['student_name'])}</b>"
            with st.container(key=f"orow_{o['id']}", gap=None):
                html(f'<div class="ah-tr{sel}"><span class="ah-tr-id">{repo.order_code(o["id"])}</span>'
                        f'<span class="ah-tr-who">{who}</span><span>{item}</span>'
                        f'<span>{time_of(o["placed_at"])}</span>'
                        f'<span><i class="ah-spill ah-spill--{tone}">{label}</i></span><span></span></div>')
                if st.button("View / Manage", key=f"ord_view_{o['id']}", type="tertiary"):
                    st.session_state.staff_selected = o["id"]
                    st.rerun()
        if len(rows) > limit:
            if st.button("LOAD PREVIOUS ORDERS", key="ord_more", width="stretch"):
                st.session_state.ord_limit = limit + PAGE_SIZE
                st.rerun()
        else:
            html('<div class="ah-tr-end">ALL OF TONIGHT\'S ORDERS ARE SHOWN</div>')


def _attention(items: list[dict]) -> None:
    html(f'<div class="ah-att-h">{solid("warning", 22, "#F59E0B")}<span>Pickup Attention Required</span></div>')
    if not items:
        html('<div class="ah-card ah-att-none">Nothing needs attention. Every active order is within its '
                "pickup window.</div>")
        return
    for start in range(0, len(items), 2):
        with st.container(key=f"att_grid_{start}", horizontal=True, gap="medium"):
            for o in items[start:start + 2]:
                code = repo.order_code(o["id"])
                if o["attention"] == "expired":
                    with st.container(key=f"attexp_{o['id']}", gap=None):
                        html(
                            '<div class="ah-att-top"><span class="ah-att-tag">WINDOW EXPIRED</span>'
                            f'<span class="ah-att-when">{repo.minutes_overdue(o)} min overdue</span></div>'
                            f'<div class="ah-att-title">{code}: {escape(o["student_name"])}</div>'
                            f'<div class="ah-att-text">Student missed their {clock(o["pickup_start"], False)} - '
                            f'{clock(o["pickup_end"], False)} window. Order is still waiting in the holding area.</div>'
                        )
                        with st.container(key=f"attbtn_{o['id']}", horizontal=True, gap="small"):
                            if st.button("Send Notification", key=f"att_notify_{o['id']}", type="primary"):
                                repo.log_reminder(o["id"], _actor())
                                st.toast(f"Pickup reminder sent to {o['student_name']}.")
                            if st.button("Release Inventory", key=f"att_release_{o['id']}"):
                                repo.release_order(o["id"], _actor())
                                st.toast(f"{code} released. {o['qty']} serving(s) returned to tonight's menu.")
                                st.rerun()
                else:
                    with st.container(key=f"attiss_{o['id']}", gap=None):
                        html(
                            '<div class="ah-att-top"><span class="ah-att-tag">ACTION NEEDED</span>'
                            '<span class="ah-att-when">Out of Stock</span></div>'
                            f'<div class="ah-att-title">{code}: {escape(o["student_name"])}</div>'
                            f'<div class="ah-att-text">Requested \'{escape(o["item_name"])}\' is no longer '
                            "available. Suggest alternative or cancel order.</div>"
                        )
                        with st.container(key=f"attbtn_{o['id']}", horizontal=True, gap="small"):
                            if st.button("Modify Order", key=f"att_modify_{o['id']}", type="primary"):
                                _modify_dialog(repo.get_order(o["id"]))
                            if st.button("Contact Student", key=f"att_contact_{o['id']}"):
                                _contact_dialog(repo.get_order(o["id"]))


def _timeline(o: dict) -> str:
    steps = [("Order Placed", o["placed_at"]), ("Preparing", o["paid_at"]),
             ("Ready for Pickup", o["ready_at"]), ("Picked Up", o["picked_up_at"])]
    reached = {"preparing": 2, "ready": 3, "picked_up": 4}.get(o["status"], 2)
    out = []
    for i, (label, when) in enumerate(steps, start=1):
        if i < reached or (i == reached and o["status"] == "picked_up"):
            state, dot, sub = "done", icon("check", 12, "#fff", 3.5), time_of(when)
        elif i == reached and o["status"] in repo.ACTIVE:
            state, dot, sub = "cur", str(i), time_of(when) + (f" • {escape(o['hall'])}" if i == 3 else "")
        else:
            state, dot, sub = "todo", str(i), "Pending"
        out.append(f'<div class="ah-tl ah-tl--{state}"><span class="ah-tl-dot">{dot}</span>'
                   f"<div><b>{label}</b><small>{sub}</small></div></div>")
    if o["status"] in ("expired", "cancelled"):
        out.append(f'<div class="ah-tl ah-tl--stop"><span class="ah-tl-dot">{icon("x", 12, "#fff", 3.5)}</span>'
                   f'<div><b>{o["status"].title()}</b><small>{time_of(o["closed_at"])}</small></div></div>')
    return "".join(out)


def _details_panel(o) -> None:
    with st.container(key="ord_panel", gap=None):
        if not o:
            html('<div class="ah-panel-head"><span>Order Details</span></div>'
                    '<div class="ah-empty">Select an order to see its details.</div>')
            return
        meta = " • ".join(x for x in (f"ID: {o['student_id']}" if o.get("student_id") else "",
                                      o.get("class_year") or "") if x) or "Student"
        note = f'<p>"{escape(o["note"])}"</p>' if o.get("note") else ""
        item = f"{o['qty']}x {escape(o['item_name'])}"
        html(
            f'<div class="ah-panel-head"><span>Order Details</span><i>{repo.order_code(o["id"])}</i></div>'
            f'<div class="ah-panel-who">{_avatar(o["student_name"], "ah-avatar--xl")}'
            f'<div><b>{escape(o["student_name"])}</b><span>{escape(meta)}</span></div></div>'
            '<div class="ah-panel-body"><div class="ah-kicker">FULFILLMENT STATUS</div>'
            f'<div class="ah-tls">{_timeline(o)}</div><div class="ah-sep"></div>'
            '<div class="ah-kicker">ITEMS REQUESTED</div>'
            f'<div class="ah-req"><div class="ah-req-top"><b>{item}</b><span>SURPLUS</span></div>{note}</div></div>'
        )
        with st.container(key="ord_panel_foot", gap=None):
            s = o["status"]
            if s == "preparing":
                if st.button("MARK READY", key="panel_ready", type="primary", width="stretch"):
                    repo.mark_ready(o["id"], _actor())
                    st.rerun()
            elif s == "ready":
                if st.button("VERIFY PICKUP", key="panel_verify", type="primary", width="stretch"):
                    _verify_dialog(o)
            else:
                st.button({"picked_up": "PICKED UP", "expired": "EXPIRED", "cancelled": "CANCELLED"}[s],
                          key="panel_done", type="primary", width="stretch", disabled=True)


def _activity(hall: str) -> None:
    rows = repo.recent_activity(hall, limit=3)
    items = []
    for a in rows:
        code = repo.order_code(a["order_id"])
        student = escape(a.get("student_name") or "")
        text, tone = {
            "picked_up": (f"{escape(a['actor'])} verified pickup for <em class='ah-red'>{code}</em>", "green"),
            "ready": (f"Order <b>{code}</b> marked as <em class='ah-blue'>READY</em>", "blue"),
            "placed": (f"New Order <b>{code}</b> received from {student}", "amber"),
            "released": (f"<b>{code}</b> released after a missed pickup", "gray"),
            "reminder": (f"Pickup reminder sent to {student} for <b>{code}</b>", "gray"),
            "modified": (f"<b>{code}</b> changed to {escape(a.get('detail') or '')}", "gray"),
            "cancelled": (f"<b>{code}</b> cancelled by {escape(a['actor'])}", "red"),
        }[a["kind"]]
        items.append(f'<div class="ah-act ah-act--{tone}"><small>{ago(a["ts"])}</small><div>{text}</div></div>')
    body = "".join(items) or '<div class="ah-empty">No activity yet tonight.</div>'
    html(f'<div class="ah-card ah-act-card"><div class="ah-card-title">{icon("history", 18, "#6B7280", 2)}'
            f'<span>Recent Order Activity</span></div><div class="ah-acts">{body}</div></div>')


def render() -> None:
    user = st.session_state.user
    st.session_state.setdefault("staff_station", user.get("station") or repo.HALLS[0])
    hall = st.session_state.staff_station
    orders = repo.tonight_orders(hall)
    attention = repo.needs_attention(orders)

    render_staff_navbar(active="staff_dashboard", alerts=len(attention))

    with st.container(key="staff_main", gap=None):
        flash = st.session_state.get("staff_flash")
        if flash:
            with st.container(key="ord_flash", gap=None):
                html(f'<div class="ah-flash"><span class="ah-flash-ic">{icon("check", 16, "#fff", 3)}</span>'
                        f"<span>Pickup confirmed successfully for Order <b>{flash}</b></span></div>")
                if st.button("Dismiss", key="flash_close", type="tertiary", icon=":material/close:"):
                    st.session_state.staff_flash = None
                    st.rerun()

        with st.container(key="ord_titlebar", horizontal=True, vertical_alignment="bottom", gap=None):
            html('<div><div class="ah-h1 ah-h1--xl">Manage Student Orders</div>'
                    '<div class="ah-lead ah-lead--sm">Real-time fulfillment pipeline for tonight\'s surplus food '
                    "distribution.</div></div>")
            sticky_selectbox("STATION:", repo.HALLS, "staff_station", label_visibility="collapsed")

        html(
            f'<div class="ah-remind"><span class="ah-remind-ic">{solid("info_circle", 18, "#fff")}</span><div>'
            "<b>Operational Reminder</b><span>Please ensure student IDs are physically verified against the order "
            "name before releasing food. Surplus quantities are limited.</span></div></div>"
        )
        live = [o for o in orders if o["status"] != "cancelled"]
        html(
            '<div class="ah-sc-row">'
            + _stat("TOTAL ORDERS", len(live), "gray", icon("receipt", 22, "#9CA3AF", 2))
            + _stat("AWAITING PREP", sum(o["status"] == "preparing" for o in orders), "amber",
                    icon("history", 22, "#F59E0B", 2.2))
            + _stat("READY FOR PICKUP", sum(o["status"] == "ready" for o in orders), "blue",
                    solid("box", 22, "#3B82F6"))
            + _stat("COMPLETED", sum(o["status"] == "picked_up" for o in orders), "green",
                    icon("check_double", 22, "#22C55E", 2.4))
            + "</div>"
        )

        ids = {o["id"] for o in orders}
        if st.session_state.staff_selected not in ids:
            first_active = next((o for o in orders if o["status"] in repo.ACTIVE), orders[0] if orders else None)
            st.session_state.staff_selected = first_active["id"] if first_active else None
        selected = repo.get_order(st.session_state.staff_selected) if st.session_state.staff_selected else None

        left, right = st.columns([990, 476], gap="medium")
        with left:
            _orders_table(orders)
            _attention(attention)
        with right:
            _details_panel(selected)
            _activity(hall)

    render_footer(top_gap=72)
