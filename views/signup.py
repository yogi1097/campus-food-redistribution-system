"""Signup view."""
import re

import streamlit as st

from components.footer import render_footer
from components.navbar import render_auth_header
from utils.auth import landing_page, register
from utils.session import remember_login
from utils.state import go


EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _validate(
    first_name,
    last_name,
    student_id,
    email,
    password,
    confirm,
):
    if not (
        first_name.strip()
        and last_name.strip()
        and student_id.strip()
        and email.strip()
        and password
        and confirm
    ):
        return "Fill in every field to create your account."

    if not re.fullmatch(r"[0-9]{1,20}", student_id.strip()):
        return "Enter a Student ID using 1–20 digits."

    if not EMAIL_RE.fullmatch(email.strip()):
        return "Enter a valid email address."

    name = f"{first_name.strip()} {last_name.strip()}"

    if len(name) > 120:
        return "Your first and last name must total 120 characters or fewer."

    if len(password) < 8:
        return "Use a password with at least 8 characters."

    if password != confirm:
        return "Passwords don't match. Re-enter them and try again."

    return None


def render() -> None:
    render_auth_header()

    with st.container(key="signup_card"):
        st.markdown(
            '<div class="ah-title">Create your account</div>'
            '<div class="ah-sub">'
            "Sign up to get started with After Hours Food Service."
            "</div>",
            unsafe_allow_html=True,
        )

        with st.form("signup_form", clear_on_submit=False):
            first_name = st.text_input(
                "First name",
                placeholder="Enter your first name",
                key="signup_first_name",
                max_chars=60,
            )

            last_name = st.text_input(
                "Last name",
                placeholder="Enter your last name",
                key="signup_last_name",
                max_chars=60,
            )

            student_id = st.text_input(
                "Student ID",
                placeholder="Enter your Student ID",
                key="signup_student_id",
                max_chars=20,
            )

            email = st.text_input(
                "Email address",
                placeholder="you@example.com",
                key="signup_email",
                max_chars=255,
            )

            password = st.text_input(
                "Password",
                type="password",
                key="signup_password",
            )

            confirm = st.text_input(
                "Confirm password",
                type="password",
                key="signup_confirm",
            )

            submitted = st.form_submit_button(
                "Create account",
                type="primary",
                use_container_width=True,
            )

        if submitted:
            error = _validate(
                first_name,
                last_name,
                student_id,
                email,
                password,
                confirm,
            )

            user = None

            if not error:
                name = f"{first_name.strip()} {last_name.strip()}"

                user, error = register(
                    name,
                    email,
                    password,
                    student_id=student_id.strip(),
                )

            if user:
                st.session_state.user = user
                remember_login(user)
                go(landing_page(user["role"]))
            else:
                st.error(error)

        st.markdown(
            '<div class="ah-switch">Already have an account?</div>',
            unsafe_allow_html=True,
        )

        if st.button(
            "Sign in",
            key="signin_btn",
            use_container_width=True,
        ):
            go("login")

    st.markdown(
        '<div class="ah-terms ah-terms-signup">'
        "By creating an account, you agree to our Terms of Service "
        "and Privacy Policy.</div>",
        unsafe_allow_html=True,
    )

    render_footer(top_gap=0)