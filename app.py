"""CMU After Hours Food Service - entry point.

Run with:  streamlit run app.py
"""
import importlib

import streamlit as st

st.set_page_config(
    page_title="After Hours Food Service",
    page_icon="🍽️",
    layout="wide",
    initial_sidebar_state="collapsed",
)

import pymysql  # noqa: E402

from db.connection import DatabaseConfigError  # noqa: E402
from db.repo import expire_overdue_orders
from db.seed import ensure_database  # noqa: E402
from styles.loader import load_css  # noqa: E402
from utils.auth import landing_page, public_user  # noqa: E402
from utils.session import flush_cookie, restore_login, sync_url  # noqa: E402
from utils.state import go, init_state  # noqa: E402

load_css()
init_state()
try:
    ensure_database()
    expire_overdue_orders()
except DatabaseConfigError as err:
    st.error(str(err))
    st.stop()
except pymysql.err.OperationalError as err:
    code = err.args[0] if err.args else ""
    hint = {1045: "MySQL rejected the user name or password in .streamlit/secrets.toml.",
            2003: "Can't reach MySQL. Check that the MySQL80 service is running and the host/port are right.",
            1049: "The database in .streamlit/secrets.toml doesn't exist. Run db/mysql_setup.sql first."}
    st.error(f"Database connection failed. {hint.get(code, '')} (MySQL error {code}: {err.args[-1]})")
    st.stop()
restore_login(public_user)   # a browser reload starts a new session: sign back in from the cookie
flush_cookie()
sync_url()

# page key -> (module inside /views exposing render(), roles allowed; None = signed-out pages)
PAGES = {
    "login": ("views.login", None),
    "signup": ("views.signup", None),
    "student_home": ("views.student_home", {"student"}),
    "item_detail": ("views.item_detail", {"student"}),
    "order_confirmation": ("views.order_confirmation", {"student"}),
    "my_orders": ("views.my_orders", {"student"}),
    "manage_menu": ("views.manage_menu", {"staff"}),
    "staff_dashboard": ("views.staff_dashboard", {"staff"}),
    "admin_dashboard": ("views.admin_dashboard", {"admin"}),
}

user = st.session_state.user
module, roles = PAGES.get(st.session_state.page, PAGES["login"])
if roles is None and user:
    go(landing_page(user["role"]))          # already signed in
elif roles is not None and not user:
    go("login")
elif roles is not None and user["role"] not in roles:
    go(landing_page(user["role"]))          # wrong role for this screen

importlib.import_module(module).render()
