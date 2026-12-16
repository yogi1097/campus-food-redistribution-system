"""Login view."""
import streamlit as st

from components.footer import render_footer
from components.navbar import render_auth_header
from utils.auth import authenticate, landing_page
from utils.session import remember_login
from utils.state import go


def render() -> None:
    render_auth_header()

    with st.container(key="login_card"):
        st.markdown(
            '<div class="ah-title">Welcome back</div>'
            '<div class="ah-sub">Enter your details to sign in to your account.</div>',
            unsafe_allow_html=True,
        )

        with st.form("login_form", clear_on_submit=False):
            email = st.text_input("Email address", placeholder="you@example.com", key="login_email")
            password = st.text_input("Password", type="password", key="login_password")
            # Placeholder link for now; becomes a real reset flow later.
            st.markdown(
                '<div class="ah-forgot"><a href="#">Forgot password?</a></div>',
                unsafe_allow_html=True,
            )
            submitted = st.form_submit_button("Sign in", type="primary", use_container_width=True)

        if submitted:
            user = authenticate(email, password) if email and password else None
            if user:
                st.session_state.user = user
                remember_login(user)
                go(landing_page(user["role"]))
            else:
                st.error("Incorrect email or password. Check your details and try again.")

        st.markdown('<div class="ah-switch">Don\'t have an account?</div>', unsafe_allow_html=True)
        if st.button("Sign up", key="signup_btn", use_container_width=True):
            go("signup")

    st.markdown(
        '<div class="ah-terms">By signing in, you agree to our Terms of Service and Privacy Policy.</div>',
        unsafe_allow_html=True,
    )
    render_footer(top_gap=0)
