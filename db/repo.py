"""Data access + business rules. Every screen reads and writes through this module."""
import hashlib
import secrets
from datetime import date, datetime, timedelta

from db.connection import connect, transaction


HALLS = ["Dine & Connect", "The Eatery"]

ALLERGENS = [
    "Milk", "Eggs", "Wheat", "Soy", "Peanuts",
    "Tree Nuts", "Fish", "Shellfish", "Sesame",
]

MAX_QTY_PER_ORDER = 2
LOW_STOCK = 2
SERVING_LBS = 0.75
ACTIVE = ("preparing", "ready")
SESSION_DAYS = 7


def _now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _today() -> str:
    return date.today().isoformat()


def _rows(cursor) -> list[dict]:
    return [dict(r) for r in cursor.fetchall()]


def _row(cursor):
    result = cursor.fetchone()
    return dict(result) if result else None


def order_code(order_id: int) -> str:
    return f"AHF-{order_id}"


def parse_code(code: str):
    digits = "".join(
        ch for ch in (code or "") if ch.isdigit()
    )
    return int(digits) if digits else None


# ------------------------------------------------------------------
# Users
# ------------------------------------------------------------------

def get_user(user_id: int):
    with connect() as c:
        return _row(
            c.execute(
                "SELECT * FROM users WHERE id = %s",
                (user_id,),
            )
        )


def get_user_by_email(email: str):
    with connect() as c:
        return _row(
            c.execute(
                "SELECT * FROM users WHERE email = %s",
                (email.strip().lower(),),
            )
        )


def create_user(
    email: str,
    name: str,
    password_hash: str,
    role: str = "student",
    **extra,
) -> int:
    with connect() as c:
        cur = c.execute(
            "INSERT INTO users "
            "(email, name, role, student_id, class_year, station, "
            "password_hash, created_at) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",
            (
                email.strip().lower(),
                name.strip(),
                role,
                extra.get("student_id"),
                extra.get("class_year"),
                extra.get("station"),
                password_hash,
                _now(),
            ),
        )
        return cur.lastrowid


def set_notifications(
    user_id: int,
    status_updates: bool,
    ready_alert: bool,
) -> None:
    with connect() as c:
        c.execute(
            "UPDATE users "
            "SET notify_status = %s, notify_ready = %s "
            "WHERE id = %s",
            (
                int(status_updates),
                int(ready_alert),
                user_id,
            ),
        )


# ------------------------------------------------------------------
# Login sessions
# ------------------------------------------------------------------

def _token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def create_session(user_id: int) -> str:
    """Create a login token; store only its hash."""
    token = secrets.token_urlsafe(32)

    expires = (
        datetime.now() + timedelta(days=SESSION_DAYS)
    ).strftime("%Y-%m-%d %H:%M:%S")

    with connect() as c:
        c.execute(
            "DELETE FROM sessions WHERE expires_at < %s",
            (_now(),),
        )

        c.execute(
            "INSERT INTO sessions "
            "(token_hash, user_id, created_at, expires_at) "
            "VALUES (%s, %s, %s, %s)",
            (
                _token_hash(token),
                user_id,
                _now(),
                expires,
            ),
        )

    return token


def user_for_session(token: str):
    with connect() as c:
        return _row(
            c.execute(
                "SELECT u.* "
                "FROM sessions s "
                "JOIN users u ON u.id = s.user_id "
                "WHERE s.token_hash = %s AND s.expires_at > %s",
                (_token_hash(token), _now()),
            )
        )


def delete_session(token: str) -> None:
    with connect() as c:
        c.execute(
            "DELETE FROM sessions WHERE token_hash = %s",
            (_token_hash(token),),
        )


# ------------------------------------------------------------------
# Food postings
# ------------------------------------------------------------------

def availability(posting: dict) -> str:
    if posting["status"] != "open" or posting["remaining"] <= 0:
        return "sold"

    if posting["remaining"] <= LOW_STOCK:
        return "low"

    return "available"


