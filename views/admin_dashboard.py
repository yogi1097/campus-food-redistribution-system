"""Administrator dashboard: surplus distribution, claims and waste-reduction analytics."""
import csv
import io
from datetime import date
from html import escape

import altair as alt
import pandas as pd
import streamlit as st

from components.html import html
from components.footer import render_footer
from components.icons import solid
from components.navbar import render_admin_navbar
from db import repo
from utils.state import sticky_selectbox
from utils.fmt import day_label


RANGES = {
    "Today": 1,
    "Last 7 Days": 7,
    "Last 30 Days": 30,
}

SERIES = [
    ("Posted", "posted", "#B00000"),
    ("Claimed", "claimed", "#FB923C"),
    ("Collected", "collected", "#22C55E"),
]


def _dashboard_border():
    st.markdown(
        """
        <style>
        div.st-key-dash_main {
            width: calc(100% - 48px) !important;
            margin: 24px auto !important;
            padding: 28px !important;
            border: 2px solid #8B1616 !important;
            border-radius: 18px !important;
            box-sizing: border-box !important;
            min-width: 0;
        }

        @media (max-width: 768px) {
            div.st-key-dash_main {
                width: calc(100% - 24px) !important;
                padding: 16px !important;
            }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def _delta_chip(value, suffix="%") -> str:
    if value is None:
        return '<span class="ah-delta ah-delta--flat">new</span>'

    tone = "up" if value >= 0 else "down"

    return (
        f'<span class="ah-delta ah-delta--{tone}">'
        f"{value:+.1f}{suffix}</span>"
    ).replace(".0" + suffix, suffix)


def _kpi(
    glyph: str,
    tone: str,
    delta: str,
    label: str,
    value: str,
    sub: str,
) -> str:
    return (
        '<div class="ah-kpi">'
        '<div class="ah-kpi-top">'
        f'<span class="ah-kpi-ic ah-kpi-ic--{tone}">{glyph}</span>'
        f"{delta}</div>"
        f'<div class="ah-kpi-label">{label}</div>'
        f'<div class="ah-kpi-value">{value}</div>'
        f'<div class="ah-kpi-sub">{sub}</div>'
        "</div>"
    )


def _chart(series: list[dict]) -> alt.Chart:
    days = len(series)
    rows = []

    for s in series:
        d = date.fromisoformat(s["date"])
        label = (
            d.strftime("%a")
            if days <= 7
            else f"{d.strftime('%b')} {d.day}"
        )

        for name, key, _ in SERIES:
            rows.append(
                {
                    "day": label,
                    "order": s["date"],
                    "series": name,
                    "servings": s[key],
                    "date": day_label(s["date"]),
                }
            )

    df = pd.DataFrame(
        rows,
        columns=["day", "order", "series", "servings", "date"],
    )
    sort = list(dict.fromkeys(df.sort_values("order")["day"]))

    return (
        alt.Chart(df)
        .mark_bar(
            cornerRadiusTopLeft=3,
            cornerRadiusTopRight=3,
            stroke="#FFFFFF",
            strokeWidth=2,
        )
        .encode(
            x=alt.X(
                "day:N",
                sort=sort,
                title=None,
                axis=alt.Axis(
                    labelAngle=-45 if days > 7 else 0,
                    labelOverlap="greedy",
                    labelColor="#374151",
                    labelFontSize=10 if days > 7 else 12,
                    domainColor="#111827",
                    ticks=False,
                    labelPadding=6,
                    labelFont="Inter",
                ),
            ),
            xOffset=alt.XOffset(
                "series:N",
                sort=[s[0] for s in SERIES],
            ),
            y=alt.Y(
                "servings:Q",
                title=None,
                axis=alt.Axis(
                    gridColor="#F0F1F3",
                    domain=False,
                    ticks=False,
                    labelColor="#374151",
                    labelFontSize=12,
                    tickCount=6,
                    labelPadding=10,
                    labelFont="Inter",
                ),
            ),
            color=alt.Color(
                "series:N",
                sort=[s[0] for s in SERIES],
                legend=None,
                scale=alt.Scale(
                    domain=[s[0] for s in SERIES],
                    range=[s[2] for s in SERIES],
                ),
            ),
            tooltip=[
                alt.Tooltip("date:N", title="Date"),
                alt.Tooltip("series:N", title="Measure"),
                alt.Tooltip("servings:Q", title="Servings"),
            ],
        )
        .properties(height=360)
        .configure_view(stroke=None)
        .configure(background="#FFFFFF")
    )


def _hall_card(name: str, h: dict) -> str:
    glyph = (
        solid("utensils", 18, "#B00000")
        if name == "Dine & Connect"
        else solid("building", 18, "#B00000")
    )
    rate = h["claim_rate"]

    return (
        '<div class="ah-hall">'
        '<div class="ah-hall-top">'
        f'<span class="ah-hall-ic">{glyph}</span>'
        f"<b>{escape(name)}</b>"
        '<span class="ah-hall-on">Active</span>'
        "</div>"
        '<div class="ah-hall-nums">'
        f'<div><span>Posted</span><b>{h["posted"]}</b></div>'
        f'<div><span>Claimed</span><b>{h["claimed"]}</b></div>'
        f'<div><span>Pickups</span><b>{h["collected"]}</b></div>'
        "</div>"
        '<div class="ah-bar">'
        f'<i style="width:{min(rate, 100):.0f}%"></i>'
        "</div>"
        '<div class="ah-hall-rate">'
        f"<span>Claim Rate</span><b>{rate:.0f}%</b>"
        "</div></div>"
    )


def _report_csv(
    a: dict,
    range_label: str,
    hall_label: str,
) -> bytes:
    buf = io.StringIO()
    w = csv.writer(buf)

    w.writerow(
        [
            "After Hours Food Service report",
            range_label,
            hall_label,
            f"{a['start'].isoformat()} to {a['end'].isoformat()}",
        ]
    )

    c = a["current"]

    w.writerow([])
    w.writerow(["Servings posted", c["posted"]])
    w.writerow(["Servings claimed", c["claimed"]])
    w.writerow(["Servings collected", c["collected"]])
    w.writerow(["No-show rate %", f"{c['no_show_rate']:.1f}"])
    w.writerow(["Estimated food diverted (lbs)", a["lbs_saved"]])

    w.writerow([])
    w.writerow(
        [
            "Date",
            "Dining hall",
            "Food item",
            "Posted",
            "Claimed",
            "Picked up",
        ]
    )

    for r in a["table"]:
        w.writerow(
            [
                r["service_date"],
                r["hall"],
                r["name"],
                r["posted"],
                r["claimed"],
                r["picked_up"],
            ]
        )

    return buf.getvalue().encode("utf-8")


def render() -> None:
    st.session_state.setdefault("dash_range", "Last 7 Days")
    st.session_state.setdefault("dash_hall", "All Dining Halls")

    days = RANGES[st.session_state.dash_range]
    hall = (
        None
        if st.session_state.dash_hall == "All Dining Halls"
        else st.session_state.dash_hall
    )

    a = repo.analytics(days, hall)
    alerts = len(repo.needs_attention(repo.tonight_orders()))

    render_admin_navbar(alerts=alerts)
    _dashboard_border()

    with st.container(key="dash_main", gap=None):
        with st.container(
            key="dash_titlebar",
            horizontal=True,
            vertical_alignment="top",
            gap=None,
        ):
            html(
                '<div>'
                '<div class="ah-h1 ah-h1--xl">'
                "Administrator Dashboard"
                "</div>"
                '<div class="ah-lead ah-lead--sm">'
                "Monitor surplus food distribution, student orders, "
                "and waste reduction."
                "</div></div>"
            )

            st.download_button(
                "Download Report",
                data=_report_csv(
                    a,
                    st.session_state.dash_range,
                    st.session_state.dash_hall,
                ),
                file_name=(
                    f"after-hours-report-{a['end'].isoformat()}.csv"
                ),
                mime="text/csv",
                key="dash_download",
                type="primary",
                icon=":material/download:",
                on_click="ignore",
            )

        with st.container(
            key="dash_filters",
            horizontal=True,
            gap="small",
        ):
            sticky_selectbox(
                "Date range",
                list(RANGES),
                "dash_range",
                label_visibility="collapsed",
                format_func=lambda r: f"Date Range: {r}",
                icon=":material/calendar_today:",
            )

            sticky_selectbox(
                "Dining hall",
                ["All Dining Halls", *repo.HALLS],
                "dash_hall",
                label_visibility="collapsed",
                format_func=lambda h: f"Dining Hall: {h}",
                icon=":material/apartment:",
            )

        c, d = a["current"], a["delta"]

        html(
            '<div class="ah-kpi-row">'
            + _kpi(
                solid("box", 20, "#B00000"),
                "red",
                _delta_chip(d["posted"]),
                "Food Posted",
                f"{c['posted']} Servings",
                "Surplus food available",
            )
            + _kpi(
                solid("hand", 20, "#EA580C"),
                "orange",
                _delta_chip(d["claimed"]),
                "Food Claimed",
                f"{c['claimed']} Servings",
                "Reserved by students",
            )
            + _kpi(
                solid("check_circle", 20, "#16A34A"),
                "green",
                _delta_chip(d["collected"]),
                "Completed Pickups",
                f"{c['collected']} Servings",
                "Successfully collected",
            )
            + _kpi(
                solid("user_off", 20, "#4B5563"),
                "gray",
                _delta_chip(d["no_show_rate"]),
                "No-Show Rate",
                f"{c['no_show_rate']:.1f}%",
                "Uncollected student orders",
            )
            + "</div>"
        )

        left, right = st.columns([1000, 482], gap="medium")

        with left:
            with st.container(key="dash_chart", gap=None):
                legend = "".join(
                    f'<span><i style="background:{col}"></i>'
                    f"{name}</span>"
                    for name, _, col in SERIES
                )

                html(
                    '<div class="ah-chart-head">'
                    "<b>Food Redistribution Overview</b>"
                    f'<div class="ah-legend">{legend}</div>'
                    "</div>"
                )

                st.altair_chart(
                    _chart(a["series"]),
                    width="stretch",
                    theme=None,
                )

        with right:
            html(
                '<div class="ah-hall-h">'
                "Dining Hall Performance"
                "</div>"
                + "".join(
                    _hall_card(n, h)
                    for n, h in a["halls"].items()
                )
            )

        show_all = st.session_state.get("dash_all", False)
        rows = a["table"] if show_all else a["table"][:4]

        body = "".join(
            '<div class="ah-at-row">'
            f'<span>{day_label(r["service_date"])}</span>'
            f'<b>{escape(r["hall"])}</b>'
            f'<span>{escape(r["name"])}</span>'
            f'<b class="ah-c">{r["posted"]}</b>'
            f'<b class="ah-c ah-orange">{r["claimed"]}</b>'
            f'<b class="ah-c ah-green">{r["picked_up"]}</b>'
            "</div>"
            for r in rows
        )

        if not body:
            body = (
                '<div class="ah-empty">'
                "No surplus food was posted in this period."
                "</div>"
            )

        with st.container(key="dash_table", gap=None):
            with st.container(
                key="dash_table_head",
                horizontal=True,
                vertical_alignment="center",
                gap=None,
            ):
                html(
                    '<b class="ah-at-title">'
                    "Surplus Activity Table"
                    "</b>"
                )

                if len(a["table"]) > 4:
                    if st.button(
                        (
                            "Show Recent Only"
                            if show_all
                            else "View All Records"
                        ),
                        key="dash_all_btn",
                        type="tertiary",
                    ):
                        st.session_state.dash_all = not show_all
                        st.rerun()

            html(
                '<div class="ah-at-row ah-at-row--head">'
                "<span>DATE</span>"
                "<span>DINING HALL</span>"
                "<span>FOOD ITEM</span>"
                '<span class="ah-c">POSTED</span>'
                '<span class="ah-c">CLAIMED</span>'
                '<span class="ah-c">PICKED UP</span>'
                "</div>"
                f'<div class="ah-at-body">{body}</div>'
            )

        pop = a["popular"]

        pop_txt = (
            f"{escape(pop['name'])} "
            f"({pop['rate']:.0f}% claim rate)"
            if pop
            else "Not enough data yet"
        )

        span = (
            "today"
            if days == 1
            else f"in the last {days} days"
        )

        collect = (
            f"Avg collection time: {a['avg_collect_min']} minutes"
            if a["avg_collect_min"] is not None
            else "No completed pickups yet"
        )

        html(
            '<div class="ah-ins-row">'
            '<div class="ah-ins">'
            '<span class="ah-ins-ic ah-ins-ic--red">'
            f'{solid("flame", 20, "#DC2626")}'
            "</span>"
            "<div><b>Most Popular Food</b>"
            f"<span>{pop_txt}</span></div>"
            "</div>"
            '<div class="ah-ins">'
            '<span class="ah-ins-ic ah-ins-ic--green">'
            f'{solid("leaf", 20, "#16A34A")}'
            "</span>"
            "<div><b>Food Waste Reduction</b>"
            f"<span>Estimated {a['lbs_saved']} lbs saved {span}</span>"
            "</div></div>"
            '<div class="ah-ins">'
            '<span class="ah-ins-ic ah-ins-ic--blue">'
            f'{solid("bolt", 20, "#2563EB")}'
            "</span>"
            "<div><b>Pickup Performance</b>"
            f"<span>{collect}</span></div>"
            "</div></div>"
        )

    render_footer(top_gap=72)