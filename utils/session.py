"""Keep people signed in, and on the same page, across browser reloads.

Streamlit's session_state lives in server memory for one browser connection, and a reload opens a
new connection with an empty session. So:
* login  -> a random token goes in the "ah_session" cookie; the sessions table stores only its hash;
* reload -> the cookie is read (st.context.cookies) and the user is restored from the database;
* the current page (plus the item/order being viewed) is mirrored in the URL query string.
"""
import json

import streamlit as st

from db import repo

COOKIE = "ah_session"
_MAX_AGE = repo.SESSION_DAYS * 24 * 60 * 60

# URL query key -> session_state key, restored as integers.
_URL_IDS = {"item": "selected_item", "order": "current_order"}
_PAGE_IDS = {"item_detail": "item", "order_confirmation": "order"}


def _cookie_script(value: str, max_age: int) -> str:
    return (f"<script>document.cookie = {json.dumps(f'{COOKIE}={value}')} + "
            f"'; path=/; max-age={max_age}; SameSite=Strict';</script>")


def clear_cookie_script() -> str:
    return _cookie_script("", 0)


def remember_login(user: dict) -> None:
    """Call right after a successful sign-in or sign-up."""
    token = repo.create_session(user["id"])
    st.session_state.session_token = token
    st.session_state.cookie_js = _cookie_script(token, _MAX_AGE)


def forget_login() -> None:
    """Call on logout, before session_state is cleared."""
    token = st.session_state.get("session_token") or st.context.cookies.get(COOKIE)
    if isinstance(token, str) and token:
        repo.delete_session(token)


def restore_login(public_user) -> None:
    """Once per browser connection: sign the user back in from the cookie and reopen the URL's page."""
    ss = st.session_state
    if ss.get("restore_checked"):
        return
    ss.restore_checked = True
    token = st.context.cookies.get(COOKIE)
    if ss.user or not isinstance(token, str) or not token:
        return
    user = repo.user_for_session(token)
    if not user:
        ss.cookie_js = _cookie_script("", 0)          # stale or revoked: drop the cookie
        return
    ss.user = public_user(user)
    ss.session_token = token
    params = st.query_params
    if params.get("page"):
        ss.page = params["page"]                      # app.py's role check still applies
    for url_key, state_key in _URL_IDS.items():
        value = params.get(url_key, "")
        if value.isdigit():
            ss[state_key] = int(value)


def flush_cookie() -> None:
    """Send any pending cookie change to the browser (runs at the top of every script run)."""
    script = st.session_state.pop("cookie_js", None)
    if script:
        with st.container(key="cookie_sync", height=1, gap=None):
            st.html(script, unsafe_allow_javascript=True)


def sync_url() -> None:
    """Mirror the current page in the address bar so a reload returns to it."""
    ss = st.session_state
    wanted = {"page": ss.page}
    id_key = _PAGE_IDS.get(ss.page)
    if id_key and ss.get(_URL_IDS[id_key]):
        wanted[id_key] = str(ss[_URL_IDS[id_key]])
    if st.query_params.to_dict() != wanted:
        st.query_params.from_dict(wanted)
