"""Synthetic-only checks for the reserved protocol."""
import unittest
from unittest.mock import patch

import numpy as np
import pandas as pd

from scripts import xente_reserved as ev


def fixture():
    history = list(pd.date_range(ev.START - pd.Timedelta(days=25), periods=600, freq="10min"))
    history += [ev.START - pd.Timedelta(days=d) for d in ev.DELAYS]
    history.append(ev.START - pd.Timedelta(minutes=10))
    times = history + [day for day in ev.DAYS for _ in range(24)] + [ev.END]
    data = pd.DataFrame(1, index=range(len(times)), columns=ev.FIELDS)
    data["TransactionStartTime"] = [t.strftime("%Y-%m-%dT%H:%M:%SZ") for t in times]
    data["TransactionId"] = [f"p{i}" for i in data.index]
    data["CustomerId"] = np.where(data.index < len(history), "old", "new")
    data.loc[len(history):len(history)+1, "CustomerId"] = "old"
    data["Amount"] = np.where(data.index < 600, 1 + data.index % 31, -50)
    data["FraudResult"] = (data.index % 5 == 0).astype(int)
    data.loc[len(history):, "FraudResult"] = 0
    data.loc[[len(history), len(history)+2], "FraudResult"] = 1
    return data.assign(Value=50, CountryCode=256, CurrencyCode="UGX")


class Constant:
    def fit(self, x, y):
        self.train = x.index
        assert x.index.equals(y.index) and x.shape[1] == 6

    def predict_proba(self, x):
        self.inputs = x
        return np.full((len(x), 2), 0.5)


