"""Transfer only the numeric state of the fictional binary logistic pipeline."""
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path
import subprocess
import sys

import numpy as np
from scipy.special import expit

from .check_synthetic_training import CUTOFF, SEED
from .monitor_synthetic import payments, score
from .xente_ranking import select

TOLERANCE = 1e-12


def metadata(run_id):
    return dict(format="fictional-standard-logistic-v1", training_run_id=run_id,
                seed=SEED, cutoff=CUTOFF.isoformat(),
                packages={name: version(name) for name in
                          ("numpy", "pandas", "scipy", "scikit-learn")})


def encode(model, run_id):
    scaler, logistic = model
    if (not scaler.with_mean or not scaler.with_std or not logistic.fit_intercept
            or logistic.classes_.tolist() != [0, 1]):
        raise ValueError("Unsupported logistic pipeline")
    state = dict(metadata=metadata(run_id), features=scaler.feature_names_in_.tolist(),
                 mean=scaler.mean_.tolist(), scale=scaler.scale_.tolist(),
                 weights=logistic.coef_[0].tolist(), intercept=float(logistic.intercept_[0]))
    return json.dumps(state, allow_nan=False, sort_keys=True).encode()


class FrozenLogistic:
    """Apply the fitted standardization and binary logit without executable serialization."""

    def __init__(self, state):
        self.features = state["features"]
        self.mean, self.scale, self.weights = (
            np.asarray(state[key], dtype=float) for key in ("mean", "scale", "weights"))
        self.intercept = float(state["intercept"])
        if (len(self.features) != 6 or len(set(self.features)) != 6
                or any(a.shape != (6,) or not np.isfinite(a).all()
                       for a in (self.mean, self.scale, self.weights))
                or not np.isfinite(self.intercept) or (self.scale <= 0).any()):
            raise ValueError("Invalid fitted values")

    def predict_proba(self, x):
        if (list(x.columns) != self.features or not x.index.is_unique
                or any(dtype.kind not in "fiu" for dtype in x.dtypes)):
            raise ValueError("Incompatible feature schema")
        values = x.to_numpy(dtype=float)
        if not np.isfinite(values).all():
            raise ValueError("Nonfinite features")
        probability = expit(((values - self.mean) / self.scale) @ self.weights + self.intercept)
        return np.column_stack((1 - probability, probability))


def load(path, digest, run_id):
    raw = Path(path).read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError("Changed fictional model file")
    state = json.loads(raw)
    if state["metadata"] != metadata(run_id):
        raise ValueError("Incompatible training run or environment")
    return FrozenLogistic(state)


def predictions(model):
    batch, _ = score(payments(), model)
    ranked = select(batch, "model", len(batch), False)
    reviewed = select(batch, "model", 10, False)
    if len(batch) != 1344 or len(reviewed) != 140:
        raise ValueError("Unexpected fictional review counts")
    return dict(scores=batch.model.tolist(), keys=batch.index.tolist(),
                ranking=ranked.tolist(), reviews=reviewed.tolist())


def compare(original, restored):
    for key in ("keys", "ranking", "reviews"):
        if original[key] != restored[key]:
            raise ValueError(f"Reload changed {key}")
    expected = np.asarray(original["scores"])
    actual = np.asarray(restored["scores"])
    np.testing.assert_allclose(actual, expected, rtol=0, atol=TOLERANCE, equal_nan=False)
    return dict(payments=len(expected), reviews=len(original["reviews"]),
                max_absolute_error=float(np.max(np.abs(expected - actual))),
                absolute_tolerance=TOLERANCE, rankings_match=True, reviews_match=True)


def check_reload(model, path, digest, run_id):
    original = predictions(model)
    result = subprocess.run(
        [sys.executable, "-B", "-m", "scripts.synthetic_handoff", str(path), digest, run_id],
        cwd=Path(__file__).resolve().parents[1], stdout=subprocess.PIPE, check=True)
    return compare(original, json.loads(result.stdout))


if __name__ == "__main__":
    print(json.dumps(predictions(load(*sys.argv[1:])), allow_nan=False))
