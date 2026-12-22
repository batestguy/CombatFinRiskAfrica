import secrets
import sqlite3
from pathlib import Path
from tempfile import TemporaryDirectory
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta

import pytest
from starlette.testclient import TestClient

from src.serving.api import create_app
from src.serving.review import Review


@pytest.fixture
def demo(request):
    directory = TemporaryDirectory()
    request.addfinalizer(directory.cleanup)
    tmp_path = Path(directory.name)
    clock = [datetime(2020, 1, 1, 10, tzinfo=UTC)]
    service = Review(tmp_path / "test.db", lambda: clock[0])
    credentials = {actor: secrets.token_hex() for actor in ("r1", "r2", "lead", "ingress")}
    with TestClient(create_app(service, credentials)) as client:
        def request(path, body=None, actor="default", key="first"):
            if actor == "default":
                actor = "ingress" if path == "/score" else "r1"
            headers = {"Idempotency-Key": key}
            if actor:
                headers["Authorization"] = "Bearer " + credentials[actor]
            if body is None:
                return client.get(path, headers=headers)
            return client.post(path, headers=headers, json=body)
        yield request, clock, service


PAYMENT = dict(synthetic=True, payment_id="P1", customer="C1", currency="UGX",
               amount=50000, start="2020-01-01T10:00:00Z",
               history=[f"2020-01-01T{t}:00Z" for t in ("09:00", "09:20", "09:59", "10:00", "10:01")])
CLAIM = dict(action="claim", rationale="Review assigned")
CLOSE = dict(action="close", rationale="Verified test receipts")


def test_concurrent_retry_and_conflict(demo):
    call, _, service = demo
    with ThreadPoolExecutor(6) as pool:
        results = list(pool.map(lambda _: call("/score", PAYMENT).json(), range(12)))
    assert all(r == results[0] for r in results)
    assert results[0]["score"] == 80 and results[0]["prior_count"] == 3
    assert call("/score", PAYMENT, key="second").json() == results[0]
    assert call("/score", dict(PAYMENT, amount=1)).status_code == 409
    assert call("/score", dict(PAYMENT, payment_id="P2")).status_code == 409
    assert call("/queue").json()["waiting"] == 1
    with sqlite3.connect(service.path) as db:
        assert db.execute("SELECT count(*) FROM decisions").fetchone()[0] == 1
    db.close()


def test_permissions_replay_and_closure(demo):
    call, clock, _ = demo
    assert call("/queue", actor=None).status_code == 401
    original = call("/score", PAYMENT).json()
    base = "/case/" + original["case_id"]
    assert call(base+"/action", CLOSE).status_code == 403
    assert call(base+"/action", CLAIM).is_success
    for route in ("/status", "/replay"):
        assert call(base+route, actor="r2").status_code == 404
    assert call(base+"/action", CLOSE, "r2").status_code == 404
    assert call(base+"/action", dict(CLOSE, rationale=" ")).status_code == 422
    assert call(base+"/action", dict(CLOSE, action="refer")).is_success
    clock[0] += timedelta(minutes=30)
    assert call(base+"/action", CLOSE).is_success
    before = call(base+"/status").json()
    assert before["state"] == "closed" and not before["overdue"]
    replay = call(base+"/replay").json()
    assert replay["matches"] and replay["comparison"]["action"] == "NO_REVIEW"
    assert call("/score", PAYMENT).json() == original
    assert call(base+"/status").json() == before


def test_overdue_restart_and_fallback(demo):
    call, clock, service = demo
    service.offline = True
    original = call("/score", PAYMENT).json()
    assert original["score"] is None and original["hits"] == ["SCORER_UNAVAILABLE"]
    base = "/case/" + original["case_id"]
    assert call(base+"/action", CLAIM).is_success
    clock[0] += timedelta(minutes=25)
    assert call(base+"/status").json()["events"][-1]["kind"] == "warning"
    clock[0] += timedelta(minutes=5)
    assert not call(base+"/status").json()["overdue"]
    clock[0] += timedelta(seconds=1)
    assert call(base+"/status").json()["overdue"]
    clock[0] += timedelta(seconds=599)
    restored = Review(service.path, lambda: clock[0])
    restored.queue("lead")
    assert call(base+"/action", CLOSE).is_success
    status = call(base+"/status").json()
    assert status["overdue"] and status["remaining"] == 0
    assert [e["kind"] for e in status["events"]] == [
        "queued", "claim", "warning", "lead", "manager", "close"]
    assert call(base+"/replay").json()["matches"]


