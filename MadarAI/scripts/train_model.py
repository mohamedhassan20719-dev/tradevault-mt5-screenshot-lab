#!/usr/bin/env python3
"""Train a small supervised XAUUSD classifier and export a single-output ONNX graph."""
from __future__ import annotations
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
import onnx
from onnx import TensorProto, helper, numpy_helper
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, balanced_accuracy_score, confusion_matrix
from sklearn.preprocessing import StandardScaler

FEATURES = ["ema_gap_atr", "rsi01", "atr_pct", "ret1", "ret3", "body_ratio"]


def build_features(frame: pd.DataFrame) -> pd.DataFrame:
    required = {"open", "high", "low", "close"}
    missing = required - set(frame.columns)
    if missing:
        raise ValueError(f"CSV missing required columns: {sorted(missing)}")
    x = frame.copy()
    for col in ["open", "high", "low", "close"]:
        x[col] = pd.to_numeric(x[col], errors="coerce")
    close = x.close
    ema_fast = close.ewm(span=20, adjust=False).mean()
    ema_slow = close.ewm(span=50, adjust=False).mean()
    prev_close = close.shift(1)
    tr = pd.concat([(x.high-x.low), (x.high-prev_close).abs(), (x.low-prev_close).abs()], axis=1).max(axis=1)
    atr = tr.ewm(alpha=1/14, adjust=False, min_periods=14).mean()
    delta = close.diff()
    gain = delta.clip(lower=0).ewm(alpha=1/14, adjust=False, min_periods=14).mean()
    loss = (-delta.clip(upper=0)).ewm(alpha=1/14, adjust=False, min_periods=14).mean()
    rs = gain / loss.replace(0, np.nan)
    rsi = 100 - 100 / (1 + rs)
    candle_range = (x.high - x.low).replace(0, np.nan)
    out = pd.DataFrame(index=x.index)
    out["ema_gap_atr"] = (ema_fast - ema_slow) / atr
    out["rsi01"] = rsi / 100.0
    out["atr_pct"] = atr / close
    out["ret1"] = close.pct_change()
    out["ret3"] = close.pct_change(3)
    out["body_ratio"] = (close - x.open).abs() / candle_range
    out["future_return"] = close.shift(-3) / close - 1.0
    out["future_atr_pct"] = atr / close
    return out.replace([np.inf, -np.inf], np.nan)


def make_labels(features: pd.DataFrame) -> pd.Series:
    threshold = 0.8 * features["future_atr_pct"]
    labels = np.where(features.future_return > threshold, 2,
             np.where(features.future_return < -threshold, 0, 1))
    return pd.Series(labels, index=features.index, dtype="int64")


def export_onnx(model: LogisticRegression, scaler: StandardScaler, path: Path) -> None:
    # Fold standardization into the affine layer so MT5 supplies raw feature values.
    weights = model.coef_ / scaler.scale_[None, :]
    bias = model.intercept_ - (model.coef_ * (scaler.mean_ / scaler.scale_)[None, :]).sum(axis=1)
    graph = helper.make_graph(
        [helper.make_node("Gemm", ["features", "weights", "bias"], ["logits"], transB=1),
         helper.make_node("Softmax", ["logits"], ["probabilities"], axis=1)],
        "MadarAIGoldPro",
        [helper.make_tensor_value_info("features", TensorProto.FLOAT, [1, len(FEATURES)])],
        [helper.make_tensor_value_info("probabilities", TensorProto.FLOAT, [1, 3])],
        [numpy_helper.from_array(weights.astype(np.float32), "weights"),
         numpy_helper.from_array(bias.astype(np.float32), "bias")],
    )
    model_proto = helper.make_model(graph, opset_imports=[helper.make_opsetid("", 13)])
    model_proto.ir_version = 8
    onnx.checker.check_model(model_proto)
    onnx.save(model_proto, path)


def train(csv_path: Path, output_path: Path) -> dict:
    raw = pd.read_csv(csv_path)
    # A chronological split is only meaningful when bars are in time order.
    if "time" in raw.columns:
        parsed_time = pd.to_datetime(raw["time"], errors="coerce", utc=True)
        if parsed_time.isna().any():
            raise ValueError("CSV contains missing or invalid timestamps in the time column.")
        raw = raw.assign(_parsed_time=parsed_time).sort_values("_parsed_time", kind="stable")
        if raw["_parsed_time"].duplicated().any():
            raise ValueError("CSV contains duplicate bar timestamps.")
        raw = raw.drop(columns=["_parsed_time"]).reset_index(drop=True)
    features = build_features(raw)
    labels = make_labels(features)
    data = features[FEATURES].copy()
    valid = data.notna().all(axis=1) & features["future_return"].notna() & features["future_atr_pct"].notna() & labels.notna()
    data, labels = data.loc[valid], labels.loc[valid]
    if len(data) < 600:
        raise ValueError(f"Need at least 600 usable bars; found {len(data)}.")
    if labels.nunique() != 3 or labels.value_counts().min() < 30:
        raise ValueError("Need at least 30 examples in each SELL/NEUTRAL/BUY class.")
    split = int(len(data) * 0.8)
    # Labels look 3 bars ahead: purge the final 3 training rows to prevent
    # their label horizon from overlapping the first test observations.
    purge = 3
    if split <= purge or len(data) - split < 100:
        raise ValueError("Not enough data for a purged chronological holdout.")
    x_train, x_test = data.iloc[:split-purge], data.iloc[split:]
    y_train, y_test = labels.iloc[:split-purge], labels.iloc[split:]
    scaler = StandardScaler().fit(x_train)
    model = LogisticRegression(max_iter=2000, class_weight="balanced", random_state=17)
    model.fit(scaler.transform(x_train), y_train)
    pred = model.predict(scaler.transform(x_test))
    report = {
        "bars_total": int(len(data)),
        "train_bars": int(len(x_train)),
        "test_bars": int(len(x_test)),
        "accuracy": float(accuracy_score(y_test, pred)),
        "balanced_accuracy": float(balanced_accuracy_score(y_test, pred)),
        "confusion_matrix_labels_sell_neutral_buy": confusion_matrix(y_test, pred, labels=[0,1,2]).tolist(),
        "class_counts_sell_neutral_buy": [int((labels == i).sum()) for i in range(3)],
        "warning": "Classification metrics are not a trading backtest and exclude spread, slippage and execution.",
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    export_onnx(model, scaler, output_path)
    output_path.with_suffix(".metrics.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--csv", required=True, type=Path)
    parser.add_argument("--out", default=Path("ai_gold_model.onnx"), type=Path)
    args = parser.parse_args()
    print(json.dumps(train(args.csv, args.out), indent=2))


if __name__ == "__main__":
    main()
