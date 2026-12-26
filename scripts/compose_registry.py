"""Container-only, fictional MLflow registry backed by a private PostgreSQL socket."""
import argparse
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from urllib.request import urlopen

from . import synthetic_rollback as rollback
from . import track_synthetic as tracker

DATABASE = "postgresql://fictional@/fictional?host=/var/run/postgresql"
LATEST = tracker.STORE / "last-rehearsal.txt"


def client():
    tracker.STORE.mkdir(parents=True, exist_ok=True)
    return tracker.MlflowClient(tracking_uri=DATABASE, registry_uri=DATABASE)


def serve(registry):
    class Status(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path != "/status":
                self.send_error(404)
                return
            try:
                registry.search_registered_models(max_results=1)
                info = {"storage": "postgresql", "scope": "fictional"}
                if LATEST.exists():
                    name = rollback.registry_name(LATEST.read_text().strip())
                    info["active_version"] = rollback.active(registry, name)
                body = json.dumps(info).encode()
            except Exception:
                self.send_error(503)
                return
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, format, *args):
            pass

    HTTPServer(("127.0.0.1", 8080), Status).serve_forever()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["serve", "train", "verify", "status"])
    args = parser.parse_args()
    if args.action == "status":
        with urlopen("http://127.0.0.1:8080/status", timeout=5) as response:
            print(response.read().decode())
        return
    registry = client()
    if args.action == "serve":
        serve(registry)
        return
    if args.action == "train":
        result = rollback.rehearse(registry)
        pending = LATEST.with_suffix("." + result["rehearsal"] + ".tmp")
        pending.write_text(result["rehearsal"])
        pending.replace(LATEST)
    else:
        key = LATEST.read_text().strip()
        result = rollback.status(registry, key)
        name = rollback.registry_name(key)
        if (result["active_version"] != "1"
                or registry.get_registered_model(name).tags.get("rollback_verified") != "true"
                or registry.get_model_version(name, "2").tags.get("rehearsal_alert") != "amount_drift"):
            raise RuntimeError("Incomplete fictional recovery")
        rollback.inspect_version(registry, name, "2")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