class ReservedTests(unittest.TestCase):
    def test_boundaries_history_ties_and_slots(self):
        events, history, held = ev.split(fixture(), 168)
        models = []

        def factory():
            models.append(Constant())
            return models[-1]

        frame, queues = ev.lock_queues(events, history, factory)
        self.assertEqual(len(queues), 18)
        self.assertEqual(len(models), 3)
        self.assertTrue(frame.index.equals(held.index))
        self.assertEqual(frame.day.max(), ev.END - pd.Timedelta(days=1))
        for model, lag in zip(models, ev.DELAYS):
            before = events.TransactionStartTime < ev.START - pd.Timedelta(days=lag)
            self.assertEqual(list(model.train), list(events.TransactionId[before]))
            self.assertEqual(model.inputs.prior_1h.iloc[:3].tolist(), [1, 1, 0])
            self.assertEqual(model.inputs.prior_24h.iloc[26], 22)
        for (_, cap, _), keys in queues.items():
            self.assertEqual(len(keys), 7 * cap)
            for day in ev.DAYS:
                idx = frame.index[frame.day == day]
                order = np.argsort(pd.util.hash_pandas_object(idx).to_numpy())
                self.assertEqual([k for k in keys if k in idx], list(idx[order[:cap]]))

    def test_holdout_isolation_and_outcome_gate(self):
        raw = fixture()
        original = ev.lock_queues(*ev.split(raw, 168)[:2], Constant)[1]
        raw["FraudResult"] = raw.FraudResult.astype(str)
        raw.loc[604:, "FraudResult"] = "invalid"
        self.assertEqual(original, ev.lock_queues(*ev.split(raw, 168)[:2], Constant)[1])
        with patch.object(ev, "select", wraps=ev.select) as selector:
            with self.assertRaisesRegex(ValueError, "Invalid outcome"):
                ev.evaluate(raw, (168, 2, 2), Constant)
            self.assertEqual(selector.call_count, 18)

    def test_validation(self):
        raw = fixture()
        for bad in (raw.assign(TransactionId="duplicate"), raw.drop(columns="Amount"),
                    raw.assign(CurrencyCode="USD"), raw.assign(TransactionStartTime="bad")):
            with self.assertRaises(ValueError):
                ev.split(bad, 168)
        with self.assertRaises(ValueError):
            ev.split(raw, 167)
        with self.assertRaisesRegex(ValueError, "outcome totals"):
            ev.evaluate(raw, (168, 2, 1), Constant)

    def test_reporting(self):
        result = ev.evaluate(fixture(), (168, 2, 2), Constant)
        self.assertEqual(len(result), 9 * 12)
        self.assertEqual(result.iloc[0].tree_reviews, 70)
        self.assertEqual(result.iloc[0].largest_share, 0.5)
        self.assertTrue(result.difference.dropna().eq(0).all())
        self.assertTrue(result[result["flags"] == 0].tree_recall.isna().all())
        self.assertEqual(result.query("subset == 'new'").payments.iloc[0], 166)
        self.assertTrue(result[result.subset.str.startswith("omit")]["flags"].eq(1).all())

    def test_partial_output_and_racing_publish(self):
        import tempfile
        from pathlib import Path

        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder) / "result.csv"
            result = pd.DataFrame({"hits": [1]})
            def interrupted(stream, **kwargs):
                stream.write("hits,flags\n1,")
                stream.flush()
                self.assertFalse(out.exists())
                raise OSError("interrupted")

            with patch.object(result, "to_csv", side_effect=interrupted):
                with self.assertRaises(OSError):
                    ev.publish(result, out)
            self.assertEqual(list(out.parent.iterdir()), [])
            ev.publish(result, out)
            with self.assertRaises(FileExistsError):
                ev.publish(result.assign(hits=0), out)
            self.assertEqual(pd.read_csv(out).hits.tolist(), [1])

    def test_asymmetric_hits(self):
        batch = pd.DataFrame(dict(customer=list("abbc"), flag=[1, 1, 1, 0],
                                  tree=[True, True, False, True],
                                  amount=[False, False, True, True]))
        stats = ev.summarize(batch)
        self.assertEqual((stats["tree_gained"], stats["tree_lost"]), (2, 1))
        self.assertEqual(stats["tree_reached"], 2)
        self.assertEqual(stats["tree_false_alerts"], 1)
        self.assertAlmostEqual(stats["difference"], 1/3)

    def test_short_days_time_priority_and_exact_ties(self):
        events, history, _ = ev.split(fixture(), 168)
        subset = events.iloc[:630].copy()
        subset.loc[604, "TransactionStartTime"] += pd.Timedelta(seconds=5)
        with patch.object(pd.util, "hash_pandas_object", return_value=pd.Series([0]*26)):
            _, queues = ev.lock_queues(subset, history, Constant)
        self.assertEqual(queues[7, 5, "tree"], tuple(f"p{i}" for i in [605,606,607,608,609,628,629]))


if __name__ == "__main__":
    # Explicit synthetic integration run in the pinned model environment.
    import hashlib
    import sys
    import tempfile
    from pathlib import Path
    from zipfile import ZipFile

    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        (root / "reports").mkdir()
        pins = "requirements-ranking.txt"
        (root / pins).write_bytes((ev.ROOT / pins).read_bytes())
        source = root / "xente-fraud-detection-challenge-synthetic.zip"
        with ZipFile(source, "w") as archive:
            archive.writestr("training.csv", fixture().to_csv(index=False))
        digest = hashlib.sha256(source.read_bytes()).hexdigest()
        evaluate_synthetic = ev.evaluate
        with (patch.object(ev, "ROOT", root),
              patch.object(sys, "argv", ["synthetic", "--run-reserved"]),
              patch.object(ev, "evaluate", lambda raw: evaluate_synthetic(raw, (168, 2, 2)))):
            with unittest.TestCase().assertRaisesRegex(ValueError, "fingerprint"):
                ev.main()
            with patch.object(ev, "DIGEST", digest):
                ev.main()
                output = root / "reports" / "xente_reserved.csv"
                results = pd.read_csv(output)
                assert len(results) == 108 and results.iloc[0].tree_reviews == 70
                assert not set(ev.FIELDS).intersection(results.columns)
                with unittest.TestCase().assertRaises(FileExistsError):
                    ev.main()
                print("Synthetic archive integration passed")
