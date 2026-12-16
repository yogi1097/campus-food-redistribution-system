import re
"""Email + password authentication against the users table.

Demo accounts (created by db/seed.py):
    alex@cmich.edu    / student123  -> student
    jordan@cmich.edu  / staff123    -> dining staff
    nia@cmich.edu     / admin123    -> administrator
"""
from db import repo
from utils.passwords import hash_password, verify_password

LANDING_PAGE = {
    "student": "student_home",
    "staff": "staff_dashboard",
    "admin": "admin_dashboard",
}

_PUBLIC_FIELDS = ("id", "email", "name", "role", "student_id", "class_year", "station",
                  "notify_status", "notify_ready")


def public_user(user: dict) -> dict:
    return {k: user.get(k) for k in _PUBLIC_FIELDS}


def authenticate(email: str, password: str):
    user = repo.get_user_by_email(email or "")
    if user and verify_password(password, user["password_hash"]):
        return public_user(user)
    return None


def refresh(user: dict):
    fresh = repo.get_user(user["id"])
    return public_user(fresh) if fresh else None


def landing_page(role: str) -> str:
    return LANDING_PAGE.get(role, "login")


def register(
    name: str,
    email: str,
    password: str,
    student_id: str = "",
):
    """Create a student account with a Student ID."""
    student_id = student_id.strip()

    if not re.fullmatch(r"[0-9]{1,20}", student_id):
        return None, "Enter a Student ID using 1–20 digits."

    if repo.get_user_by_email(email):
        return None, "An account with this email already exists. Sign in instead."

    repo.create_user(
        email,
        name,
        hash_password(password),
        role="student",
        student_id=student_id,
    )

    return authenticate(email, password), None
