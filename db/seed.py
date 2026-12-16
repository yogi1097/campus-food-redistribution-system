"""Demo data that matches the design screens.

Runs on start-up (see ensure_database). It is idempotent per day:
* demo accounts are created once;
* every past day in the last HISTORY_DAYS without postings gets generated history (for analytics);
* "tonight" (today) gets the design's menu + orders the first time the app runs that day.

Demo accounts:  alex@cmich.edu / student123   jordan@cmich.edu / staff123   nia@cmich.edu / admin123
"""
import random
from datetime import date, datetime, timedelta

from db.connection import connect, create_schema, transaction
from utils.passwords import hash_password

HISTORY_DAYS = 60
FIRST_TONIGHT_ORDER_ID = 10227

ACCOUNTS = [
    # email, name, role, student_id, class_year, station, password
    ("alex@cmich.edu", "Alex Johnson", "student", "8824103", "Sophomore", None, "student123"),
    ("jordan@cmich.edu", "Jordan Smith", "staff", None, None, "Dine & Connect", "staff123"),
    ("nia@cmich.edu", "Nia Norouzi", "admin", None, None, None, "admin123"),
]

# Tonight's student-facing menu (student home design).
TONIGHT_MENU = [
    # name, hall, price, posted, remaining, start, end, allergens, image
    ("Cheese Pizza", "Dine & Connect", 2.00, 14, 8, "20:00", "21:00", "Milk,Wheat", "Pizza"),
    ("Chicken Alfredo", "The Eatery", 3.50, 8, 5, "20:00", "21:00", "Milk,Wheat", "creamy chicken alfredo pasta"),
    ("Garden Salad", "Dine & Connect", 1.50, 6, 4, "19:45", "20:45", "", "fresh garden salad"),
    ("Veggie Pasta", "The Eatery", 2.50, 8, 6, "20:00", "21:00", "Wheat", "penne pasta"),
    ("Grilled Chicken", "Dine & Connect", 3.00, 7, 2, "20:15", "21:00", "", "sliced grilled chicken breast"),
    ("Brown Rice Bowl", "The Eatery", 2.00, 6, 0, "20:00", "21:00", "", "healthy brown rice bowl"),
]

# Items already fully claimed earlier tonight (closed, so hidden from students).
TONIGHT_CLOSED = {
    # name: (price, allergens)
    "Grilled Salmon Box": (3.50, "Fish"),
    "Tofu Stir-fry (V)": (2.50, "Soy"),
    "Chicken Shawarma": (3.00, "Wheat,Sesame"),
    "Beef Sliders (3)": (3.00, "Wheat"),
    "Mushroom Pasta": (2.50, "Milk,Wheat"),
    "Pork Gyoza (6)": (2.50, "Wheat,Soy"),
    "Margherita Pizza Slice": (2.00, "Milk,Wheat"),
    "Veggie Bowl": (2.00, ""),
}

# Tonight's Dine & Connect orders, oldest first (staff orders design). Ids start at FIRST_TONIGHT_ORDER_ID.
# (student, item, status, note, issue)
TONIGHT_DC_ORDERS = [
    ("Ethan Brooks", "Cheese Pizza", "picked_up", None, None),
    ("Ava Thompson", "Grilled Chicken", "picked_up", None, None),
    ("Noah Patel", "Cheese Pizza", "picked_up", None, None),
    ("Isabella Garcia", "Garden Salad", "picked_up", None, None),
    ("Liam Nguyen", "Grilled Chicken", "picked_up", None, None),
    ("Sophia Rossi", "Beef Sliders (3)", "picked_up", None, None),
    ("Lucas White", "Mushroom Pasta", "ready", None, None),
    ("Harper Clark", "Cheese Pizza", "ready", None, None),
    ("Benjamin Hall", "Grilled Chicken", "ready", None, None),
    ("Amelia Young", "Cheese Pizza", "ready", None, None),
    ("Henry Adams", "Grilled Chicken", "ready", None, None),
    ("David Lee", "Margherita Pizza Slice", "ready", None, "late"),        # missed window
    ("Grace Turner", "Cheese Pizza", "preparing", None, None),
    ("Daniel Moore", "Grilled Chicken", "ready", None, None),
    ("Chloe Brown", "Margherita Pizza Slice", "picked_up", None, None),
    ("Ryan Martinez", "Pork Gyoza (6)", "picked_up", None, None),
    ("Olivia Davis", "Mushroom Pasta", "picked_up", None, None),
    ("James Taylor", "Beef Sliders (3)", "picked_up", None, None),
    ("Emma Wilson", "Garden Salad", "ready", None, None),
    ("Michael Chen", "Chicken Shawarma", "preparing", None, None),
    ("Sarah Kim", "Tofu Stir-fry (V)", "preparing", None, None),
    ("Alex Johnson", "Cheese Pizza", "preparing",
     "Extra napkins if available please! Thank you for what you do.", None),
    ("Zoe Carter", "Grilled Salmon Box", "preparing", None, None),
    ("Mia Wong", "Veggie Bowl", "preparing", None, "out_of_stock"),
]

