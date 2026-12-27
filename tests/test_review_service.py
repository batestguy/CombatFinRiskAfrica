import secrets
import sqlite3
from pathlib import Path
from tempfile import TemporaryDirectory
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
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
CLAIM = dict(action="claim", rationale="Review assigned", revision=0)
CLOSE = dict(action="close", rationale="Verified test receipts", revision=1)


def test_score_handler_logs_nearest_rank_after_100_successes(demo, caplog):
    call, _, _ = demo
    caplog.set_level("INFO", logger="uvicorn.error")
    assert call("/score", dict(PAYMENT, synthetic=False)).status_code == 422
    elapsed = []
    for index in range(100):
        payment = dict(PAYMENT, payment_id=f"T{index}", amount=1, history=[])
        response = call("/score", payment, key=f"K{index}")
        assert response.status_code == 200
        elapsed.append(float(response.headers["Server-Timing"].split("dur=")[1]))
    logs = [record.getMessage() for record in caplog.records
            if record.getMessage().startswith("Demo score handler")]
    assert logs == [f"Demo score handler p99_ms={sorted(elapsed)[98]:.3f} n=100"]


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
    assert call(base+"/action", dict(CLOSE, revision=0)).status_code == 403
    assert call(base+"/action", CLAIM).is_success
    before_brief = call(base+"/status").json()
    brief = call(base+"/brief").json()
    assert brief["brief"]["reasons"] == original["reasons"]
    assert call(base+"/status").json() == before_brief
    for route in ("/status", "/replay", "/brief"):
        assert call(base+route, actor="r2").status_code == 404
    assert call(base+"/action", CLOSE, "r2").status_code == 404
    assert call(base+"/action", dict(CLOSE, rationale=" ")).status_code == 422
    assert call(base+"/action", dict(CLOSE, action="refer")).is_success
    clock[0] += timedelta(minutes=30)
    assert call(base+"/action", dict(CLOSE, revision=2)).is_success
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
    status = call(base+"/status").json()
    assert status["events"][-1]["kind"] == "warning"
    assert status["revision"] == 1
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
    assert status["revision"] == 2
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
    assert call(paths[0], dict(CLAIM, action="release", revision=1), "lead").is_success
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


@pytest.mark.parametrize("amount,count,listed,score,reasons,hits", [
    (1, 0, False, 0, [], []),
    (50000, 0, False, 40, ["AMOUNT"], []),
    (49999, 3, False, 40, ["ACTIVITY"], []),
    (50000, 3, False, 80, ["AMOUNT", "ACTIVITY"], ["SCORE_LIMIT"]),
    (1, 0, True, 0, [], ["LIST_MATCH"]),
    (1, 5, False, 40, ["ACTIVITY"], ["VELOCITY"]),
])
def test_demo_reasons_and_isolated_rules(demo, amount, count, listed, score, reasons, hits):
    call, _, _ = demo
    payment = dict(PAYMENT, amount=amount, listed=listed,
                   history=["2020-01-01T09:20:00Z"] * count)
    decision = call("/score", payment).json()
    assert decision["score"] == score
    assert decision["reasons"] == reasons
    assert decision["hits"] == hits
    assert decision["action"] == ("REVIEW" if hits else "NO_REVIEW")
    assert bool(decision["case_id"]) == bool(hits)


def test_velocity_case_through_expiry(demo):
    call, clock, _ = demo
    payment = dict(PAYMENT, amount=1, history=["2020-01-01T09:20:00Z"] * 5)
    decision = call("/score", payment).json()
    assert decision["hits"] == ["VELOCITY"]
    path = "/case/" + decision["case_id"] + "/status"
    for step, remaining, overdue in [(0, 1800, False), (1799, 1, False),
                                     (1, 0, False), (1, 0, True)]:
        clock[0] += timedelta(seconds=step)
        status = call(path, actor="lead").json()
        assert (status["remaining"], status["overdue"]) == (remaining, overdue)
    assert [event["kind"] for event in status["events"]] == ["queued", "warning", "lead"]


def test_wait_restarts_on_release_without_extending_deadline(demo):
    call, clock, _ = demo
    first = call("/score", PAYMENT).json()
    action = "/case/" + first["case_id"] + "/action"
    assert call(action, CLAIM).is_success
    clock[0] += timedelta(seconds=60)
    assert call("/queue").json()["oldest_wait"] == 0
    assert call("/score", dict(PAYMENT, payment_id="P2"), key="second").is_success
    clock[0] += timedelta(seconds=120)
    assert call(action, dict(CLAIM, action="release", revision=1)).is_success
    clock[0] += timedelta(seconds=30)
    queue = call("/queue").json()
    assert queue["waiting"] == 2
    assert queue["oldest_wait"] == 150
    assert queue["oldest_waiting_case_age"] == 210
    assert queue["cases"][0]["decision"]["deadline"] == first["deadline"]
    assert queue["cases"][0]["remaining"] == 1590