def _decorate(posting: dict) -> dict:
    posting["allergen_list"] = [
        allergen
        for allergen in posting["allergens"].split(",")
        if allergen
    ]
    posting["availability"] = availability(posting)
    return posting


def tonight_postings(
    hall=None,
    include_closed: bool = False,
) -> list[dict]:
    sql = "SELECT * FROM postings WHERE service_date = %s"
    params = [_today()]

    if hall:
        sql += " AND hall = %s"
        params.append(hall)

    if not include_closed:
        sql += " AND status = 'open'"

    sql += " ORDER BY id"

    with connect() as c:
        return [
            _decorate(posting)
            for posting in _rows(c.execute(sql, params))
        ]


def get_posting(posting_id: int):
    with connect() as c:
        posting = _row(
            c.execute(
                "SELECT * FROM postings WHERE id = %s",
                (posting_id,),
            )
        )

    return _decorate(posting) if posting else None


def create_posting(
    *,
    hall,
    name,
    price,
    qty,
    pickup_start,
    pickup_end,
    allergens,
    image,
    user_id,
) -> int:
    with connect() as c:
        cur = c.execute(
            "INSERT INTO postings "
            "(service_date, hall, name, price, qty_posted, remaining, "
            "pickup_start, pickup_end, allergens, image, status, "
            "created_by, created_at) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, "
            "'open', %s, %s)",
            (
                _today(),
                hall,
                name.strip(),
                float(price),
                int(qty),
                int(qty),
                pickup_start,
                pickup_end,
                ",".join(allergens),
                image or None,
                user_id,
                _now(),
            ),
        )
        return cur.lastrowid


def adjust_quantity(posting_id: int, delta: int) -> bool:
    """Adjust quantities without letting remaining go below zero."""
    with transaction() as c:
        cur = c.execute(
            "UPDATE postings "
            "SET remaining = remaining + %s, "
            "qty_posted = qty_posted + %s "
            "WHERE id = %s AND remaining + %s >= 0",
            (delta, delta, posting_id, delta),
        )
        return cur.rowcount == 1


def set_posting_status(posting_id: int, status: str) -> None:
    with connect() as c:
        c.execute(
            "UPDATE postings SET status = %s WHERE id = %s",
            (status, posting_id),
        )


# ------------------------------------------------------------------
# Orders and activity
# ------------------------------------------------------------------

def _log(
    c,
    kind: str,
    order: dict,
    actor: str = "",
    detail: str = "",
) -> None:
    c.execute(
        "INSERT INTO activity "
        "(ts, kind, hall, order_id, actor, detail) "
        "VALUES (%s, %s, %s, %s, %s, %s)",
        (
            _now(),
            kind,
            order["hall"],
            order["id"],
            actor,
            detail,
        ),
    )