TONIGHT_EATERY_ORDERS = [
    ("Ella Robinson", "Brown Rice Bowl", "picked_up"), ("Jack Wright", "Brown Rice Bowl", "picked_up"),
    ("Lily Scott", "Chicken Alfredo", "picked_up"), ("Owen King", "Brown Rice Bowl", "ready"),
    ("Chloe Green", "Veggie Pasta", "ready"), ("Mason Baker", "Brown Rice Bowl", "ready"),
    ("Aria Hill", "Chicken Alfredo", "preparing"), ("Logan Ward", "Brown Rice Bowl", "preparing"),
    ("Nora Price", "Veggie Pasta", "preparing"), ("Caleb Reed", "Chicken Alfredo", "preparing"),
    ("Ruby Cook", "Brown Rice Bowl", "preparing"),
]

YEARS = ["Freshman", "Sophomore", "Junior", "Senior"]

HISTORY_MENU = {
    "Dine & Connect": [
        ("Grilled Chicken Salad", 2.50, ""), ("Beef & Rice Bowl", 3.00, "Soy"), ("Cheese Pizza", 2.00, "Milk,Wheat"),
        ("Grilled Chicken", 3.00, ""), ("Turkey Wrap", 2.50, "Wheat"), ("Chicken Tenders", 2.50, "Wheat,Eggs"),
        ("Gourmet Beef Sliders", 3.00, "Wheat"), ("Garden Salad", 1.50, ""),
    ],
    "The Eatery": [
        ("Mixed Vegetable Stir-fry", 2.50, "Soy"), ("Pepperoni Pizza Slices", 2.00, "Milk,Wheat"),
        ("Chicken Alfredo", 3.50, "Milk,Wheat"), ("Veggie Pasta", 2.50, "Wheat"), ("Brown Rice Bowl", 2.00, ""),
        ("Mac & Cheese", 2.00, "Milk,Wheat"), ("Black Bean Burger", 2.50, "Wheat,Soy"),
    ],
}
# Weekly shape of total servings posted (Mon..Sun), as in the analytics design.
WEEKDAY_SERVINGS = [32, 45, 38, 52, 48, 20, 10]
HISTORY_NAMES = [
    "Avery", "Jordan", "Riley", "Taylor", "Morgan", "Casey", "Jamie", "Quinn", "Parker", "Reese",
    "Skyler", "Rowan", "Hayden", "Emerson", "Finley", "Sawyer", "Dakota", "Peyton", "Cameron", "Logan",
]
HISTORY_SURNAMES = ["Smith", "Brown", "Lopez", "Khan", "Nguyen", "Miller", "Davis", "Wilson", "Moore", "Clark"]


def _ts(d: date, hhmm: str, plus_min: float = 0) -> str:
    base = datetime.strptime(f"{d.isoformat()} {hhmm}", "%Y-%m-%d %H:%M")
    return (base + timedelta(minutes=plus_min)).strftime("%Y-%m-%d %H:%M:%S")


def _fmt(t: datetime) -> str:
    return t.strftime("%Y-%m-%d %H:%M:%S")


def _email(name: str) -> str:
    return name.lower().replace(" ", ".") + "@cmich.edu"


def _seed_accounts(c) -> None:
    if c.execute("SELECT COUNT(*) FROM users").fetchone()[0]:
        return
    now = _fmt(datetime.now())
    for email, name, role, sid, year, station, pw in ACCOUNTS:
        c.execute("INSERT INTO users (email, name, role, student_id, class_year, station, password_hash, created_at) "
                  "VALUES (%s, %s, %s, %s, %s, %s, %s, %s)", (email, name, role, sid, year, station, hash_password(pw), now))
    # The other students on tonight's order list get real (sign-in capable) accounts too.
    rng = random.Random("ah-students")
    shared_hash = hash_password("student123")
    names = [o[0] for o in TONIGHT_DC_ORDERS] + [o[0] for o in TONIGHT_EATERY_ORDERS]
    for name in names:
        if name == "Alex Johnson":
            continue
        c.execute("INSERT IGNORE INTO users (email, name, role, student_id, class_year, password_hash, created_at) "
                  "VALUES (%s, %s, 'student', %s, %s, %s, %s)",
                  (_email(name), name, str(rng.randint(8_000_000, 8_999_999)), rng.choice(YEARS), shared_hash, now))


