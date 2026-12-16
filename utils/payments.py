"""Dummy card payment. Nothing is charged and the full card number is never stored:
only the brand and last four digits are kept on the order."""
from datetime import date

TEST_CARD = "4242-4242-4242-4242"


def _luhn_ok(digits: str) -> bool:
    total = 0
    for i, ch in enumerate(reversed(digits)):
        d = int(ch)
        if i % 2 == 1:
            d *= 2
            if d > 9:
                d -= 9
        total += d
    return total % 10 == 0


def card_brand(digits: str) -> str:
    if digits.startswith("4"):
        return "Visa"
    if digits[:2] in {"51", "52", "53", "54", "55"} or digits[:1] == "2":
        return "Mastercard"
    if digits[:2] in {"34", "37"}:
        return "Amex"
    if digits.startswith("6"):
        return "Discover"
    return "Card"


def validate_card(name: str, number: str, expiry: str, cvc: str):
    """Returns ({'brand', 'last4'}, None) or (None, error message)."""
    digits = "".join(ch for ch in number if ch.isdigit())
    if not name.strip():
        return None, "Enter the name on the card."
    if not 13 <= len(digits) <= 19 or not _luhn_ok(digits):
        return None, f"Enter a valid card number. For this demo use {TEST_CARD}."
    exp = expiry.replace(" ", "")
    try:
        month, year = exp.split("/")
        month, year = int(month), 2000 + int(year[-2:])
        if not 1 <= month <= 12:
            raise ValueError
    except ValueError:
        return None, "Enter the expiry date as MM/YY."
    today = date.today()
    if (year, month) < (today.year, today.month):
        return None, "This card has expired. Use a card with a future expiry date."
    if not (cvc.isdigit() and len(cvc) in (3, 4)):
        return None, "Enter the 3 or 4 digit security code (CVC)."
    return {"brand": card_brand(digits), "last4": digits[-4:]}, None
