"""Fictional integration check for the pinned environment. No input files."""
import numpy as np
import pandas as pd

from scripts.xente_policy import TESTS, TEST_COUNTS, evaluate, separate, start_utc


class SyntheticScore:
    def fit(self, x, y):
        assert x.index.equals(y.index) and x.shape[1] == 6

    def predict_proba(self, x):
        p = (np.arange(len(x)) % 23) / 22
        return np.column_stack((1-p, p))


def check():
    starts = [pd.Timestamp("2018-11-15", tz="UTC"), *map(start_utc, TESTS)]
    chunks = []
    for i, (day, n) in enumerate(zip(starts, [48*48, *TEST_COUNTS])):
        times = pd.date_range(day, periods=n, freq="30min" if not i else pd.Timedelta(seconds=604800//n))
        index = np.arange(n)
        y = index % 61 == 0 if not i else index < (0, 4, 11, 14)[i]
        customer = (index + (0,0,4,3)[i]) % 100
        chunks.append(pd.DataFrame(dict(TransactionId=[f"fake-{i}-{k}" for k in index],
            CustomerId=customer.astype(str), BatchId=(index//2).astype(str),
            TransactionStartTime=times, Amount=index+1, FraudResult=y.astype(int))))
    data = pd.concat(chunks, ignore_index=True)
    tables = evaluate(*separate(data), factory=lambda: dict(logistic=SyntheticScore(), tree=SyntheticScore()))
    assert len(tables["weekly"]) == 1296 and len(tables["pooled"]) == 432
    assert len(tables["daily"]) == 9072
    assert tables["pooled"].payments.eq(19718).all()
    assert tables["reliability"].groupby(["lag","method"]).n.sum().eq(19718).all()
    assert tables["weekly"].query("method == 'amount'").delta.eq(0).all()
    assert tables["grid"].chosen.sum() == 9*96
    unsupported = evaluate(*separate(data.assign(FraudResult=0)), factory=lambda: {})
    assert len(unsupported["weekly"]) == 1296 and unsupported["weekly"].unsupported.notna().all()
    assert "Inconclusive" in unsupported["decision"].outcome.item()
    print("Synthetic schedule and aggregate checks passed.")


if __name__ == "__main__":
    check()
