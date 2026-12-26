"""Integration check for the optional local tracking environment."""
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch


class TrackingTest(unittest.TestCase):
    def test_workflow_order_failure_and_recovery(self):
        from importlib.util import find_spec
        if not all(find_spec(name) for name in ("mlflow", "evidently")):
            self.skipTest("Requires both tracking and monitoring dependencies")
        from scripts import track_synthetic as tracker

        with TemporaryDirectory(ignore_cleanup_errors=True) as folder, patch.object(
            tracker, "STORE", Path(folder)
        ):
            client = tracker.MlflowClient(tracking_uri="sqlite:///" + (Path(folder) / "runs.db").as_posix())
            with patch.object(tracker, "training_report", side_effect=ValueError("fixture")):
                with self.assertRaisesRegex(RuntimeError, "Training failed"):
                    tracker.workflow(client)
            self.assertIsNone(client.get_experiment_by_name(tracker.MONITORING))
            with patch("scripts.monitor_synthetic.models", side_effect=AssertionError("refit")):
                pair = tracker.workflow(client)
            check = pair["training"]["handoff"]
            self.assertEqual((check["payments"], check["reviews"]), (1344, 140))
            self.assertTrue(check["rankings_match"] and check["reviews_match"])
            self.assertLessEqual(check["max_absolute_error"], 1e-12)
            digest = pair["training"]["parameters"]["model_sha256"]
            self.assertEqual(digest, pair["monitoring"]["parameters"]["model_sha256"])
            self.assertTrue(pair["saved_model_verified"])
            path = tracker.model_path(pair["training"]["run_id"])
            raw = path.read_bytes()
            path.write_bytes(raw + b" ")
            with self.assertRaisesRegex(ValueError, "Changed fictional model"):
                tracker.run_stage(client, monitoring=True, latest=True)
            path.write_bytes(raw)
            self.assertEqual(pair["training"]["run_id"],
                             pair["monitoring"]["parameters"]["training_run_id"])
            with patch.object(tracker, "monitoring_report", side_effect=ValueError("fixture")):
                with self.assertRaisesRegex(RuntimeError, "Monitoring failed"):
                    tracker.workflow(client)
            standalone = tracker.run_stage(client, monitoring=True)
            self.assertNotEqual(standalone["run_id"], pair["monitoring"]["run_id"])
            self.assertEqual(tracker.workflow(client, latest=True), pair)
            training_id = pair["training"]["run_id"]
            handoff = tracker.synthetic_handoff
            with self.assertRaisesRegex(ValueError, "Incompatible training run"):
                handoff.load(path, digest, "different-run")
            model = handoff.load(path, digest, training_id)
            from scripts.xente_policy import separate
            _, features, _ = separate(handoff.payments())
            with self.assertRaisesRegex(ValueError, "schema"):
                model.predict_proba(features.iloc[:, ::-1])
            features.iloc[0, 0] = float("nan")
            with self.assertRaisesRegex(ValueError, "Nonfinite"):
                model.predict_proba(features)
            path.write_bytes(raw + b" ")
            with self.assertRaisesRegex(ValueError, "Changed fictional model"):
                tracker.workflow(client, latest=True)
            path.unlink()
            with self.assertRaises(FileNotFoundError):
                tracker.workflow(client, latest=True)
            path.write_bytes(raw)
            client.set_tag(training_id, "summary_sha256", "changed")
            with self.assertRaisesRegex(ValueError, "Saved results differ"):
                tracker.workflow(client, latest=True)

    def test_monitoring_history(self):
        from importlib.util import find_spec
        if not all(find_spec(name) for name in ("mlflow", "evidently")):
            self.skipTest("Requires both tracking and monitoring dependencies")
        from scripts import monitor_synthetic, track_synthetic as tracker

        def invoke(*args):
            with patch("sys.argv", ["track", *args]), redirect_stdout(StringIO()) as output:
                tracker.main()
                return json.loads(output.getvalue())

        with TemporaryDirectory(ignore_cleanup_errors=True) as folder, patch.object(
            tracker, "STORE", Path(folder)
        ):
            first = invoke("--monitoring")
            metrics = first["metrics"]
            self.assertEqual(metrics["reference.pending"], 192)
            self.assertEqual(metrics["current.model.mature_reviews"], 50)
            self.assertEqual(metrics["current.amount.recall"], 50 / 288)
            self.assertEqual(metrics["current.median_ugx"], 2 * metrics["reference.median_ugx"])
            self.assertGreater(metrics["drift.amount"], 0.1)
            self.assertIn("drift.model", metrics)
            with self.assertRaisesRegex(SystemExit, "No successful"):
                invoke("--latest")
            with patch.object(monitor_synthetic, "rehearse", side_effect=ValueError("fixture")):
                with self.assertRaisesRegex(ValueError, "fixture"):
                    invoke("--monitoring")
                self.assertEqual(invoke("--monitoring", "--latest"), first)
            client = tracker.MlflowClient(tracking_uri="sqlite:///" + (Path(folder) / "runs.db").as_posix())
            experiment = client.get_experiment_by_name(tracker.MONITORING)
            self.assertCountEqual([r.info.status for r in client.search_runs([experiment.experiment_id])],
                                  ["FINISHED", "FAILED"])
            path = next(Path(folder).rglob("summary.json"))
            first["monitoring"]["weeks"][0]["pending"] = 0
            path.write_text(json.dumps(first), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Saved results differ"):
                invoke("--monitoring", "--latest")

    def test_failed_run_and_modified_summary(self):
        try:
            from scripts import track_synthetic as tracker
        except ModuleNotFoundError as exc:
            if exc.name == "mlflow":
                self.skipTest("Requires requirements-tracking.txt")
            raise
        with TemporaryDirectory(ignore_cleanup_errors=True) as folder, patch.object(
            tracker, "STORE", Path(folder)
        ), patch("sys.argv", ["track"]), redirect_stdout(StringIO()) as output:
            tracker.main()
            run_id = json.loads(output.getvalue())["run_id"]
            with patch.object(tracker.training, "main", side_effect=ValueError("fixture")):
                with self.assertRaisesRegex(ValueError, "fixture"):
                    tracker.main()
            client = tracker.MlflowClient(tracking_uri="sqlite:///" + (Path(folder) / "runs.db").as_posix())
            experiment = client.get_experiment_by_name(tracker.EXPERIMENT)
            runs = client.search_runs([experiment.experiment_id])
            self.assertCountEqual([r.info.status for r in runs], ["FINISHED", "FAILED"])
            with patch("sys.argv", ["track", "--latest"]), redirect_stdout(StringIO()) as latest:
                tracker.main()
                self.assertEqual(json.loads(latest.getvalue())["run_id"], run_id)
                summary = next(Path(folder).rglob("summary.json"))
                summary.write_text("{}", encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "Saved results differ"):
                    tracker.main()


if __name__ == "__main__":
    unittest.main()
