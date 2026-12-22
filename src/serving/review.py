"""Local synthetic payment review. One serialized transaction per operation."""
import hashlib
import json
import sqlite3
from contextlib import closing, contextmanager
from datetime import UTC, datetime, timedelta
from typing import Annotated, Literal
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, StrictBool, StrictInt, field_validator
from starlette.exceptions import HTTPException

Identifier = Annotated[str, Field(pattern=r"^[A-Za-z0-9_-]{1,64}$")]
WINDOW = 1800
LEVELS = (("warning", 300), ("lead", 0), ("manager", -600))


class Payment(BaseModel):
    model_config = ConfigDict(extra="forbid")
    synthetic: Literal[True]
    payment_id: Identifier
    customer: Identifier
    currency: Literal["UGX"]
    amount: Annotated[StrictInt, Field(gt=-10**15, lt=10**15)]
    start: datetime
    history: list[datetime] | None = Field(max_length=10000)
    listed: StrictBool = False

    @field_validator("synthetic", mode="before")
    @classmethod
    def demo_only(cls, value):
        if value is not True:
            raise ValueError("Synthetic fixtures only")
        return value

    @field_validator("start", "history", mode="before")
    @classmethod
    def utc_strings(cls, value):
        values = value if isinstance(value, list) else [value]
        if value is not None and any(
            not isinstance(t, str) or not t.endswith(("Z", "+00:00")) for t in values
        ):
            raise ValueError("UTC required")
        return value

    @field_validator("start")
    @classmethod
    def valid_start(cls, value):
        if value.tzinfo != UTC and value.utcoffset() != timedelta(0):
            raise ValueError("UTC required")
        return value