def place_order(
    user: dict,
    posting_id: int,
    qty: int,
    note: str,
    card: dict,
):
    """Claim inventory transactionally without overselling."""
    if not 1 <= qty <= MAX_QTY_PER_ORDER:
        return (
            None,
            f"You can reserve up to {MAX_QTY_PER_ORDER} servings per order.",
        )

    now = _now()

    with transaction() as c:
        posting = _row(
            c.execute(
                "SELECT * FROM postings WHERE id = %s FOR UPDATE",
                (posting_id,),
            )
        )

        if (
            not posting
            or posting["status"] != "open"
            or posting["service_date"] != _today()
        ):
            return None, "This item is no longer available tonight."

        duplicate = c.execute(
            "SELECT 1 FROM orders "
            "WHERE user_id = %s AND posting_id = %s "
            "AND status IN ('preparing', 'ready')",
            (user["id"], posting_id),
        ).fetchone()

        if duplicate:
            return (
                None,
                "You already have an active order for this item. "
                "Check My Orders.",
            )

        cur = c.execute(
            "UPDATE postings "
            "SET remaining = remaining - %s "
            "WHERE id = %s AND status = 'open' AND remaining >= %s",
            (qty, posting_id, qty),
        )

        if cur.rowcount == 0:
            left = posting["remaining"]

            if left <= 0:
                return (
                    None,
                    "Sorry, someone claimed the last serving just before you. "
                    "It's sold out.",
                )

            return (
                None,
                f"Only {left} serving{'s' if left != 1 else ''} left. "
                "Lower the quantity and try again.",
            )

        cur = c.execute(
            "INSERT INTO orders "
            "(user_id, student_name, posting_id, item_name, hall, "
            "service_date, pickup_start, pickup_end, qty, unit_price, "
            "total, note, status, placed_at, paid_at, card_brand, "
            "card_last4, txn_id) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, "
            "'preparing', %s, %s, %s, %s, %s)",
            (
                user["id"],
                user["name"],
                posting_id,
                posting["name"],
                posting["hall"],
                posting["service_date"],
                posting["pickup_start"],
                posting["pickup_end"],
                qty,
                posting["price"],
                round(posting["price"] * qty, 2),
                (note or "").strip() or None,
                now,
                now,
                card["brand"],
                card["last4"],
                f"TXN-{secrets.randbelow(900000) + 100000}",
            ),
        )

        order_id = cur.lastrowid

        _log(
            c,
            "placed",
            {"id": order_id, "hall": posting["hall"]},
            actor=user["name"],
        )

    return order_id, None


def get_order(order_id: int):
    with connect() as c:
        order = _row(
            c.execute(
                "SELECT o.*, p.image, p.allergens, "
                "u.student_id, u.class_year, u.email "
                "FROM orders o "
                "LEFT JOIN postings p ON p.id = o.posting_id "
                "LEFT JOIN users u ON u.id = o.user_id "
                "WHERE o.id = %s",
                (order_id,),
            )
        )

    if order:
        order["allergen_list"] = [
            allergen
            for allergen in (order.get("allergens") or "").split(",")
            if allergen
        ]

    return order


def expire_overdue_orders() -> int:
    """Expire missed pickup windows and retain the orders for history.

    Runs when called by app.py on an app run or refresh.
    Past-deadline food is not returned to available inventory.
    Row locks protect against concurrent pickup or cancellation.
    """
    now = _now()
    count = 0

    with transaction() as c:
        overdue = _rows(
            c.execute(
                "SELECT * FROM orders "
                "WHERE status IN ('preparing', 'ready') "
                "AND TIMESTAMP(service_date, pickup_end) < %s "
                "ORDER BY id FOR UPDATE",
                (now,),
            )
        )

        for order in overdue:
            c.execute(
                "UPDATE orders "
                "SET status = 'expired', closed_at = %s, issue = NULL "
                "WHERE id = %s",
                (now, order["id"]),
            )

            _log(
                c,
                "released",
                order,
                "System: pickup window expired",
            )

            count += 1

    return count


def split_student_orders(orders: list[dict]):
    """Separate today's active reservations from retained history."""
    today = _today()

    active = [
        order
        for order in orders
        if order["service_date"] == today
        and order["status"] in ACTIVE
    ]

    active_ids = {order["id"] for order in active}

    history = [
        order
        for order in orders
        if order["id"] not in active_ids
    ]

    return active, history


def student_has_ready_order(user: dict) -> bool:
    """Return whether the student has a current ready-for-pickup order."""
    if not user.get("id") or not user.get("notify_ready", True):
        return False

    with connect() as c:
        result = c.execute(
            "SELECT id FROM orders "
            "WHERE user_id = %s "
            "AND service_date = %s "
            "AND status = 'ready' "
            "AND TIMESTAMP(service_date, pickup_end) >= %s "
            "LIMIT 1",
            (user["id"], _today(), _now()),
        ).fetchone()

    return bool(result)


def orders_for_user(user_id: int) -> list[dict]:
    with connect() as c:
        return _rows(
            c.execute(
                "SELECT o.*, p.image "
                "FROM orders o "
                "LEFT JOIN postings p ON p.id = o.posting_id "
                "WHERE o.user_id = %s "
                "ORDER BY o.placed_at DESC, o.id DESC",
                (user_id,),
            )
        )


