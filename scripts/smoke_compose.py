"""Check the HTTP entry point and a separate fictional persistence fixture."""
import argparse
from datetime import UTC, datetime
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import urlopen


def check_case(restart):
    from src.serving.review import Payment, Review

    directory = Path("data/private")
    path = directory / "smoke.sqlite3"
    marker = directory / "smoke-decision.txt"
    if restart and not (path.is_file() and marker.is_file()):
        raise RuntimeError("Missing pre-restart fictional case")
    service = Review(path, lambda: datetime(2020, 1, 1, 10, tzinfo=UTC))
    payment = Payment(synthetic=True, payment_id="restart", customer="demo",
                      currency="UGX", amount=60000, start="2020-01-01T10:00:00Z",
                      history=["2020-01-01T09:00:00Z", "2020-01-01T09:20:00Z",
                               "2020-01-01T09:59:00Z"])
    decision = service.score("restart", payment)
    if marker.exists() and marker.read_text() != decision["decision_id"]:
        raise RuntimeError("Fictional decision changed")
    if decision["score"] != 80 or not service.case(decision["case_id"], "lead", replay=True)["matches"]:
        raise RuntimeError("Fictional replay failed")
    if not marker.exists():
        marker.write_text(decision["decision_id"])
    print("Fictional case and replay verified.")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--case", action="store_true")
    parser.add_argument("--restart", action="store_true")
    args = parser.parse_args()
    base = "http://127.0.0.1:8000"
    with urlopen(base + "/", timeout=3) as response:
        if b'data-service="local"' not in response.read():
            raise RuntimeError("Connected dashboard missing")
    with urlopen(base + "/health", timeout=3) as response:
        if response.status != 200 or b'"ok"' not in response.read():
            raise RuntimeError("Health endpoint check failed")
    with urlopen(base + "/docs", timeout=3) as response:
        if response.status != 200 or b"Fictional demo only" not in response.read():
            raise RuntimeError("Docs endpoint check failed")
    try:
        with urlopen(base + "/queue", timeout=3):
            raise RuntimeError("Anonymous queue access unexpectedly succeeded")
    except HTTPError as exc:
        if exc.code != 401:
            raise
    print("Dashboard, health, docs available. Anonymous queue access rejected.")
    if args.case or args.restart:
        check_case(args.restart)


if __name__ == "__main__":
    main()