def test_handover_and_restricted_evidence(demo):
    call, _, _ = demo
    original = call("/score", PAYMENT).json()
    base = "/case/" + original["case_id"]
    assert call("/score", PAYMENT, actor="r2").status_code == 403
    assert call("/queue", actor="ingress").status_code == 403
    assert call(base+"/action", CLAIM).is_success
    assert call(base+"/action", dict(CLAIM, action="release", revision=1)).is_success
    assert call(base+"/status", actor="r2").status_code == 404
    assert call(base+"/replay", actor="r2").status_code == 404
    assert call(base+"/action", dict(CLAIM, revision=2), "r2").is_success
    assert call(base+"/action", dict(CLOSE, revision=3), "lead").status_code == 403
    assert call(base+"/action", dict(CLAIM, action="takeover", revision=3), "lead").is_success
    status = call(base+"/status", actor="lead").json()
    assert status["events"][-1]["previous_owner"] == "r2"
    assert status["decision"]["deadline"] == original["deadline"]
    assert call(base+"/action", dict(CLOSE, revision=4), "lead").is_success


@pytest.mark.parametrize("action", ["release", "takeover", "close"])
def test_stale_lead_actions_preserve_case(demo, action):
    call, _, _ = demo
    base = "/case/" + call("/score", PAYMENT).json()["case_id"]
    assert call("/queue").json()["cases"][0]["revision"] == 0
    assert call(base+"/action", CLAIM).is_success
    if action == "close":
        assert call(base+"/action", dict(CLAIM, action="takeover", revision=1), "lead").is_success
    observed = call(base+"/status", actor="lead").json()
    stale = dict(CLAIM, action=action, revision=observed["revision"])
    assert call(base+"/action", dict(stale, action="release"), "lead").is_success
    assert call(base+"/action", dict(CLAIM, revision=observed["revision"]+1), "r2").is_success
    if action == "close":
        assert call(base+"/action", dict(stale, action="takeover", revision=observed["revision"]+2), "lead").is_success
    before = call(base+"/status", actor="lead").json()
    assert before["owner"] == ("lead" if action == "close" else "r2")
    assert before["decision"]["deadline"] == observed["decision"]["deadline"]
    assert before["state"] == "claimed" and before["closed"] is None
    assert call(base+"/action", stale, "lead").status_code == 409
    assert call(base+"/status", actor="lead").json() == before


def test_concurrent_referrals_invalidate_old_revision_without_changing_owner(demo):
    call, _, _ = demo
    base = "/case/" + call("/score", PAYMENT).json()["case_id"]
    assert call(base+"/action", CLAIM).is_success
    observed = call(base+"/status").json()
    referral = dict(CLOSE, action="refer", revision=observed["revision"])
    with ThreadPoolExecutor(2) as pool:
        responses = list(pool.map(lambda _: call(base+"/action", referral), range(2)))
    assert sorted(response.status_code for response in responses) == [200, 409]
    assert call(base+"/action", dict(CLOSE, revision=observed["revision"])).status_code == 409
    status = call(base+"/status").json()
    assert status["owner"] == observed["owner"] == "r1"
    assert status["state"] == "claimed" and status["closed"] is None
    assert status["revision"] == observed["revision"] + 1
    assert [event["kind"] for event in status["events"]] == ["queued", "claim", "refer"]


def test_action_requires_strict_integer_revision(demo):
    call, _, _ = demo
    base = "/case/" + call("/score", PAYMENT).json()["case_id"]
    for body in (dict(action="claim", rationale="Review assigned"),
                 *(dict(CLAIM, revision=value) for value in ("0", 0.0, False, None))):
        assert call(base+"/action", body).status_code == 422
    assert call(base+"/action", CLAIM).is_success


@pytest.mark.parametrize("kind", ["release", "close"])
def test_receipt_confirms_action_after_queue_or_ownership_changes(demo, kind):
    call, _, service = demo
    base = "/case/" + call("/score", PAYMENT).json()["case_id"]
    assert call(base+"/action", CLAIM).is_success
    action = dict(CLOSE, action=kind, action_id="a" * 32)
    receipt_path = "/action/" + action["action_id"] + "/receipt"
    assert call(receipt_path).status_code == 404
    call(base+"/action", action)  # Simulate losing the response to the save.
    if kind == "release":
        assert call(base+"/action", dict(CLAIM, revision=2), "r2").is_success
        assert call(base+"/status").status_code == 404
    assert call("/queue").json()["cases"] == []
    before_retry = call(base+"/status", actor="lead").json()

    receipt = call(receipt_path)
    assert receipt.status_code == 200
    assert receipt.json() == {"recorded": kind}
    assert receipt.headers["cache-control"] == "no-store"
    assert Review(service.path).action_receipt(action["action_id"], "r1") == receipt.json()
    assert call(receipt_path, actor="r2").status_code == 404
    assert call(receipt_path, actor="lead").status_code == 404
    assert call(receipt_path, actor="ingress").status_code == 403
    assert call(receipt_path, actor=None).status_code == 401
    duplicate = call(base+"/action", action)
    assert duplicate.status_code == 200 and duplicate.json()["recorded"] == kind
    assert call(base+"/status", actor="lead").json() == before_retry
    assert [event["kind"] for event in before_retry["events"]].count(kind) == 1