def tonight_orders(hall=None) -> list[dict]:
    sql = (
        "SELECT o.*, u.student_id, u.class_year "
        "FROM orders o "
        "LEFT JOIN users u ON u.id = o.user_id "
        "WHERE o.service_date = %s"
    )

    params = [_today()]

    if hall:
        sql += " AND o.hall = %s"
        params.append(hall)

    sql += " ORDER BY o.placed_at DESC, o.id DESC"

    with connect() as c:
        return _rows(c.execute(sql, params))


def pickup_deadline(order: dict) -> datetime:
    return datetime.strptime(
        f"{order['service_date']} {order['pickup_end']}",
        "%Y-%m-%d %H:%M",
    )


def minutes_overdue(order: dict) -> int:
    return int(
        (datetime.now() - pickup_deadline(order)).total_seconds() // 60
    )


def needs_attention(orders: list[dict]) -> list[dict]:
    """Find active orders with an issue or a missed pickup window."""
    result = []

    for order in orders:
        if order["status"] not in ACTIVE:
            continue

        if order.get("issue"):
            result.append({**order, "attention": "issue"})
        elif minutes_overdue(order) > 0:
            result.append({**order, "attention": "expired"})

    return result


def _transition(
    order_id: int,
    allowed: tuple,
    sets: str,
    kind: str,
    actor: str,
    params=(),
) -> bool:
    with transaction() as c:
        order = _row(
            c.execute(
                "SELECT * FROM orders WHERE id = %s FOR UPDATE",
                (order_id,),
            )
        )

        if not order or order["status"] not in allowed:
            return False

        c.execute(
            f"UPDATE orders SET {sets} WHERE id = %s",
            (*params, order_id),
        )

        _log(c, kind, order, actor)

    return True


def mark_ready(order_id: int, actor: str) -> bool:
    return _transition(
        order_id,
        ("preparing",),
        "status = 'ready', ready_at = %s",
        "ready",
        actor,
        (_now(),),
    )


def verify_pickup(order_id: int, actor: str) -> bool:
    now = _now()

    return _transition(
        order_id,
        ("ready",),
        "status = 'picked_up', picked_up_at = %s, "
        "closed_at = %s, issue = NULL",
        "picked_up",
        actor,
        (now, now),
    )


def release_order(order_id: int, actor: str) -> bool:
    """Manually release an active order and return its servings."""
    with transaction() as c:
        order = _row(
            c.execute(
                "SELECT * FROM orders WHERE id = %s FOR UPDATE",
                (order_id,),
            )
        )

        if not order or order["status"] not in ACTIVE:
            return False

        c.execute(
            "UPDATE orders SET status = 'expired', closed_at = %s "
            "WHERE id = %s",
            (_now(), order_id),
        )

        if order["posting_id"]:
            c.execute(
                "UPDATE postings SET remaining = remaining + %s "
                "WHERE id = %s",
                (order["qty"], order["posting_id"]),
            )

        _log(c, "released", order, actor)

    return True


def cancel_order(order_id: int, actor: str) -> bool:
    """Cancel an order without returning unavailable food to inventory."""
    return _transition(
        order_id,
        ACTIVE,
        "status = 'cancelled', closed_at = %s, issue = NULL",
        "cancelled",
        actor,
        (_now(),),
    )


