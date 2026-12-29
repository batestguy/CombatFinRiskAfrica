"""Tests for Stage 7 health, API docs, gated reset, and restart persistence."""

from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryDirectory

from starlette.testclient import TestClient

from src.serving.api import create_app
from src.serving.review import Payment, Review


def _sample_payment(payment_id="S7-P1"):
    return Payment(
        synthetic=True,
        payment_id=payment_id,
        customer="CUST-DEMO",
        currency="UGX",
        amount=60000,
        start="2026-01-14T10:00:00Z",
        history=[
            "2026-01-14T09:10:00Z",
            "2026-01-14T09:20:00Z",
            "2026-01-14T09:30:00Z",
        ],
    )


def test_health_docs_and_auth_boundaries(monkeypatch):
    monkeypatch.delenv("DEMO_ALLOW_RESET", raising=False)
    creds = {"r1": "k-r1", "lead": "k-lead", "ingress": "k-in"}
    with TemporaryDirectory() as folder:
        service = Review(Path(folder) / "demo.db", lambda: datetime(2026, 1, 14, 10, 5, tzinfo=UTC))
        client = TestClient(create_app(service, creds))

        health = client.get("/health")
        assert health.status_code == 200
        assert health.json() == {
            "status": "ok",
            "mode": "fictional-demo",
            "service": "payment-review",
        }
        assert health.headers["cache-control"] == "no-store"

        docs = client.get("/docs")
        assert docs.status_code == 200
        assert "Fictional demo only" in docs.text
        assert "default-src 'none'" in docs.headers["content-security-policy"]

        assert client.get("/queue").status_code == 401
        assert client.post("/admin/reset").status_code == 401
        # Disabled by default even for lead.
        assert client.post("/admin/reset", headers={"Authorization": "Bearer k-lead"}).status_code == 403

        # Score idempotently, then verify reset gating.
        body = _sample_payment().model_dump_json()
        first = client.post(
            "/score",
            content=body,
            headers={"Authorization": "Bearer k-in", "Idempotency-Key": "retry-1", "Content-Type": "application/json"},
        )
        assert first.status_code == 200
        cid = first.json()["case_id"]
        second = client.post(
            "/score",
            content=body,
            headers={"Authorization": "Bearer k-in", "Idempotency-Key": "retry-1", "Content-Type": "application/json"},
        )
        assert second.status_code == 200
        assert second.json()["case_id"] == cid

        monkeypatch.setenv("DEMO_ALLOW_RESET", "1")
        assert client.post("/admin/reset", headers={"Authorization": "Bearer k-r1"}).status_code == 403
        assert client.post("/admin/reset", headers={"Authorization": "Bearer k-in"}).status_code == 403
        reset = client.post("/admin/reset", headers={"Authorization": "Bearer k-lead"})
        assert reset.status_code == 200
        assert reset.json() == {"reset": True, "demo": True}
        queue = client.get("/queue", headers={"Authorization": "Bearer k-lead"})
        assert queue.status_code == 200
        assert queue.json()["cases"] == []


def test_sqlite_persistence_across_restart():
    with TemporaryDirectory() as folder:
        db_path = Path(folder) / "persist.db"
        now = datetime(2026, 1, 14, 10, 5, tzinfo=UTC)
        first_service = Review(db_path, lambda: now)
        cid = first_service.score("k1", _sample_payment("RESTART-1"))["case_id"]

        restarted_service = Review(db_path, lambda: now)
        queue = restarted_service.queue("lead")
        assert len(queue["cases"]) == 1
        assert queue["cases"][0]["decision"]["case_id"] == cid
        replay = restarted_service.case(cid, "lead", replay=True)
        assert replay["matches"] is True
