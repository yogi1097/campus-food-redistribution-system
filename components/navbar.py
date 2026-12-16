import streamlit as st
from db import repo

from components.html import html

from utils.images import img_data_uri, slugify
from utils.state import go, logout

_BELL = (
    '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#4B5563" stroke-width="1.8" '
    'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    '<path d="M18 8a6 6 0 0 0-12 0c0 7-3 9-3 9h18s-3-2-3-9"/><path d="M13.7 21a2 2 0 0 1-3.4 0"/></svg>'
)


def render_auth_header() -> None:
    """Simple top bar used on the Sign in / Create account screens."""
    st.markdown(
        '<div class="ah-authbar">'
        '<span class="ah-authbar-brand">After Hours Food Service</span>'
        '<span class="ah-authbar-org">CMU Dining Services</span>'
        "</div>",
        unsafe_allow_html=True,
    )


def _avatar_html(name: str) -> str:
    uri = img_data_uri("avatars", slugify(name))
    if uri:
        return f'<span class="ah-avatar"><img src="{uri}" alt="{name}"></span>'
    initials = "".join(part[0] for part in name.split()[:2]).upper() or "?"
    return f'<span class="ah-avatar ah-avatar--initials">{initials}</span>'


def render_student_navbar(active: str = "home") -> None:
    """Top bar for students. active: 'home' | 'orders'."""
    user = st.session_state.get("user") or {}
    name = user.get("name", "Student")
    student_id = user.get("student_id")
    subtitle = f"Student ID: {student_id}" if student_id else "Student"
    ready_dot = '<i class="ah-bell-dot"></i>' if repo.student_has_ready_order(user) else ""

    with st.container(key="navbar"):
        st.markdown(
            '<div class="ah-nav-brand"><span class="ah-logo ah-logo--lg">C</span>'
            '<span class="ah-nav-title">After Hours Food Service</span></div>',
            unsafe_allow_html=True,
        )
        if st.button("Home", key="nav_home", type="primary" if active == "home" else "secondary"):
            go("student_home")
        if st.button("My Orders", key="nav_orders", type="primary" if active == "orders" else "secondary"):
            go("my_orders")
        st.markdown(
            '<div class="ah-nav-tools">'
            '<span class="ah-nav-div"></span>'
            f"{_avatar_html(name)}"
            f'<span class="ah-nav-who"><span class="ah-nav-name">{name}</span>'
            f'<span class="ah-nav-sub">{subtitle}</span></span></div>',
            unsafe_allow_html=True,
        )
        if st.button("Logout", key="nav_logout", help="Log out"):
            logout()


def _bell_badge(count: int) -> str:
    badge = f'<i class="ah-bell-count">{count}</i>' if count else ""
    return f'<span class="ah-bell ah-bell--lg">{_BELL}{badge}</span>'


def _avatar_lg(name: str) -> str:
    return _avatar_html(name).replace('class="ah-avatar', 'class="ah-avatar ah-avatar--lg', 1)


STAFF_LINKS = [("Dashboard", "staff_dashboard"), ("Manage Menu", "manage_menu")]


def render_staff_navbar(active: str, alerts: int = 0) -> None:
    """Top bar for dining staff. active: one of the STAFF_LINKS page keys."""
    user = st.session_state.get("user") or {}
    name = user.get("name", "Staff")
    with st.container(key="staffnav", horizontal=True, vertical_alignment="center", gap=None):
        html(
            '<div class="ah-nav-brand"><span class="ah-logo ah-logo--xl">C</span>'
            '<span class="ah-wordmark"><b>AFTER HOURS</b><small>FOOD SERVICE</small></span></div>'
        )
        for label, page in STAFF_LINKS:
            if st.button(label, key=f"snav_{page}", type="primary" if page == active else "secondary"):
                go(page)
        html(
            '<div class="ah-nav-tools">'
            '<span class="ah-nav-div"></span>'
            f'<span class="ah-nav-who ah-nav-who--right"><span class="ah-nav-name">{name}</span>'
            '<span class="ah-nav-sub">Dining Staff</span></span>'
            f"{_avatar_lg(name)}</div>"
        )
        if st.button("Logout", key="nav_logout", help="Log out"):
            logout()


def render_admin_navbar(alerts: int = 0) -> None:
    user = st.session_state.get("user") or {}
    name = user.get("name", "Administrator")
    first, _, last = name.partition(" ")
    display = f"{last}, {first}" if last else first
    with st.container(key="adminnav", horizontal=True, vertical_alignment="center", gap=None):
        html(
            '<div class="ah-nav-brand"><span class="ah-logo ah-logo--xl">C</span>'
            '<span class="ah-nav-title">After Hours Food Service</span></div>'
        )
        st.button("Dashboard", key="anav_dashboard", type="primary")
        html(
            '<div class="ah-nav-tools">'
            '<span class="ah-nav-div"></span>'
            f'<span class="ah-nav-who"><span class="ah-nav-name">{display}</span>'
            '<span class="ah-nav-sub">Administrator</span></span>'
            f'<span class="ah-nav-gap"></span>{_avatar_lg(name)}</div>'
        )
        if st.button("Logout", key="nav_logout", help="Log out"):
            logout()