class Action(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    action: Literal["claim", "release", "refer", "close", "takeover"]
    rationale: str = Field(min_length=1, max_length=300)


def points(payment):
    if payment.history is None:
        raise RuntimeError("History unavailable")
    count = sum(t < payment.start and payment.start - t <= timedelta(hours=1)
                for t in payment.history)
    reasons = []
    if abs(payment.amount) >= 50000:
        reasons.append("AMOUNT")
    if count >= 3:
        reasons.append("ACTIVITY")
    return 40 * len(reasons), reasons, count


def evaluate(payment, scorer=points, threshold=80):
    try:
        score, reasons, count = scorer(payment)
    except (RuntimeError, OSError):
        score, reasons, count = None, [], None
    hits = []
    if score is None:
        hits.append("SCORER_UNAVAILABLE")
    elif score >= threshold:
        hits.append("SCORE_LIMIT")
    if count is not None and count >= 5:
        hits.append("VELOCITY")
    if payment.listed:
        hits.append("LIST_MATCH")
    return dict(score=score, reasons=reasons, hits=hits, prior_count=count,
                threshold=threshold, action="REVIEW" if hits else "NO_REVIEW")


class Review:
    def __init__(self, path, clock=lambda: datetime.now(UTC), pause=False):
        self.path, self.clock, self.pause = path, clock, pause
        self.offline = False
        with closing(sqlite3.connect(path)) as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS decisions(
                    id TEXT PRIMARY KEY, payment TEXT UNIQUE, snapshot TEXT, result TEXT);
                CREATE TABLE IF NOT EXISTS retries(key TEXT PRIMARY KEY, decision TEXT);
                CREATE TABLE IF NOT EXISTS cases(
                    id TEXT PRIMARY KEY, decision TEXT UNIQUE, created REAL, due REAL,
                    owner TEXT, closed REAL);
                CREATE UNIQUE INDEX IF NOT EXISTS active ON cases(owner) WHERE closed IS NULL;
                CREATE TABLE IF NOT EXISTS events(
                    cid TEXT, at REAL, kind TEXT, actor TEXT, note TEXT, previous_owner TEXT);
                CREATE UNIQUE INDEX IF NOT EXISTS flags ON events(cid,kind)
                    WHERE kind IN ('warning','lead','manager');
            """)

    @contextmanager
    def transaction(self, refresh=True):
        with closing(sqlite3.connect(self.path, timeout=10)) as db, db:
            db.row_factory = sqlite3.Row
            db.execute("BEGIN IMMEDIATE" if refresh else "BEGIN")
            now = self.clock().timestamp() if refresh else None
            if refresh:
                self.refresh(db, now)
            yield db, now

    @staticmethod
    def refresh(db, now):
        for kind, offset in LEVELS:
            op = "<" if kind == "lead" else "<="
            db.execute(f"""INSERT OR IGNORE INTO events
                SELECT id, ?, ?, 'system', '', NULL FROM cases
                WHERE closed IS NULL AND due {op} ?""", (now, kind, now + offset))

    def score(self, key, payment):
        snapshot = payment.model_dump_json()
        digest = hashlib.sha256(snapshot.encode()).hexdigest()
        with self.transaction() as (db, now):
            existing = db.execute("""SELECT * FROM decisions WHERE payment=? OR
                id=(SELECT decision FROM retries WHERE key=?)""",
                (payment.payment_id, key)).fetchall()
            if existing:
                if len(existing) != 1 or existing[0]["snapshot"] != snapshot:
                    raise HTTPException(409)
                result = json.loads(existing[0]["result"])
            else:
                if payment.start.timestamp() > now:
                    raise HTTPException(422)
                outcome = evaluate(payment, unavailable if self.offline else points)
                did = uuid4().hex
                cid = uuid4().hex if outcome["hits"] else None
                created = self.clock().timestamp()
                result = dict(outcome, decision_id=did, case_id=cid, cutoff=payment.start.isoformat(),
                              digest=digest, versions="fixture1/points1/policy1",
                              received=now, scored=created, created=created if cid else None,
                              deadline=created+WINDOW if cid else None)
                db.execute("INSERT INTO decisions VALUES(?,?,?,?)",
                           (did, payment.payment_id, snapshot, json.dumps(result)))
                if cid:
                    db.execute("INSERT INTO cases VALUES(?,?,?,?,NULL,NULL)",
                               (cid, did, created, created+WINDOW))
                    db.execute("INSERT INTO events VALUES(?,?,?,?,?,NULL)",
                               (cid, created, "queued", "system", ""))
            db.execute("INSERT OR IGNORE INTO retries VALUES(?,?)", (key, result["decision_id"]))
            return result

    def queue(self, actor):
        with self.transaction() as (db, now):
            rows = db.execute("""SELECT cases.*, result FROM cases JOIN decisions
                ON decisions.id=cases.decision WHERE closed IS NULL ORDER BY due,cases.id""").fetchall()
            waiting = [r for r in rows if not r["owner"]]
            return dict(waiting=len(waiting), oldest_wait=now-waiting[0]["created"] if waiting else 0,
                        cases=[self.summary(r, now) for r in rows
                               if actor == "lead" or r["owner"] in (None, actor)])

    @staticmethod
    def summary(row, now):
        remaining = row["due"] - (row["closed"] or now)
        return dict(decision=json.loads(row["result"]), owner=row["owner"],
                    flags=[kind for kind, offset in LEVELS
                           if (remaining < 0 if kind == "lead" else remaining <= offset)],
                    state="closed" if row["closed"] else "claimed" if row["owner"] else "waiting",
                    remaining=max(0, remaining), overdue=remaining < 0,
                    closed=row["closed"])

    def case(self, cid, actor, action=None, replay=False):
        with self.transaction(refresh=not replay) as (db, now):
            row = db.execute("""SELECT cases.*, snapshot, result FROM cases JOIN decisions
                ON decisions.id=cases.decision WHERE cases.id=?""", (cid,)).fetchone()
            if not row or (actor != "lead" and row["owner"] not in (actor, None)):
                raise HTTPException(404)
            if action:
                kind = action.action
                if row["closed"]:
                    raise HTTPException(409)
                if kind == "claim":
                    if actor == "lead" or row["owner"] or (
                            self.pause and datetime.fromtimestamp(now, UTC).hour == 12):
                        raise HTTPException(409)
                    first = db.execute("""SELECT id FROM cases WHERE owner IS NULL
                        AND closed IS NULL ORDER BY due,id LIMIT 1""").fetchone()
                    if first[0] != cid:
                        raise HTTPException(409)
                    try:
                        db.execute("UPDATE cases SET owner=? WHERE id=?", (actor, cid))
                    except sqlite3.IntegrityError:
                        raise HTTPException(409) from None
                elif kind == "takeover":
                    if actor != "lead" or row["owner"] in (None, "lead"):
                        raise HTTPException(403)
                    if db.execute("SELECT 1 FROM cases WHERE owner='lead' AND closed IS NULL").fetchone():
                        raise HTTPException(409)
                    db.execute("UPDATE cases SET owner='lead' WHERE id=?", (cid,))
                elif row["owner"] != actor and not (actor == "lead" and kind == "release" and row["owner"]):
                    raise HTTPException(403)
                elif kind == "release":
                    db.execute("UPDATE cases SET owner=NULL WHERE id=?", (cid,))
                elif kind == "close":
                    db.execute("UPDATE cases SET closed=? WHERE id=?", (now, cid))
                db.execute("INSERT INTO events VALUES(?,?,?,?,?,?)",
                           (cid, now, kind, actor, action.rationale, row["owner"]))
                return dict(recorded=kind)
            if actor != "lead" and row["owner"] != actor:
                raise HTTPException(404)
            snapshot = json.loads(row["snapshot"])
            if replay:
                original = json.loads(row["result"])
                payment = Payment.model_validate(snapshot)
                if (original["versions"] != "fixture1/points1/policy1"
                        or original["cutoff"] != payment.start.isoformat()
                        or original["digest"] != hashlib.sha256(row["snapshot"].encode()).hexdigest()):
                    raise HTTPException(409)
                scorer = points if "SCORER_UNAVAILABLE" not in original["hits"] else unavailable
                repeated = evaluate(payment, scorer, original["threshold"])
                return dict(matches=all(original[k] == v for k, v in repeated.items()),
                            replay=repeated, comparison=evaluate(payment, scorer, 81))
            result = self.summary(row, now)
            result["evidence"] = snapshot
            result["events"] = [dict(e) for e in db.execute(
                "SELECT * FROM events WHERE cid=? ORDER BY rowid", (cid,))]
            return result


def unavailable(payment):
    raise RuntimeError("Offline")