def substitute_order(
    order_id: int,
    new_posting_id: int,
    actor: str,
):
    """Swap an active order to another open posting."""
    with transaction() as c:
        order = _row(
            c.execute(
                "SELECT * FROM orders WHERE id = %s FOR UPDATE",
                (order_id,),
            )
        )

        posting = _row(
            c.execute(
                "SELECT * FROM postings WHERE id = %s FOR UPDATE",
                (new_posting_id,),
            )
        )

        if not order or order["status"] not in ACTIVE:
            return "This order can no longer be changed."

        if not posting or posting["status"] != "open":
            return "That item is no longer available."

        cur = c.execute(
            "UPDATE postings SET remaining = remaining - %s "
            "WHERE id = %s AND remaining >= %s",
            (order["qty"], new_posting_id, order["qty"]),
        )

        if cur.rowcount == 0:
            return f"Not enough {posting['name']} left for this order."

        c.execute(
            "UPDATE orders "
            "SET posting_id = %s, item_name = %s, "
            "pickup_start = %s, pickup_end = %s, issue = NULL "
            "WHERE id = %s",
            (
                posting["id"],
                posting["name"],
                posting["pickup_start"],
                posting["pickup_end"],
                order_id,
            ),
        )

        _log(c, "modified", order, actor, detail=posting["name"])

    return None


def log_reminder(order_id: int, actor: str) -> None:
    order = get_order(order_id)

    if order:
        with connect() as c:
            _log(c, "reminder", order, actor)


def recent_activity(hall=None, limit: int = 3) -> list[dict]:
    sql = (
        "SELECT a.*, o.student_name "
        "FROM activity a "
        "LEFT JOIN orders o ON o.id = a.order_id"
    )

    params = []

    if hall:
        sql += " WHERE a.hall = %s"
        params.append(hall)

    sql += " ORDER BY a.ts DESC, a.id DESC LIMIT %s"
    params.append(limit)

    with connect() as c:
        return _rows(c.execute(sql, params))


# ------------------------------------------------------------------
# Analytics
# ------------------------------------------------------------------

def _period(start: date, end: date, hall) -> dict:
    hall_sql = " AND hall = %s" if hall else ""
    hall_params = [hall] if hall else []

    start_text = start.isoformat()
    end_text = end.isoformat()

    with connect() as c:
        posted = c.execute(
            "SELECT COALESCE(SUM(qty_posted), 0) "
            "FROM postings "
            f"WHERE service_date BETWEEN %s AND %s{hall_sql}",
            [start_text, end_text, *hall_params],
        ).fetchone()[0]

        result = c.execute(
            "SELECT "
            "COALESCE(SUM(CASE WHEN status != 'cancelled' THEN qty END), 0), "
            "COALESCE(SUM(CASE WHEN status = 'picked_up' THEN qty END), 0), "
            "COALESCE(SUM(CASE WHEN status = 'expired' THEN qty END), 0) "
            "FROM orders "
            f"WHERE service_date BETWEEN %s AND %s{hall_sql}",
            [start_text, end_text, *hall_params],
        ).fetchone()

    claimed, collected, no_show = result
    resolved = collected + no_show

    return {
        "posted": posted,
        "claimed": claimed,
        "collected": collected,
        "no_show_rate": (
            no_show / resolved * 100
            if resolved
            else 0.0
        ),
    }


def _pct_change(cur: float, prev: float):
    if not prev:
        return None

    return (cur - prev) / prev * 100


