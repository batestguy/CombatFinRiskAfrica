"""Record and verify fictional training and monitoring in a local MLflow store."""
import argparse
from hashlib import sha256
from importlib.metadata import version
import json
import os
from pathlib import Path
import platform
from tempfile import TemporaryDirectory
from uuid import uuid4

os.environ["MLFLOW_ENABLE_TELEMETRY"] = "false"
os.environ["MLFLOW_ENABLE_ASYNC_LOGGING"] = "false"
from mlflow.tracking import MlflowClient

from . import check_synthetic_training as training, synthetic_handoff
from .xente_policy import models

ROOT = Path(__file__).resolve().parents[1]
STORE = ROOT / "data" / "synthetic_tracking"
EXPERIMENT = "fictional-payment-training"
MONITORING = "fictional-payment-monitoring"
FILES = ["scripts/track_synthetic.py", "scripts/check_synthetic_training.py",
         "scripts/synthetic_handoff.py", "scripts/monitor_synthetic.py",
         "scripts/xente_quality.py", "scripts/xente_policy.py", "scripts/xente_ranking.py",
         "requirements-ranking.txt", "requirements-tracking.txt"]


def model_path(run_id):
    return STORE / "artifacts" / run_id / "artifacts" / "logistic.json"


def verify(client, run_id, expected=None):
    run = client.get_run(run_id)
    if expected is None and run.info.status != "FINISHED":
        raise ValueError("Run did not finish successfully")
    if run.info.artifact_uri.rstrip("/") != (STORE / "artifacts" / run_id / "artifacts").as_uri():
        raise ValueError("Unexpected run artifact location")
    with TemporaryDirectory() as folder:
        path = client.download_artifacts(run_id, "summary.json", folder)
        raw = Path(path).read_bytes()
    report = json.loads(raw)
    if (sha256(raw).hexdigest() != run.data.tags["summary_sha256"]
            or report["run_id"] != run_id or report["metrics"] != run.data.metrics
            or report["parameters"] != run.data.params
            or (expected is not None and report != expected)):
        raise ValueError("Saved results differ from the run record")
    if "handoff" in report:
        synthetic_handoff.load(model_path(run_id), report["parameters"]["model_sha256"], run_id)
    return report


def monitoring_report(links):
    from .monitor_synthetic import rehearse

    model = None
    if "training_run_id" in links:
        training_id = links["training_run_id"]
        model = synthetic_handoff.load(model_path(training_id), links["model_sha256"], training_id)
    summary = rehearse(model=model)
    params = {key: str(summary[key]) for key in (
        "seed", "delay_hours", "daily_slots", "training_before_utc", "model")}
    metrics = {}
    for period, week in zip(("reference", "current"), summary["weeks"], strict=True):
        params[f"{period}_as_of_utc"] = week["as_of_utc"]
        for key, value in week.items():
            if key == "as_of_utc":
                continue
            if isinstance(value, dict):
                for measure, number in value.items():
                    if number is not None:
                        metrics[f"{period}.{key}.{measure}"] = number
            else:
                metrics[f"{period}.{key}"] = value
    for column in ("amount", "model"):
        drift, = [item for item in summary["drift"]
                  if f"column={column}," in item["metric_id"]]
        params[f"{column}_drift_method"] = drift["metric_id"]
        metrics[f"drift.{column}"] = drift["value"]
    return params, metrics, {"monitoring": summary}


def training_report(client, run_id, paired, candidate=False):
    def factory():
        settings = models()
        if candidate:
            settings["logistic"].steps[-1][1].set_params(C=0.01)
        return settings

    settings = factory()
    params = dict(seed=str(training.SEED), start=training.START.isoformat(),
                  cutoff=training.CUTOFF.isoformat(), models=",".join(settings))
    model_settings = {name: model.get_params() for name, model in settings.items()}
    model_settings["logistic"] = settings["logistic"].steps[-1][1].get_params()
    detail = {"model_settings": model_settings}
    results = training.main(settings if paired else None, factory)
    if paired:
        model = settings["logistic"]
        raw = synthetic_handoff.encode(model, run_id)
        digest = sha256(raw).hexdigest()
        with TemporaryDirectory() as folder:
            path = Path(folder) / "logistic.json"
            path.write_bytes(raw)
            client.log_artifact(run_id, str(path))
        params["model_sha256"] = digest
        detail["handoff"] = synthetic_handoff.check_reload(model, model_path(run_id), digest, run_id)
    return params, results, detail


