"""Display formatting helpers (times, dates, money)."""
from datetime import date, datetime


def _hm(hhmm: str):
    h, m = (int(x) for x in hhmm.split(":"))
    return h, m


def clock(hhmm: str, with_suffix: bool = True) -> str:
    """'20:15' -> '8:15 PM'."""
    h, m = _hm(hhmm)
    suffix = "AM" if h < 12 else "PM"
    h12 = h % 12 or 12
    return f"{h12}:{m:02d} {suffix}" if with_suffix else f"{h12}:{m:02d}"


def window_short(start: str, end: str) -> str:
    """Card style: '8:00 – 9:00 PM' (one suffix when both are AM or both PM)."""
    same = (_hm(start)[0] < 12) == (_hm(end)[0] < 12)
    if same:
        return f"{clock(start, False)} – {clock(end)}"
    return f"{clock(start)} – {clock(end)}"


def window_long(start: str, end: str) -> str:
    """Detail style: '8:00 PM – 9:00 PM'."""
    return f"{clock(start)} – {clock(end)}"


def ts(value: str) -> datetime:
    return datetime.strptime(value, "%Y-%m-%d %H:%M:%S")


def time_of(value) -> str:
    """'2026-11-23 20:12:00' -> '8:12 PM'."""
    if not value:
        return "--:--"
    t = ts(value) if isinstance(value, str) else value
    return t.strftime("%I:%M %p").lstrip("0")


def day_label(value: str) -> str:
    """'2026-11-23' -> 'Nov 23, 2026'."""
    d = date.fromisoformat(value)
    return f"{d.strftime('%b')} {d.day}, {d.year}"


def when_label(value: str) -> str:
    """Today -> 'Today, 8:13 PM', otherwise 'Nov 21, 2026, 8:13 PM'."""
    t = ts(value)
    if t.date() == date.today():
        return f"Today, {time_of(t)}"
    return f"{day_label(t.date().isoformat())}, {time_of(t)}"


def ago(value: str) -> str:
    """Relative time for the activity feed: 'JUST NOW', '2 MINS AGO', '3 HRS AGO'."""
    minutes = int((datetime.now() - ts(value)).total_seconds() // 60)
    if minutes < 1:
        return "JUST NOW"
    if minutes < 60:
        return f"{minutes} MIN{'S' if minutes != 1 else ''} AGO"
    hours = minutes // 60
    if hours < 24:
        return f"{hours} HR{'S' if hours != 1 else ''} AGO"
    days = hours // 24
    return f"{days} DAY{'S' if days != 1 else ''} AGO"


def money(amount: float) -> str:
    return f"${amount:,.2f}"
