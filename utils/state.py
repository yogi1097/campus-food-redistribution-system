"""Session-state utilities."""
import streamlit as st


def init_state() -> None:
    st.session_state.setdefault("page", "login")
    st.session_state.setdefault("user", None)
    st.session_state.setdefault("hall_filter", "All Locations")
    st.session_state.setdefault("selected_item", None)     # posting id being ordered
    st.session_state.setdefault("current_order", None)     # order id shown on the confirmation page
    st.session_state.setdefault("staff_selected", None)    # order id open in the staff details panel
    st.session_state.setdefault("staff_flash", None)       # success banner text on the staff orders page


def go(page: str, **values) -> None:
    """Switch to another screen, optionally setting session values first."""
    for key, value in values.items():
        st.session_state[key] = value
    st.session_state.page = page
    st.rerun()


def logout() -> None:
    """Forget everything from this session (filters, selections, station) before the next sign-in,
    revoke the saved login and remove the browser cookie."""
    from utils.session import clear_cookie_script, forget_login

    forget_login()
    for key in list(st.session_state.keys()):
        del st.session_state[key]
    init_state()
    st.session_state.restore_checked = True      # don't sign back in from the old cookie
    st.session_state.cookie_js = clear_cookie_script()
    go("login")


def sticky_selectbox(label: str, options: list, store_key: str, **kwargs):
    """A selectbox whose choice survives page switches (Streamlit drops widget state for
    widgets that aren't drawn, so the value lives in a separate, non-widget session key)."""
    widget_key = f"_w_{store_key}"
    current = st.session_state.get(store_key, options[0])

    def _keep():
        st.session_state[store_key] = st.session_state[widget_key]

    return st.selectbox(label, options, index=options.index(current) if current in options else 0,
                        key=widget_key, on_change=_keep, **kwargs)
