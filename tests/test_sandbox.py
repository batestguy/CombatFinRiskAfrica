"""Tests for per-visitor isolated fictional sandbox (Stage 7 free-tier backend)."""

from pathlib import Path
from tempfile import TemporaryDirectory

from starlette.testclient import TestClient

from src.serving.sandbox import SESSION_HEADER, create_sandbox_app


def _html():
    return '<html data-service="offline"><head><meta content="connect-src \'none\'"></head><body><header>H</header></body></html>'


def test_sandbox_health_docs_and_anonymous_denied():
    with TemporaryDirectory() as tmp:
        client = TestClient(create_sandbox_app(_html, Path(tmp)))
        assert client.get("/health").json() == {
            "status": "ok",
            "mode": "fictional-sandbox",
            "service": "payment-review",
            "isolation": "per-visitor-sqlite",
        }
        docs = client.get("/docs")
        assert docs.status_code == 200
        assert "/sandbox/session" in docs.text
        home = client.get("/")
        assert home.status_code == 200
        assert 'data-service="local"' in home.text
        assert "sbStartR1" in home.text
        assert client.get("/queue").status_code == 401


def test_sandbox_isolation_replay_brief_and_reset():
    with TemporaryDirectory() as tmp:
        client = TestClient(create_sandbox_app(_html, Path(tmp)))
        a = client.post("/sandbox/session").json()
        b = client.post("/sandbox/session").json()
        assert a["cases"] == 5 and b["cases"] == 5
        assert a["session_id"] != b["session_id"]

        ha = {SESSION_HEADER: a["session_id"], "Authorization": "Bearer " + a["tokens"]["r1"]}
        hb = {SESSION_HEADER: b["session_id"], "Authorization": "Bearer " + b["tokens"]["r1"]}
        cross = {SESSION_HEADER: b["session_id"], "Authorization": "Bearer " + a["tokens"]["r1"]}

        # Cross-session token rejected.
        assert client.get("/queue", headers=cross).status_code == 401

        qa = client.get("/queue", headers=ha).json()
        qb = client.get("/queue", headers=hb).json()
        assert len(qa["cases"]) == 5 and len(qb["cases"]) == 5
        claimed = next(c for c in qa["cases"] if c["owner"] == "r1")
        cid = claimed["decision"]["case_id"]

        replay = client.get(f"/case/{cid}/replay", headers=ha)
        assert replay.status_code == 200
        assert replay.json()["matches"] is True

        brief = client.get(f"/case/{cid}/brief", headers=ha)
        assert brief.status_code == 200
        assert brief.json()["status"] == "human review required"

        # Mutate session A (close its claimed case) -> session B must stay at 5 open cases.
        close = client.post(
            f"/case/{cid}/action",
            headers=ha,
            json={"action": "close", "rationale": "Checked fictional receipts", "revision": claimed["revision"]},
        )
        assert close.status_code == 200
        assert len(client.get("/queue", headers=ha).json()["cases"]) == 4
        assert len(client.get("/queue", headers=hb).json()["cases"]) == 5

        # Reset session A restores 5 cases.
        reset_a = client.post("/sandbox/reset", headers=ha)
        assert reset_a.status_code == 200
        assert len(client.get("/queue", headers=ha).json()["cases"]) == 5


def test_sandbox_max_session_eviction():
    with TemporaryDirectory() as tmp:
        client = TestClient(create_sandbox_app(_html, Path(tmp), max_sessions=2))
        s1 = client.post("/sandbox/session").json()
        s2 = client.post("/sandbox/session").json()
        s3 = client.post("/sandbox/session").json()
        # s1 evicted; s2 and s3 alive.
        assert client.get("/queue", headers={SESSION_HEADER: s1["session_id"], "Authorization": "Bearer " + s1["tokens"]["r1"]}).status_code == 401
        assert client.get("/queue", headers={SESSION_HEADER: s2["session_id"], "Authorization": "Bearer " + s2["tokens"]["r1"]}).status_code == 200
        assert client.get("/queue", headers={SESSION_HEADER: s3["session_id"], "Authorization": "Bearer " + s3["tokens"]["r1"]}).status_code == 200
