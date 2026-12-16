"""Item detail + checkout (student). Payment is a dummy card form; nothing is charged."""
from html import escape

import streamlit as st

from components.html import html
from components.footer import render_footer
from components.icons import icon, solid
from components.navbar import render_student_navbar
from db import repo
from utils.fmt import money, window_long, window_short
from utils.images import img_data_uri
from utils.payments import TEST_CARD, validate_card
from utils.state import go


# Show the demo card with hyphens, regardless of its stored formatting.
TEST_CARD_DISPLAY = "-".join(
    [
        "".join(ch for ch in TEST_CARD if ch.isdigit())[i:i + 4]
        for i in range(0, len("".join(ch for ch in TEST_CARD if ch.isdigit())), 4)
    ]
)


def _item_card(p: dict) -> str:
    uri = img_data_uri("foods", p["image"]) if p["image"] else None

    media = (
        f'<img src="{uri}" alt="{escape(p["name"])}">'
        if uri
        else '<div class="ah-fc-ph">🍽️</div>'
    )

    low = " ah-stat--low" if p["availability"] == "low" else ""

    chips = "".join(
        f'<span class="ah-chip">{escape(a.upper())}</span>'
        for a in p["allergen_list"]
    )

    allergens = (
        '<div class="ah-fc-allergens">'
        '<span class="ah-chip ah-chip--label">ALLERGENS:</span>'
        f"{chips}</div>"
        if chips
        else '<div class="ah-co-noallergen">No listed allergens</div>'
    )

    return (
        f'<div class="ah-co-img">{media}</div>'
        '<div class="ah-co-body">'
        '<div class="ah-fc-head">'
        f'<span class="ah-co-name">{escape(p["name"])}</span>'
        f'<span class="ah-fc-price">{money(p["price"])}</span>'
        "</div>"
        '<div class="ah-fc-loc">'
        f'{solid("pin", 14, "#6B7280")}'
        f'<span>{escape(p["hall"])}</span>'
        "</div>"
        '<div class="ah-fc-stats">'
        f'<div class="ah-stat{low}">'
        '<div class="ah-stat-label">REMAINING</div>'
        f'<div class="ah-stat-value">{p["remaining"]}</div>'
        "</div>"
        '<div class="ah-stat">'
        '<div class="ah-stat-label">PICKUP</div>'
        '<div class="ah-stat-value ah-stat-value--sm">'
        f'{window_short(p["pickup_start"], p["pickup_end"])}'
        "</div></div>"
        f"</div>{allergens}</div>"
    )