def _seed_history_day(c, d: date) -> None:
    rng = random.Random(f"ah-history-{d.isoformat()}")
    total = round(WEEKDAY_SERVINGS[d.weekday()] * rng.uniform(0.85, 1.15))
    shares = {"Dine & Connect": 0.58, "The Eatery": 0.42}
    claim_base = {"Dine & Connect": 0.83, "The Eatery": 0.72}
    for hall, share in shares.items():
        hall_total = max(2, round(total * share))
        n_items = 1 if hall_total < 8 else rng.choice([2, 3])
        items = rng.sample(HISTORY_MENU[hall], n_items)
        cuts = sorted(rng.sample(range(1, hall_total), n_items - 1)) if n_items > 1 else []
        sizes = [b - a for a, b in zip([0] + cuts, cuts + [hall_total])]
        for (name, price, allergens), posted in zip(items, sizes):
            if posted <= 0:
                continue
            rate = 0.98 if name == "Gourmet Beef Sliders" else claim_base[hall] + rng.uniform(-0.08, 0.08)
            claimed = min(posted, round(posted * rate))
            cur = c.execute(
                "INSERT INTO postings (service_date, hall, name, price, qty_posted, remaining, pickup_start, "
                "pickup_end, allergens, image, status, created_at) VALUES (%s, %s, %s, %s, %s, %s, '20:00', '21:00', %s, "
                "NULL, 'closed', %s)",
                (d.isoformat(), hall, name, price, posted, posted - claimed, allergens, _ts(d, "19:30")))
            pid = cur.lastrowid
            left = claimed
            while left > 0:
                qty = 2 if left >= 2 and rng.random() < 0.15 else 1
                left -= qty
                placed = rng.uniform(5, 60)                     # minutes after 19:30
                ready = placed + rng.uniform(5, 12)
                student = f"{rng.choice(HISTORY_NAMES)} {rng.choice(HISTORY_SURNAMES)}"
                no_show = rng.random() < 0.07
                picked = None if no_show else _ts(d, "19:30", max(ready, 30) + rng.uniform(6, 22))
                c.execute(
                    "INSERT INTO orders (student_name, posting_id, item_name, hall, service_date, pickup_start, "
                    "pickup_end, qty, unit_price, total, status, placed_at, paid_at, ready_at, picked_up_at, "
                    "closed_at, card_brand, card_last4, txn_id) "
                    "VALUES (%s, %s, %s, %s, %s, '20:00', '21:00', %s, %s, %s, %s, %s, %s, %s, %s, %s, 'Visa', '4242', %s)",
                    (student, pid, name, hall, d.isoformat(), qty, price, price * qty,
                     "expired" if no_show else "picked_up", _ts(d, "19:30", placed), _ts(d, "19:30", placed),
                     _ts(d, "19:30", ready), picked, picked or _ts(d, "21:00"),
                     f"TXN-{rng.randint(100000, 999999)}"))