def test_overflow_pause_and_transfer(demo):
    call, clock, service = demo
    service.pause = True
    clock[0] += timedelta(hours=2)
    for i in range(3):
        call("/score", dict(PAYMENT, payment_id=f"P{i}"), key=str(i))
    paths = ["/case/"+r["decision"]["case_id"]+"/action" for r in call("/queue").json()["cases"]]
    assert call(paths[0], CLAIM).status_code == 409
    clock[0] += timedelta(hours=1)
    assert call(paths[1], CLAIM).status_code == 409
    with ThreadPoolExecutor(2) as pool:
        results = list(pool.map(lambda actor: call(paths[0], CLAIM, actor), ["r1", "r2"]))
    assert sum(r.is_success for r in results) == 1
    owner, other = ("r1", "r2") if results[0].is_success else ("r2", "r1")
    assert call(paths[1], CLAIM, owner).status_code == 409
    assert call(paths[1], CLAIM, other).is_success
    assert call("/queue", actor="lead").json()["waiting"] == 1
    assert call(paths[0], dict(CLAIM, action="release"), "lead").is_success
    assert call("/queue").json()["waiting"] == 2


def test_validation_and_policy(demo):
    call, _, _ = demo
    for changes in (dict(currency="USD"), dict(amount=True), dict(extra=1),
                    dict(start="2021-01-01T00:00:00Z"), dict(synthetic=False)):
        assert call("/score", dict(PAYMENT, **changes)).status_code == 422
    assert call("/score", dict(PAYMENT, amount=49999)).json()["case_id"] is None
    data = dict(PAYMENT, payment_id="other", history=PAYMENT["history"][:3]*2, listed=True)
    assert call("/score", data, key="all").json()["hits"] == ["SCORE_LIMIT", "VELOCITY", "LIST_MATCH"]
    empty = dict(PAYMENT, payment_id="empty", history=[])
    assert call("/score", empty, key="empty").json()["score"] == 40
    missing = dict(PAYMENT, payment_id="missing", history=None)
    assert call("/score", missing, key="missing").json()["hits"] == ["SCORER_UNAVAILABLE"]


def test_handover_and_restricted_evidence(demo):
    call, _, _ = demo
    original = call("/score", PAYMENT).json()
    base = "/case/" + original["case_id"]
    assert call("/score", PAYMENT, actor="r2").status_code == 403
    assert call("/queue", actor="ingress").status_code == 403
    assert call(base+"/action", CLAIM).is_success
    assert call(base+"/action", dict(CLAIM, action="release")).is_success
    assert call(base+"/status", actor="r2").status_code == 404
    assert call(base+"/replay", actor="r2").status_code == 404
    assert call(base+"/action", CLAIM, "r2").is_success
    assert call(base+"/action", CLOSE, "lead").status_code == 403
    assert call(base+"/action", dict(CLAIM, action="takeover"), "lead").is_success
    status = call(base+"/status", actor="lead").json()
    assert status["events"][-1]["previous_owner"] == "r2"
    assert status["decision"]["deadline"] == original["deadline"]
    assert call(base+"/action", CLOSE, "lead").is_success


def test_rollback(demo):
    call, _, service = demo
    with sqlite3.connect(service.path) as db:
        db.execute("""CREATE TRIGGER fail BEFORE INSERT ON cases
                    BEGIN SELECT RAISE(ABORT, 'simulated failure'); END""")
        with pytest.raises(sqlite3.IntegrityError):
            call("/score", PAYMENT)
        for table in ("decisions", "cases", "retries", "events"):
            assert db.execute(f"SELECT count(*) FROM {table}").fetchone()[0] == 0
    db.close()


def test_frozen_replay_and_unknown_version(demo):
    call, _, service = demo
    base = "/case/" + call("/score", PAYMENT).json()["case_id"]
    assert call(base+"/action", CLAIM).is_success
    service.clock = lambda: pytest.fail("Replay consulted current time")
    assert call(base+"/replay").json()["matches"]
    with sqlite3.connect(service.path) as db:
        db.execute("UPDATE decisions SET result=replace(result, 'points1', 'unknown')")
    db.close()
    assert call(base+"/replay").status_code == 409
