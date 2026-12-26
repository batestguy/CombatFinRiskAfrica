import unittest

from scripts.monitor_synthetic import START, WEEK, payments, score, snapshot


class MonitoringTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            cls.batch, cls.labels = score(payments())
        except ModuleNotFoundError as exc:
            if exc.name in ("sklearn", "lightgbm"):
                raise unittest.SkipTest("Use requirements-monitoring.txt") from exc
            raise

    def test_shift_and_pending_boundary(self):
        weeks = []
        for start in (START, START + WEEK):
            report = snapshot(self.batch, self.labels, start)
            weeks.append(report)
            self.assertEqual((report["mature"], report["pending"]), (480, 192))
            for method in ("model", "amount"):
                self.assertEqual(report[method]["reviewed"], 70)
                self.assertEqual(report[method]["mature_reviews"], 50)
                self.assertTrue(self.batch.groupby("day")[method + "_review"].sum().eq(10).all())
            hidden = self.labels.mask(self.batch.time >= start + WEEK * 5 / 7)
            self.assertEqual(report, snapshot(self.batch, hidden, start))
        self.assertEqual(weeks[1]["median_ugx"], 2 * weeks[0]["median_ugx"])

    def test_no_evaluation_labels_used_for_selection(self):
        frame = payments()
        frame.loc[frame.TransactionStartTime >= START, "FraudResult"] ^= 1
        self.assertTrue(self.batch.equals(score(frame)[0]))

    def test_undefined_recall_and_invalid_inputs(self):
        empty = snapshot(self.batch, self.labels * 0, START)
        self.assertIsNone(empty["model"]["recall"])
        with self.assertRaises(ValueError):
            snapshot(self.batch.iloc[1:], self.labels, START)
        with self.assertRaises(ValueError):
            snapshot(self.batch, self.labels.where(self.labels.index != self.labels.index[0]), START)
        frame = payments()
        frame.loc[1, "TransactionId"] = frame.loc[0, "TransactionId"]
        with self.assertRaises(ValueError):
            score(frame)
