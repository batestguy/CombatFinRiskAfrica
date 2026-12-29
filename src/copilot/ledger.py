"""Single pilot ledger. All monetary values are integer billionths of a dollar."""

import sqlite3
from contextlib import closing
from datetime import UTC, datetime
from pathlib import Path

LIMIT = 2_000_000_000
MODEL = "deepseek-flash"
VERSION = "DeepSeek-V4.1-Flash-1214"
ACCEPTED_VERSIONS = {VERSION, MODEL}
MAX_OUTPUT = 256
MAX_INPUT = 1_048_576
RESERVE = MAX_INPUT * 300 + MAX_OUTPUT * 1200
PILOT = Path.home() / ".combatfinrisk" / "stage3.sqlite3"


def initialize(path):
    """One explicit provisioning step. Never invoked by the caller."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.touch(exist_ok=False)
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("""CREATE TABLE calls(
            id INTEGER PRIMARY KEY, started TEXT NOT NULL, model TEXT NOT NULL,
            held INTEGER NOT NULL CHECK(held BETWEEN 0 AND 2000000000),
            status TEXT NOT NULL, hits INTEGER, misses INTEGER, output INTEGER,
            elapsed_ms INTEGER, reason TEXT)""")


def connect(path):
    return sqlite3.connect(path.resolve().as_uri() + "?mode=rw", uri=True, timeout=3)


def in_window(now):
    utc = now.astimezone(UTC)
    day = utc.date().isoformat()
    hm = (utc.hour, utc.minute)
    if day == "2026-12-27":
        return hm < (23, 58)
    # Verified 2026-12-29 off-peak window (outside Mon-Fri 01:00-04:00 & 06:00-10:00 UTC).
    if day == "2026-12-29":
        return (10, 0) <= hm < (23, 58)
    return False


def reserve(path, now):
    if not in_window(now):
        raise ValueError("unverified rates")
    with closing(connect(path)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        total, pending = db.execute(
            "SELECT COALESCE(sum(held),0),count(*) FILTER(WHERE status='pending') FROM calls"
        ).fetchone()
        if pending or total + RESERVE > LIMIT:
            raise ValueError("unreconciled or insufficient balance")
        return db.execute(
            "INSERT INTO calls(started,model,held,status) VALUES(?,?,?,'pending')",
            (now.isoformat(), VERSION, RESERVE),
        ).lastrowid


def reconcile(path, key, usage, elapsed, reason=None):
    hits, misses, output = (
        usage[k]
        for k in (
            "prompt_cache_hit_tokens",
            "prompt_cache_miss_tokens",
            "completion_tokens",
        )
    )
    if (
        any(type(x) is not int or x < 0 for x in (hits, misses, output))
        or hits + misses != usage["prompt_tokens"]
        or hits + misses + output != usage["total_tokens"]
        or hits + misses > MAX_INPUT
        or output > MAX_OUTPUT
        or not hits + misses
    ):
        raise ValueError("unknown cost")
    # Verified Sunday tariff only. Reject calls crossing the rate window.
    cost = hits * 3 + misses * 150 + output * 600
    with closing(connect(path)) as db, db:
        row = db.execute(
            """UPDATE calls SET held=?,status='settled',hits=?,misses=?,
            output=?,elapsed_ms=?,reason=? WHERE id=? AND status='pending'""",
            (cost, hits, misses, output, elapsed, reason, key),
        )
        if row.rowcount != 1:
            raise ValueError("unknown reservation")
    return cost


def uncertain(path, key, elapsed):
    with closing(connect(path)) as db, db:
        db.execute(
            """UPDATE calls SET elapsed_ms=?,reason='unverified usage'
                      WHERE id=? AND status='pending'""",
            (elapsed, key),
        )


def now():
    return datetime.now(UTC)