def _seed_tonight(c, today: date) -> None:
    now = datetime.now()
    rng = random.Random(f"ah-tonight-{today.isoformat()}")
    postings = {}
    for name, hall, price, posted, remaining, start, end, allergens, image in TONIGHT_MENU:
        cur = c.execute(
            "INSERT INTO postings (service_date, hall, name, price, qty_posted, remaining, pickup_start, pickup_end, "
            "allergens, image, status, created_at) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 'open', %s)",
            (today.isoformat(), hall, name, price, posted, remaining, start, end, allergens, image,
             _fmt(now - timedelta(minutes=90))))
        postings[name] = {"id": cur.lastrowid, "hall": hall, "price": price, "start": start, "end": end}

    # David Lee's item had an early window that ended 15 minutes ago, so his order shows as overdue.
    late_end = now - timedelta(minutes=15)
    late_start = late_end - timedelta(minutes=15)
    closed_counts = {}
    for _student, item, *_ in TONIGHT_DC_ORDERS:
        if item in TONIGHT_CLOSED:
            closed_counts[item] = closed_counts.get(item, 0) + 1
    for name, count in closed_counts.items():
        price, allergens = TONIGHT_CLOSED[name]
        start, end = ("20:00", "21:00")
        if name == "Margherita Pizza Slice":
            start, end = late_start.strftime("%H:%M"), late_end.strftime("%H:%M")
        cur = c.execute(
            "INSERT INTO postings (service_date, hall, name, price, qty_posted, remaining, pickup_start, pickup_end, "
            "allergens, image, status, created_at) VALUES (%s, 'Dine & Connect', %s, %s, %s, 0, %s, %s, %s, NULL, "
            "'closed', %s)",
            (today.isoformat(), name, price, count, start, end, allergens, _fmt(now - timedelta(minutes=95))))
        postings[name] = {"id": cur.lastrowid, "hall": "Dine & Connect", "price": price, "start": start, "end": end}

    # Order numbers continue from AHF-10227, as in the designs (history orders use the lower ids).
    # Inserting the first one with an explicit id makes AUTO_INCREMENT carry on from there
    # (ALTER TABLE ... AUTO_INCREMENT would silently commit this transaction).
    top = c.execute("SELECT COALESCE(MAX(id), 0) FROM orders").fetchone()[0]
    next_id = [FIRST_TONIGHT_ORDER_ID if top < FIRST_TONIGHT_ORDER_ID - 1 else None]

    users = {r["name"]: r["id"] for r in c.execute("SELECT id, name FROM users")}
    staff = "Jordan S."
    events = []

    def add(student, item, status, note=None, issue=None, minutes_ago=0.0):
        p = postings[item]
        placed = now - timedelta(minutes=minutes_ago)
        ready = placed + timedelta(minutes=rng.uniform(6, 10)) if status in ("ready", "picked_up") else None
        if ready and ready > now:
            ready = now - timedelta(minutes=1)
        picked = None
        if status == "picked_up":
            picked = min(ready + timedelta(minutes=rng.uniform(5, 14)), now - timedelta(minutes=2))
        cur = c.execute(
            "INSERT INTO orders (id, user_id, student_name, posting_id, item_name, hall, service_date, pickup_start, "
            "pickup_end, qty, unit_price, total, note, status, issue, placed_at, paid_at, ready_at, picked_up_at, "
            "closed_at, card_brand, card_last4, txn_id) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, 1, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 'Visa', '4242', %s)",
            (next_id[0], users.get(student), student, p["id"], item, p["hall"], today.isoformat(), p["start"], p["end"],
             p["price"], p["price"], note, status, "out_of_stock" if issue == "out_of_stock" else None,
             _fmt(placed), _fmt(placed + timedelta(seconds=40)), ready and _fmt(ready), picked and _fmt(picked),
             picked and _fmt(picked), f"TXN-{rng.randint(100000, 999999)}"))
        oid = cur.lastrowid
        next_id[0] = None                       # NULL id = take the next AUTO_INCREMENT value
        events.append((placed, "placed", p["hall"], oid, student))
        if ready:
            events.append((ready, "ready", p["hall"], oid, staff))
        if picked:
            events.append((picked, "picked_up", p["hall"], oid, staff))

    n = len(TONIGHT_DC_ORDERS)
    for i, (student, item, status, note, issue) in enumerate(TONIGHT_DC_ORDERS):
        add(student, item, status, note, issue, minutes_ago=75 - i * (70 / (n - 1)))   # 75 → 5 min ago
    for i, (student, item, status) in enumerate(TONIGHT_EATERY_ORDERS):
        add(student, item, status, minutes_ago=70 - i * 6)

    for when, kind, hall, oid, actor in sorted(events):
        c.execute("INSERT INTO activity (ts, kind, hall, order_id, actor) VALUES (%s, %s, %s, %s, %s)",
                  (_fmt(when), kind, hall, oid, actor))


_schema_ready = False


def ensure_database() -> None:
    global _schema_ready
    if not _schema_ready:                 # tables are created once per server process
        create_schema()
        _schema_ready = True
    today = date.today()
    with connect() as c:
        row = c.execute("SELECT meta_value FROM app_meta WHERE meta_key = 'seeded_through'").fetchone()
        if row and row[0] == today.isoformat():
            return
    with transaction() as c:
        _seed_accounts(c)
        have = {r[0] for r in c.execute("SELECT DISTINCT service_date FROM postings")}
        for back in range(HISTORY_DAYS, 0, -1):
            d = today - timedelta(days=back)
            if d.isoformat() not in have:
                _seed_history_day(c, d)
        if today.isoformat() not in have:
            _seed_tonight(c, today)
        c.execute("REPLACE INTO app_meta (meta_key, meta_value) VALUES ('seeded_through', %s)", (today.isoformat(),))