def test_concurrent_receipt_retries_record_one_action_and_reject_mismatches(demo):
    call, _, _ = demo
    base = "/case/" + call("/score", PAYMENT).json()["case_id"]
    assert call(base+"/action", CLAIM).is_success
    referral = dict(CLOSE, action="refer", action_id="b" * 32)
    with ThreadPoolExecutor(2) as pool:
        responses = list(pool.map(lambda _: call(base+"/action", referral), range(2)))
    assert all(response.is_success and response.json()["recorded"] == "refer"
               for response in responses)
    before_conflict = call(base+"/status").json()
    assert before_conflict["revision"] == 2
    assert [event["kind"] for event in before_conflict["events"]] == ["queued", "claim", "refer"]
    for change in (dict(action="close"), dict(rationale="Different reason"), dict(revision=2)):
        assert call(base+"/action", dict(referral, **change)).status_code == 409
    other = call("/score", dict(PAYMENT, payment_id="P2"), key="other").json()
    assert call("/case/"+other["case_id"]+"/action", referral).status_code == 409
    assert call(base+"/status").json() == before_conflict


def test_action_id_requires_lowercase_hex_without_whitespace(demo):
    call, _, _ = demo
    base = "/case/" + call("/score", PAYMENT).json()["case_id"]
    for action_id in ("a" * 31, "a" * 33, "A" * 32, "g" * 32, " " + "a" * 32, False):
        assert call(base+"/action", dict(CLAIM, action_id=action_id)).status_code == 422
    assert call("/action/" + "A" * 32 + "/receipt").status_code == 404
    assert call(base+"/action", CLAIM).is_success


def test_receipt_failure_rolls_back_action(demo):
    call, _, service = demo
    base = "/case/" + call("/score", PAYMENT).json()["case_id"]
    assert call(base+"/action", CLAIM).is_success
    action = dict(CLOSE, action_id="c" * 32)
    before_failure = call(base+"/status").json()
    with closing(sqlite3.connect(service.path)) as db, db:
        db.execute("""CREATE TRIGGER fail_receipt BEFORE INSERT ON action_receipts
                    BEGIN SELECT RAISE(ABORT, 'simulated receipt failure'); END""")
    with pytest.raises(sqlite3.IntegrityError):
        call(base+"/action", action)
    assert call(base+"/status").json() == before_failure
    assert call("/action/" + action["action_id"] + "/receipt").status_code == 404


@pytest.mark.parametrize("offline", [False, True])
def test_eligible_history_keeps_microseconds_and_window_boundaries(demo, offline):
    call, _, service = demo
    service.offline = offline
    eligible = ["2020-01-01T09:00:00Z"] + ["2020-01-01T09:59:59.999900Z"] * 4
    history = ["2020-01-01T08:59:59.999999Z", *eligible,
               "2020-01-01T10:00:00Z", "2020-01-01T10:00:00.000001Z"]
    decision = call("/score", dict(PAYMENT, amount=1, history=history)).json()
    base = "/case/" + decision["case_id"]
    assert call(base+"/status").status_code == 404
    assert "eligible_history" not in call("/queue").json()["cases"][0]
    assert call(base+"/action", CLAIM).is_success
    status = call(base+"/status").json()
    assert status["evidence"]["history"] == history
    assert [datetime.fromisoformat(value) for value in status["eligible_history"]] == [
        datetime.fromisoformat(value) for value in eligible]
    assert decision["hits"] == (["SCORER_UNAVAILABLE"] if offline else ["VELOCITY"])
    assert decision["prior_count"] == (None if offline else len(eligible))
    replay = call(base+"/replay").json()
    assert replay["matches"] and replay["replay"]["prior_count"] == decision["prior_count"]


@pytest.mark.parametrize("history", [[], None])
def test_eligible_history_distinguishes_empty_from_unavailable(demo, history):
    call, _, _ = demo
    decision = call("/score", dict(PAYMENT, history=history, listed=True)).json()
    base = "/case/" + decision["case_id"]
    assert call(base+"/status", actor="lead").json()["eligible_history"] == history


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
