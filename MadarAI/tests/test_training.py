import numpy as np
import pandas as pd
import pytest
from scripts.train_model import build_features, make_labels, train, FEATURES


def sample_bars(n=1800):
    rng = np.random.default_rng(23)
    returns = rng.normal(0.00002, 0.0012, n)
    close = 2350 * np.exp(np.cumsum(returns))
    spread = rng.uniform(0.4, 2.5, n)
    open_ = np.r_[close[0], close[:-1]]
    high = np.maximum(open_, close) + spread
    low = np.minimum(open_, close) - spread
    return pd.DataFrame({"open":open_, "high":high, "low":low, "close":close, "volume":rng.integers(10,1000,n)})


def test_feature_schema_and_finite_rows():
    f = build_features(sample_bars())
    assert all(c in f.columns for c in FEATURES)
    assert f[FEATURES].dropna().shape[0] > 1000
    assert f["rsi01"].dropna().between(0,1).all()


def test_labels_are_three_class_values():
    f = build_features(sample_bars())
    y = make_labels(f).dropna()
    assert set(y.unique()).issubset({0,1,2})


def test_training_exports_valid_onnx(tmp_path):
    csv = tmp_path / "bars.csv"
    model = tmp_path / "model.onnx"
    sample_bars().to_csv(csv, index=False)
    report = train(csv, model)
    assert model.exists() and model.stat().st_size > 100
    assert report["test_bars"] > 0