def analytics(days: int, hall=None) -> dict:
    end = date.today()
    start = end - timedelta(days=days - 1)

    prev_end = start - timedelta(days=1)
    prev_start = prev_end - timedelta(days=days - 1)

    cur = _period(start, end, hall)
    prev = _period(prev_start, prev_end, hall)

    hall_sql = " AND hall = %s" if hall else ""
    hall_params = [hall] if hall else []

    start_text = start.isoformat()
    end_text = end.isoformat()

    with connect() as c:
        posted_by_day = {
            row[0]: row[1]
            for row in c.execute(
                "SELECT service_date, SUM(qty_posted) "
                "FROM postings "
                f"WHERE service_date BETWEEN %s AND %s{hall_sql} "
                "GROUP BY service_date",
                [start_text, end_text, *hall_params],
            ).fetchall()
        }

        orders_by_day = {
            row[0]: (row[1], row[2])
            for row in c.execute(
                "SELECT service_date, "
                "SUM(CASE WHEN status != 'cancelled' THEN qty END), "
                "SUM(CASE WHEN status = 'picked_up' THEN qty END) "
                "FROM orders "
                f"WHERE service_date BETWEEN %s AND %s{hall_sql} "
                "GROUP BY service_date",
                [start_text, end_text, *hall_params],
            ).fetchall()
        }

        halls = {}

        for current_hall in ([hall] if hall else HALLS):
            posted = c.execute(
                "SELECT COALESCE(SUM(qty_posted), 0) "
                "FROM postings "
                "WHERE service_date BETWEEN %s AND %s AND hall = %s",
                (start_text, end_text, current_hall),
            ).fetchone()[0]

            claimed, collected = c.execute(
                "SELECT "
                "COALESCE(SUM(CASE WHEN status != 'cancelled' THEN qty END), 0), "
                "COALESCE(SUM(CASE WHEN status = 'picked_up' THEN qty END), 0) "
                "FROM orders "
                "WHERE service_date BETWEEN %s AND %s AND hall = %s",
                (start_text, end_text, current_hall),
            ).fetchone()

            halls[current_hall] = {
                "posted": posted,
                "claimed": claimed,
                "collected": collected,
                "claim_rate": (
                    claimed / posted * 100
                    if posted
                    else 0.0
                ),
            }

        posting_hall_sql = " AND p.hall = %s" if hall else ""

        table = _rows(
            c.execute(
                "SELECT p.service_date, p.hall, p.name, "
                "p.qty_posted AS posted, "
                "COALESCE(SUM(CASE WHEN o.status != 'cancelled' "
                "THEN o.qty END), 0) AS claimed, "
                "COALESCE(SUM(CASE WHEN o.status = 'picked_up' "
                "THEN o.qty END), 0) AS picked_up "
                "FROM postings p "
                "LEFT JOIN orders o ON o.posting_id = p.id "
                "WHERE p.service_date BETWEEN %s AND %s"
                f"{posting_hall_sql} "
                "GROUP BY p.id "
                "ORDER BY p.service_date DESC, p.id DESC",
                [start_text, end_text, *hall_params],
            )
        )

        avg_collect = c.execute(
            "SELECT AVG("
            "TIMESTAMPDIFF(SECOND, ready_at, picked_up_at) / 60"
            ") FROM orders "
            "WHERE status = 'picked_up' AND ready_at IS NOT NULL "
            f"AND service_date BETWEEN %s AND %s{hall_sql}",
            [start_text, end_text, *hall_params],
        ).fetchone()[0]

    series = []

    for i in range(days):
        service_date = (start + timedelta(days=i)).isoformat()
        claimed, collected = orders_by_day.get(service_date, (0, 0))

        series.append(
            {
                "date": service_date,
                "posted": posted_by_day.get(service_date, 0) or 0,
                "claimed": claimed or 0,
                "collected": collected or 0,
            }
        )

    by_item = {}

    for row in table:
        totals = by_item.setdefault(row["name"], [0, 0])
        totals[0] += row["posted"]
        totals[1] += row["claimed"]

    ranked = sorted(
        (
            (claimed / posted, posted, name)
            for name, (posted, claimed) in by_item.items()
            if posted >= 5
        ),
        reverse=True,
    )

    popular = (
        {
            "name": ranked[0][2],
            "rate": ranked[0][0] * 100,
        }
        if ranked
        else None
    )

    return {
        "start": start,
        "end": end,
        "current": cur,
        "delta": {
            "posted": _pct_change(cur["posted"], prev["posted"]),
            "claimed": _pct_change(cur["claimed"], prev["claimed"]),
            "collected": _pct_change(
                cur["collected"],
                prev["collected"],
            ),
            "no_show_rate": (
                cur["no_show_rate"] - prev["no_show_rate"]
                if prev["claimed"]
                else None
            ),
        },
        "series": series,
        "halls": halls,
        "table": table,
        "popular": popular,
        "lbs_saved": round(cur["collected"] * SERVING_LBS),
        "avg_collect_min": (
            round(avg_collect)
            if avg_collect is not None
            else None
        ),
    }