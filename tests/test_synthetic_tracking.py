"""Integration check for the optional local tracking environment."""
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch


class TrackingTest(unittest.TestCase):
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
