"""Record and verify fictional training checks in a project-local MLflow store."""
import argparse
from hashlib import sha256
from importlib.metadata import version
import json
import os
from pathlib import Path
import platform
from tempfile import TemporaryDirectory

os.environ["MLFLOW_ENABLE_TELEMETRY"] = "false"
os.environ["MLFLOW_ENABLE_ASYNC_LOGGING"] = "false"
from mlflow.tracking import MlflowClient

from . import check_synthetic_training as training
from .xente_policy import models

ROOT = Path(__file__).resolve().parents[1]
STORE = ROOT / "data" / "synthetic_tracking"
EXPERIMENT = "fictional-payment-training"
FILES = ["scripts/track_synthetic.py", "scripts/check_synthetic_training.py",
         "scripts/xente_quality.py", "scripts/xente_policy.py", "scripts/xente_ranking.py",
         "requirements-ranking.txt", "requirements-tracking.txt"]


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
    return report


def record(client, experiment_id):
    run_id = client.create_run(experiment_id, tags={"scope": "fictional only"}).info.run_id
    try:
        settings = models()
        params = dict(seed=str(training.SEED), start=training.START.isoformat(),
                      cutoff=training.CUTOFF.isoformat(), python=platform.python_version(),
                      models=",".join(settings), mlflow=version("mlflow-skinny"))
        for key, value in params.items():
            client.log_param(run_id, key, value)
        results = training.main()
        for key, value in results.items():
            client.log_metric(run_id, key, value)
        packages = {name: version(name) for name in ("numpy", "pandas", "scipy",
                    "scikit-learn", "lightgbm", "mlflow-skinny", "SQLAlchemy", "alembic")}
        report = dict(packages=packages, run_id=run_id, parameters=params, metrics=results,
                      scope="Fictional checks only. No estimate of fraud detection accuracy.",
                      model_settings={name: model.get_params() for name, model in settings.items()},
                      source_sha256={name: sha256((ROOT / name).read_bytes()).hexdigest()
                                     for name in FILES})
        report["model_settings"]["logistic"] = settings["logistic"].steps[-1][1].get_params()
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--latest", action="store_true", help="Verify the last successful run")
    args = parser.parse_args()
    STORE.mkdir(parents=True, exist_ok=True)
    client = MlflowClient(tracking_uri="sqlite:///" + (STORE / "runs.db").as_posix())
    experiment = client.get_experiment_by_name(EXPERIMENT)
    location = (STORE / "artifacts").as_uri()
    if experiment and experiment.artifact_location.rstrip("/") != location:
        raise ValueError("Unexpected artifact location")
    if args.latest:
        runs = client.search_runs([experiment.experiment_id], "attributes.status = 'FINISHED'",
                                  max_results=1, order_by=["attributes.start_time DESC"]) if experiment else []
        if not runs:
            raise SystemExit("No successful fictional runs found")
        run_id = runs[0].info.run_id
    else:
        experiment_id = (experiment.experiment_id if experiment else
                         client.create_experiment(EXPERIMENT, artifact_location=location))
        run_id = record(client, experiment_id)
    print(json.dumps(verify(client, run_id), indent=2))


if __name__ == "__main__":
    main()
