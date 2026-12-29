"""Local synthetic payment review. One serialized transaction per operation."""
import hashlib
import json
import sqlite3
from contextlib import closing, contextmanager
from datetime import UTC, datetime, timedelta
from typing import Annotated, Literal
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, StrictBool, StrictInt, StringConstraints, field_validator
from starlette.exceptions import HTTPException

Identifier = Annotated[str, Field(pattern=r"^[A-Za-z0-9_-]{1,64}$")]
ActionId = Annotated[str, StringConstraints(strip_whitespace=False, pattern=r"^[a-f0-9]{32}$")]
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
    revision: StrictInt
    action_id: ActionId | None = None


def eligible_history(payment):
    if payment.history is None:
        return None
    return [start for start in payment.history
            if start < payment.start and payment.start - start <= timedelta(hours=1)]


def points(payment):
    history = eligible_history(payment)
    if history is None:
        raise RuntimeError("History unavailable")
    count = len(history)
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
                CREATE TABLE IF NOT EXISTS action_receipts(
                    actor TEXT NOT NULL, action_id TEXT NOT NULL, cid TEXT NOT NULL,
                    kind TEXT NOT NULL, payload_digest TEXT NOT NULL,
                    PRIMARY KEY (actor, action_id));
            """)

    @contextmanager
    def transaction(self, refresh=True, immediate=None):
        use_immediate = refresh if immediate is None else immediate
        with closing(sqlite3.connect(self.path, timeout=10)) as db, db:
            db.row_factory = sqlite3.Row
            db.execute("BEGIN IMMEDIATE" if use_immediate else "BEGIN")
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
            rows = db.execute("""SELECT cases.*, result, last_release, COALESCE(revision, 0) AS revision
                FROM cases JOIN decisions ON decisions.id=cases.decision
                LEFT JOIN (SELECT cid, count(*) AS revision,
                    MAX(CASE WHEN kind='release' THEN at END) AS last_release FROM events
                    WHERE actor <> 'system' GROUP BY cid) AS revisions ON revisions.cid=cases.id
                WHERE closed IS NULL ORDER BY due,cases.id""").fetchall()
            waiting = [r for r in rows if not r["owner"]]
            waits = (now - (r["last_release"] if r["last_release"] is not None
                            else r["created"]) for r in waiting)
            return dict(waiting=len(waiting), oldest_wait=max(waits, default=0),
                        oldest_waiting_case_age=max((now-r["created"] for r in waiting), default=0),
                        cases=[self.summary(r, now) for r in rows
                               if actor == "lead" or r["owner"] in (None, actor)])

    @staticmethod
    def summary(row, now):
        remaining = row["due"] - (row["closed"] or now)
        return dict(decision=json.loads(row["result"]), owner=row["owner"],
                    revision=row["revision"],
                    flags=[kind for kind, offset in LEVELS
                           if (remaining < 0 if kind == "lead" else remaining <= offset)],
                    state="closed" if row["closed"] else "claimed" if row["owner"] else "waiting",
                    remaining=max(0, remaining), overdue=remaining < 0,
                    closed=row["closed"])

    @staticmethod
    def find_action_receipt(db, action_id, actor):
        return db.execute("""SELECT cid, kind, payload_digest FROM action_receipts
            WHERE actor=? AND action_id=?""", (actor, action_id)).fetchone()

    def action_receipt(self, action_id, actor):
        with self.transaction(refresh=False) as (db, _):
            receipt = self.find_action_receipt(db, action_id, actor)
            if receipt is None:
                raise HTTPException(404)
            return dict(recorded=receipt["kind"])

    def case(self, cid, actor, action=None, replay=False):
        with self.transaction(refresh=not replay) as (db, now):
            if action and action.action_id is not None:
                payload = action.model_dump_json(exclude={"action_id"})
                payload_digest = hashlib.sha256(payload.encode()).hexdigest()
                receipt = self.find_action_receipt(db, action.action_id, actor)
                if receipt is not None:
                    if (receipt["cid"], receipt["payload_digest"]) != (cid, payload_digest):
                        raise HTTPException(409)
                    return dict(recorded=receipt["kind"])
            row = db.execute("""SELECT cases.*, snapshot, result,
                (SELECT count(*) FROM events WHERE cid=cases.id AND actor <> 'system') AS revision
                FROM cases JOIN decisions
                ON decisions.id=cases.decision WHERE cases.id=?""", (cid,)).fetchone()
            if not row or (actor != "lead" and row["owner"] not in (actor, None)):
                raise HTTPException(404)
            if action:
                kind = action.action
                if row["closed"] or action.revision != row["revision"]:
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
                if action.action_id is not None:
                    db.execute("""INSERT INTO action_receipts (actor, action_id, cid, kind, payload_digest)
                        VALUES (?, ?, ?, ?, ?)""", (actor, action.action_id, cid, kind, payload_digest))
                return dict(recorded=kind)
            if actor != "lead" and row["owner"] != actor:
                raise HTTPException(404)
            snapshot = json.loads(row["snapshot"])
            payment = Payment.model_validate(snapshot)
            if replay:
                original = json.loads(row["result"])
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
            history = eligible_history(payment)
            result["eligible_history"] = (None if history is None else
                                          [start.isoformat() for start in history])
            result["events"] = [dict(e) for e in db.execute(
                "SELECT * FROM events WHERE cid=? ORDER BY rowid", (cid,))]
            return result


    def reset_demo(self):
        """Clear all fictional review records inside one atomic immediate transaction."""
        with self.transaction(refresh=False, immediate=True) as (db, _):
            for table in ("action_receipts", "events", "cases", "retries", "decisions"):
                db.execute(f"DELETE FROM {table}")
        return dict(reset=True, demo=True)


def unavailable(payment):
    raise RuntimeError("Offline")