def record(client, experiment_id, monitoring=False, links=None):
    links = links or {}
    run_id = client.create_run(experiment_id, tags={"scope": "fictional only", **links}).info.run_id
    try:
        params, results, detail = (monitoring_report(links) if monitoring else
                                   training_report(client, run_id, bool(links),
                                                   links.get("rehearsal_role") == "candidate"))
        params.update(links)
        params.update(python=platform.python_version(), mlflow=version("mlflow-skinny"))
        for key, value in params.items():
            client.log_param(run_id, key, value)
        for key, value in results.items():
            client.log_metric(run_id, key, value)
        packages = {name: version(name) for name in ("numpy", "pandas", "scipy",
                    "scikit-learn", "lightgbm", "mlflow-skinny", "SQLAlchemy", "alembic")}
        files = FILES.copy()
        if "rehearsal_role" in links:
            files.append("scripts/synthetic_rollback.py")
        if monitoring:
            files.append("requirements-monitoring.txt")
            packages["evidently"] = version("evidently")
        report = dict(packages=packages, run_id=run_id, parameters=params, metrics=results,
                      scope="Fictional checks only. No estimate of fraud detection accuracy.",
                      **detail,
                      source_sha256={name: sha256((ROOT / name).read_bytes()).hexdigest()
                                     for name in files})
        raw = json.dumps(report, indent=2, sort_keys=True, allow_nan=False).encode()
        with TemporaryDirectory() as folder:
            path = Path(folder) / "summary.json"
            path.write_bytes(raw)
            client.log_artifact(run_id, str(path))
        client.set_tag(run_id, "summary_sha256", sha256(raw).hexdigest())
        verify(client, run_id, report)
    except BaseException:
        client.set_terminated(run_id, status="FAILED")
        raise
    client.set_terminated(run_id, status="FINISHED")
    return run_id


def run_stage(client, monitoring=False, latest=False, links=None, paired=False):
    name = MONITORING if monitoring else EXPERIMENT
    experiment = client.get_experiment_by_name(name)
    location = (STORE / "artifacts").as_uri()
    if experiment and experiment.artifact_location.rstrip("/") != location:
        raise ValueError("Unexpected artifact location")
    if latest:
        query = "attributes.status = 'FINISHED'"
        if paired:
            query += " AND tags.training_run_id LIKE '%'"
        run_id = None
        token = None
        while experiment:
            runs = client.search_runs([experiment.experiment_id], query, max_results=50,
                                      order_by=["attributes.start_time DESC"], page_token=token)
            run_id = next((run.info.run_id for run in runs
                           if "rehearsal_role" not in run.data.tags), None)
            token = runs.token
            if run_id or not token:
                break
        if not run_id:
            raise SystemExit("No successful fictional runs found")
    else:
        experiment_id = (experiment.experiment_id if experiment else
                         client.create_experiment(name, artifact_location=location))
        run_id = record(client, experiment_id, monitoring, links)
    report = verify(client, run_id)
    if latest and monitoring and not paired and "training_run_id" in report["parameters"]:
        linked_training(client, report)
    return report


def linked_training(client, monitoring):
    params = monitoring["parameters"]
    training_id = params["training_run_id"]
    experiment = client.get_experiment_by_name(EXPERIMENT)
    if not experiment or client.get_run(training_id).info.experiment_id != experiment.experiment_id:
        raise ValueError("Linked run is outside the training experiment")
    trained = verify(client, training_id)
    if (params["workflow_id"] != trained["parameters"]["workflow_id"]
            or params.get("model_sha256") != trained["parameters"].get("model_sha256")
            or ("model_sha256" in params) != ("handoff" in trained)):
        raise ValueError("Training and monitoring records do not match")
    return trained


def workflow(client, latest=False, rehearsal_role=None):
    if latest:
        monitoring = run_stage(client, monitoring=True, latest=True, paired=True)
        trained = linked_training(client, monitoring)
    else:
        links = {"workflow_id": uuid4().hex}
        if rehearsal_role:
            links["rehearsal_role"] = rehearsal_role
        try:
            trained = run_stage(client, links=links)
        except Exception as exc:
            raise RuntimeError("Training failed. Monitoring was skipped.") from exc
        try:
            monitoring = run_stage(client, monitoring=True,
                                   links={**links, "training_run_id": trained["run_id"],
                                          "model_sha256": trained["parameters"]["model_sha256"]})
        except Exception as exc:
            raise RuntimeError(f"Monitoring failed after training run {trained['run_id']}") from exc
    workflow_id = trained["parameters"]["workflow_id"]
    if (monitoring["parameters"].get("model_sha256") != trained["parameters"].get("model_sha256")
            or monitoring["parameters"]["workflow_id"] != workflow_id
            or monitoring["parameters"]["training_run_id"] != trained["run_id"]):
        raise ValueError("Training and monitoring records do not match")
    return dict(workflow_id=workflow_id, training=trained, monitoring=monitoring,
                saved_model_verified="handoff" in trained)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--latest", action="store_true", help="Verify the last successful run")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--monitoring", action="store_true", help="Use the fictional monitoring experiment")
    mode.add_argument("--workflow", action="store_true", help="Run training then monitoring as a pair")
    args = parser.parse_args()
    STORE.mkdir(parents=True, exist_ok=True)
    client = MlflowClient(tracking_uri="sqlite:///" + (STORE / "runs.db").as_posix())
    result = (workflow(client, args.latest) if args.workflow
              else run_stage(client, args.monitoring, args.latest))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
