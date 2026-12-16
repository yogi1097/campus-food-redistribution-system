"""MySQL connection utilities.

Connection settings come from .streamlit/secrets.toml (section [mysql]); environment variables
AH_DB_HOST / AH_DB_PORT / AH_DB_USER / AH_DB_PASSWORD / AH_DB_NAME override them.

Rows come back as dicts that also accept a column index (row[0]). MySQL types are converted to the
plain values the screens use: DATE -> 'YYYY-MM-DD', DATETIME -> 'YYYY-MM-DD HH:MM:SS',
TIME -> 'HH:MM', DECIMAL -> int or float.
"""
import os
import tomllib
from contextlib import contextmanager
from datetime import date, datetime, timedelta
from decimal import Decimal
from pathlib import Path

import pymysql
from pymysql.constants import CLIENT

ROOT = Path(__file__).resolve().parents[1]
SECRETS_PATH = ROOT / ".streamlit" / "secrets.toml"
SCHEMA_PATH = Path(__file__).with_name("schema.sql")


class DatabaseConfigError(RuntimeError):
    """Raised when the MySQL settings are missing; the message says how to fix it."""


def settings() -> dict:
    cfg = {}

    if SECRETS_PATH.exists():
        cfg = tomllib.loads(
            SECRETS_PATH.read_text(encoding="utf-8")
        ).get("mysql", {})

    cfg = {
        "host": os.environ.get("AH_DB_HOST", cfg.get("host", "localhost")),
        "port": int(os.environ.get("AH_DB_PORT", cfg.get("port", 3306))),
        "user": os.environ.get("AH_DB_USER", cfg.get("user", "")),
        "password": os.environ.get("AH_DB_PASSWORD", cfg.get("password", "")),
        "database": os.environ.get("AH_DB_NAME", cfg.get("database", "after_hours")),
    }

    if not cfg["user"] or cfg["password"].startswith("CHANGE_ME"):
        raise DatabaseConfigError(
            "Enter your local MySQL credentials in "
            ".streamlit/secrets.toml under [mysql]."
        )

    return cfg


def _plain(value):
    if isinstance(value, datetime):
        return value.strftime("%Y-%m-%d %H:%M:%S")
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, timedelta):                      # MySQL TIME
        minutes = int(value.total_seconds()) // 60
        return f"{minutes // 60:02d}:{minutes % 60:02d}"
    if isinstance(value, Decimal):
        return int(value) if value == value.to_integral_value() else float(value)
    return value


class Row(dict):
    """A result row: row["column"], row[0], or unpacked like a tuple (a, b = row).
    dict(row) still gives {column: value}."""

    def __getitem__(self, key):
        if isinstance(key, int):
            return list(self.values())[key]
        return super().__getitem__(key)

    def __iter__(self):
        return iter(list(self.values()))


class Cursor:
    def __init__(self, cursor):
        self._c = cursor

    @property
    def lastrowid(self):
        return self._c.lastrowid

    @property
    def rowcount(self):
        return self._c.rowcount

    def _wrap(self, raw):
        return Row((k, _plain(v)) for k, v in raw.items()) if raw is not None else None

    def fetchone(self):
        return self._wrap(self._c.fetchone())

    def fetchall(self):
        return [self._wrap(r) for r in self._c.fetchall()]

    def __iter__(self):
        return iter(self.fetchall())


class Connection:
    def __init__(self, raw):
        self.raw = raw

    def execute(self, sql: str, params=()) -> Cursor:
        cur = self.raw.cursor(pymysql.cursors.DictCursor)
        cur.execute(sql, tuple(params) if params else None)
        return Cursor(cur)


def _open(database: bool = True) -> pymysql.connections.Connection:
    cfg = settings()
    return pymysql.connect(
        host=cfg["host"], port=cfg["port"], user=cfg["user"], password=cfg["password"],
        database=cfg["database"] if database else None, charset="utf8mb4", autocommit=True,
        # rowcount = rows matched (not just changed), so conditional UPDATEs report success reliably
        client_flag=CLIENT.FOUND_ROWS, connect_timeout=10,
    )


@contextmanager
def connect():
    """Plain connection (autocommit). Use transaction() for multi-statement writes."""
    raw = _open()
    try:
        yield Connection(raw)
    finally:
        raw.close()


@contextmanager
def transaction():
    """START TRANSACTION ... COMMIT (ROLLBACK on any error). Pair with SELECT ... FOR UPDATE to lock
    the rows being changed, so two students claiming the last serving can't both succeed."""
    raw = _open()
    try:
        raw.begin()
        yield Connection(raw)
        raw.commit()
    except BaseException:
        raw.rollback()
        raise
    finally:
        raw.close()


def create_schema() -> None:
    """Create the database (if this user may) and every table that doesn't exist yet."""
    cfg = settings()
    raw = _open(database=False)
    try:
        with raw.cursor() as cur:
            cur.execute("SHOW DATABASES LIKE %s", (cfg["database"],))
            if not cur.fetchone():
                cur.execute(f"CREATE DATABASE `{cfg['database']}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
            cur.execute(f"USE `{cfg['database']}`")
            sql = "\n".join(line for line in SCHEMA_PATH.read_text(encoding="utf-8").splitlines()
                            if not line.lstrip().startswith("--"))
            for statement in sql.split(";"):
                if statement.strip():
                    cur.execute(statement)
    finally:
        raw.close()
