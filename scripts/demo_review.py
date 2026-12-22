"""Run a disposable, offline payment review through the local API."""
from datetime import UTC, datetime, timedelta
from pathlib import Path
from secrets import token_urlsafe
from tempfile import TemporaryDirectory

from starlette.testclient import TestClient

from src.serving.api import create_app
from src.serving.review import Review


def main():
    now = datetime(2020, 1, 1, 10, tzinfo=UTC)
    roles = {name: token_urlsafe() for name in ("ingress", "r1", "r2", "lead")}
    payment = dict(synthetic=True, payment_id="P1", customer="demo",
                   currency="UGX", amount=60000, start=now.isoformat(),
                   history=[(now-timedelta(minutes=n)).isoformat() for n in (60, 40, 1)])
    with TemporaryDirectory() as directory:
        service = Review(Path(directory)/"demo.db", lambda: now)
        with TestClient(create_app(service, roles)) as client:
            def send(path, data=None, role="r1"):
                headers = {"Authorization": "Bearer "+roles[role], "Idempotency-Key": "K1"}
                response = (client.get(path, headers=headers) if data is None
                            else client.post(path, json=data, headers=headers))
                response.raise_for_status()
                return response.json()

            decision = send("/score", payment, "ingress")
            base = "/case/" + decision["case_id"]
            print("SYNTHETIC DEMO |", decision["score"], decision["reasons"], decision["hits"])
            queue = send("/queue")
            print("Waiting:", queue["waiting"])
            now += timedelta(minutes=5)
            send(base+"/action", dict(action="claim", rationale="Review receipts",
                                       revision=queue["cases"][0]["revision"]))
            status = send(base+"/status")
            print("Seconds remaining:", status["remaining"])
            now += timedelta(minutes=7)
            send(base+"/action", dict(action="close", rationale="Verified synthetic receipts",
                                       revision=status["revision"]))
            print("Disposition:", send(base+"/status")["state"])
            print("Retry unchanged:", send("/score", payment, "ingress") == decision)
            print("Replay matches:", send(base+"/replay")["matches"])


if __name__ == "__main__":
    main()
