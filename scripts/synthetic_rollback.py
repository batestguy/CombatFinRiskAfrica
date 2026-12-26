"""Rehearse version switching in a dedicated, local fictional MLflow registry."""
import argparse
from hashlib import sha256
import json
from uuid import uuid4, UUID

from . import track_synthetic as tracker
from . import synthetic_handoff as handoff


def local_client():
    tracker.STORE.mkdir(parents=True, exist_ok=True)
    uri = "sqlite:///" + (tracker.STORE / "runs.db").as_posix()
    return tracker.MlflowClient(tracking_uri=uri, registry_uri=uri)


def registry_name(drill):
    return "fictional-payment-rehearsal-" + UUID(drill).hex


def fingerprint(fixture):
    return sha256(json.dumps(fixture, sort_keys=True, allow_nan=False).encode()).hexdigest()


def register(client, name, role):
    pair = tracker.workflow(client, rehearsal_role=role)
    training = pair["training"]
    run_id = training["run_id"]
    digest = training["parameters"]["model_sha256"]
    path = tracker.model_path(run_id)
    fixture = handoff.predictions(handoff.load(path, digest, run_id))
    version = client.create_model_version(
        name, source=path.as_uri(), run_id=run_id,
        tags={"role": role, "model_sha256": digest, "fixture_sha256": fingerprint(fixture),
              "monitoring_run": pair["monitoring"]["run_id"]})
    return str(version.version)


def inspect_version(client, name, version):
    item = client.get_model_version(name, version)
    path = tracker.model_path(item.run_id)
    if item.status != "READY" or item.source != path.as_uri():
        raise ValueError("Unexpected version status or source")
    monitoring = tracker.verify(client, item.tags["monitoring_run"])
    training = tracker.linked_training(client, monitoring)
    params = training["parameters"]
    if (training["run_id"] != item.run_id or params["rehearsal_role"] != item.tags["role"]
            or params["model_sha256"] != item.tags["model_sha256"]):
        raise ValueError("Version does not match its training and monitoring records")
    model = handoff.load(path, params["model_sha256"], item.run_id)
    fixture = handoff.predictions(model)
    if fingerprint(fixture) != item.tags["fixture_sha256"]:
        raise ValueError("Version failed fictional fixture replay")
    return fixture, monitoring["metrics"]["drift.amount"]


def active(client, name):
    return str(client.get_model_version_by_alias(name, "active").version)


def switch(client, name, target):
    # Validate the target before touching the current pointer.
    inspect_version(client, name, target)
    client.set_registered_model_alias(name, "active", target)
    if active(client, name) != target:
        raise ValueError("Unexpected active version")


def restore(client, drill):
    name = registry_name(drill)
    baseline = client.get_model_version(name, "1")
    if baseline.tags["role"] != "baseline":
        raise ValueError("Unexpected baseline role")
    switch(client, name, "1")


def status(client, drill):
    name = registry_name(drill)
    version = active(client, name)
    fixture, drift = inspect_version(client, name, version)
    return dict(rehearsal=drill, active_version=version, payments=len(fixture["scores"]),
                reviews=len(fixture["reviews"]), amount_drift=drift,
                fixture_verified=True, scope="Fictional local rehearsal only")


def rehearse(client):
    drill = uuid4().hex
    name = registry_name(drill)
    client.create_registered_model(name, tags={"scope": "fictional only"})
    try:
        baseline = register(client, name, "baseline")
        if baseline != "1":
            raise ValueError("Expected a new rehearsal registry entry")
        switch(client, name, baseline)
        original, _ = inspect_version(client, name, active(client, name))
        candidate = register(client, name, "candidate")
        try:
            switch(client, name, candidate)
            changed, drift = inspect_version(client, name, active(client, name))
            if changed["scores"] == original["scores"] or drift <= 0.1:
                raise ValueError("Expected changed scores and the injected amount shift")
            client.set_model_version_tag(name, candidate, "rehearsal_alert", "amount_drift")
        finally:
            restore(client, drill)
        restored, _ = inspect_version(client, name, active(client, name))
        comparison = handoff.compare(original, restored)
        client.set_registered_model_tag(name, "rollback_verified", "true")
        return dict(status(client, drill), alert_version=candidate, alert_amount_drift=drift,
                    rollback=comparison)
    except Exception as exc:
        raise RuntimeError(f"Rehearsal {drill} failed. Check its active version.") from exc


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    options = parser.add_mutually_exclusive_group()
    options.add_argument("--status", metavar="ID", help="Verify the active fictional version")
    options.add_argument("--restore", metavar="ID", help="Verify and restore the original version")
    args = parser.parse_args()
    client = local_client()
    if args.restore:
        restore(client, args.restore)
    drill = args.status or args.restore
    print(json.dumps(status(client, drill) if drill else rehearse(client), indent=2))


if __name__ == "__main__":
    main()
