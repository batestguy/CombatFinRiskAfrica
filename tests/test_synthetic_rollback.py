"""Exercise the fictional registry in a disposable local database."""
from importlib.util import find_spec
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch


class RollbackTest(unittest.TestCase):
    def test_restore_checks_before_switching(self):
        if not all(find_spec(name) for name in ("mlflow", "evidently")):
            self.skipTest("Requires tracking and monitoring dependencies")
        from scripts import synthetic_rollback as drill
        with TemporaryDirectory(ignore_cleanup_errors=True) as folder, patch.object(
            drill.tracker, "STORE", Path(folder)
        ):
            client = drill.local_client()
            result = drill.rehearse(client)
            key = result["rehearsal"]
            name = drill.registry_name(key)
            self.assertEqual(result["active_version"], "1")
            self.assertEqual(result["alert_version"], "2")
            for monitoring in (True, False):
                with self.assertRaisesRegex(SystemExit, "No successful"):
                    drill.tracker.run_stage(client, monitoring=monitoring, latest=True)
            with self.assertRaisesRegex(SystemExit, "No successful"):
                drill.tracker.workflow(client, latest=True)
            self.assertGreater(result["alert_amount_drift"], 0.1)
            self.assertEqual(result["rollback"]["max_absolute_error"], 0)
            self.assertEqual((result["payments"], result["reviews"]), (1344, 140))
            self.assertEqual(client.get_model_version(name, "2").tags["rehearsal_alert"],
                             "amount_drift")
            drill.switch(client, name, "2")
            baseline = client.get_model_version(name, "1")
            path = drill.tracker.model_path(baseline.run_id)
            raw = path.read_bytes()
            path.write_bytes(raw + b" ")
            with self.assertRaisesRegex(ValueError, "Changed fictional model"):
                drill.restore(client, key)
            self.assertEqual(drill.active(client, name), "2")
            path.unlink()
            with self.assertRaises(FileNotFoundError):
                drill.restore(client, key)
            self.assertEqual(drill.active(client, name), "2")
            path.write_bytes(raw)
            client.set_model_version_tag(name, "1", "fixture_sha256", "changed")
            with self.assertRaisesRegex(ValueError, "fixture replay"):
                drill.restore(client, key)
            self.assertEqual(drill.active(client, name), "2")
            client.set_model_version_tag(name, "1", "fixture_sha256", baseline.tags["fixture_sha256"])
            with patch.object(drill.tracker, "workflow", side_effect=AssertionError("refit")):
                drill.restore(client, key)
                self.assertEqual(drill.status(drill.local_client(), key)["active_version"], "1")
            with self.assertRaises(ValueError):
                drill.restore(client, "../other")