def render() -> None:
    user = st.session_state.user
    p = repo.get_posting(st.session_state.get("selected_item") or 0)

    render_student_navbar(active="home")

    with st.container(key="checkout_main", gap=None):
        if st.button(
            "Back to Available Food",
            key="co_back",
            type="tertiary",
            icon=":material/arrow_back:",
        ):
            go("student_home")

        html(
            '<div class="ah-h1">Review &amp; Reserve</div>'
            '<div class="ah-lead">'
            "Items are first-come, first-served. Your servings are held "
            "as soon as payment goes through."
            "</div>"
        )

        if not p or p["service_date"] != repo._today():
            html(
                '<div class="ah-card ah-mt24">'
                '<div class="ah-empty">'
                "This item isn't on tonight's menu anymore. "
                "Head back to see what's still available."
                "</div></div>"
            )
            render_footer(top_gap=72)
            return

        max_qty = min(repo.MAX_QTY_PER_ORDER, p["remaining"])

        left, right = st.columns([905, 470], gap="medium")

        with left:
            with st.container(key="co_item", gap=None):
                html(_item_card(p))

                if p["availability"] == "sold":
                    html(
                        '<div class="ah-errbar ah-mx24">'
                        + solid("alert_circle", 18, "#DC2626")
                        + "<span>"
                        "Sold out. Every serving of this item has been claimed."
                        "</span></div>"
                    )
                else:
                    with st.container(key="co_opts", gap=None):
                        st.segmented_control(
                            "Quantity",
                            options=list(range(1, max_qty + 1)),
                            default=1,
                            key=f"co_qty_{p['id']}",
                            help=(
                                f"Up to {repo.MAX_QTY_PER_ORDER} "
                                "servings per student."
                            ),
                        )

                        st.text_area(
                            "Note for dining staff (optional)",
                            key=f"co_note_{p['id']}",
                            max_chars=140,
                            placeholder=(
                                "e.g. Extra napkins if available, please."
                            ),
                            height=88,
                        )

        with right:
            with st.container(key="co_pay", gap=None):
                html(
                    '<div class="ah-card-title">'
                    f'{solid("card", 22, "#B00000")}'
                    "<span>Payment</span>"
                    '<span class="ah-demo-tag">DEMO</span>'
                    "</div>"
                    '<div class="ah-infobar ah-infobar--tight">'
                    f'{solid("info_circle", 16, "#2563EB")}'
                    "<span>Demo checkout: no card is charged. "
                    f"Use <b>{TEST_CARD_DISPLAY}</b> with any future expiry "
                    "and any 3-digit CVC.</span>"
                    "</div>"
                )

                sold = p["availability"] == "sold"

                st.text_input(
                    "Name on card",
                    key="co_name",
                    value=user["name"],
                    disabled=sold,
                )

                st.text_input(
                    "Card number",
                    key="co_number",
                    placeholder=TEST_CARD_DISPLAY,
                    max_chars=23,
                    disabled=sold,
                    help=f"Example: {TEST_CARD_DISPLAY}",
                )

                with st.container(
                    key="co_exp_row",
                    horizontal=True,
                    gap="small",
                ):
                    st.text_input(
                        "Expiry",
                        key="co_exp",
                        placeholder="MM/YY",
                        max_chars=5,
                        disabled=sold,
                    )

                    st.text_input(
                        "CVC",
                        key="co_cvc",
                        placeholder="123",
                        max_chars=4,
                        type="password",
                        disabled=sold,
                    )

                qty = (
                    0
                    if sold
                    else (st.session_state.get(f"co_qty_{p['id']}") or 1)
                )

                total = p["price"] * qty

                html(
                    '<div class="ah-totals ah-totals--full">'
                    "<div>"
                    f'<span>{escape(p["name"])} × {qty}</span>'
                    f"<span>{money(total)}</span>"
                    "</div>"
                    "<div>"
                    "<span>Service Fee</span>"
                    "<span>$0.00</span>"
                    "</div>"
                    '<div class="ah-totals-sum">'
                    "<span>Total</span>"
                    f"<span>{money(total)}</span>"
                    "</div></div>"
                    '<div class="ah-co-window">'
                    f'{solid("clock", 14, "#6B7280")}'
                    "<span>Pickup "
                    f'{window_long(p["pickup_start"], p["pickup_end"])} '
                    f'at {escape(p["hall"])}'
                    "</span></div>"
                )

                pay = st.button(
                    (
                        f"Pay {money(total)} & Reserve"
                        if not sold
                        else "Not Available"
                    ),
                    key="co_submit",
                    type="primary",
                    width="stretch",
                    disabled=sold,
                )

                if pay:
                    card, error = validate_card(
                        st.session_state.co_name,
                        st.session_state.co_number,
                        st.session_state.co_exp,
                        st.session_state.co_cvc,
                    )

                    order_id = None

                    if card:
                        note = st.session_state.get(
                            f"co_note_{p['id']}",
                            "",
                        )

                        order_id, error = repo.place_order(
                            user,
                            p["id"],
                            qty,
                            note,
                            card,
                        )

                    if order_id:
                        for k in ("co_number", "co_exp", "co_cvc"):
                            st.session_state.pop(k, None)

                        go(
                            "order_confirmation",
                            current_order=order_id,
                        )

                    st.error(error)

                html(
                    '<div class="ah-co-secure">'
                    f'{icon("check", 13, "#16A34A", 3)}'
                    "<span>"
                    "Only the card brand and last 4 digits are saved "
                    "with your order."
                    "</span></div>"
                )

    render_footer(top_gap=72)