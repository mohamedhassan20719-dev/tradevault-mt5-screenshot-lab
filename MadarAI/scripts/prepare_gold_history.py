#!/usr/bin/env python3
"""Fetch and validate public XAUUSD M15 OHLC history for Madar AI training."""
from __future__ import annotations

from pathlib import Path
from urllib.request import Request, urlopen

import pandas as pd

URL = (
    "https://raw.githubusercontent.com/simom1/XAUUSD-history/main/"
    "XAUUSD_OHLC_M5-D1_2026-11-17/"
    "M15_2018-09-14_2026-11-17/XAUUSD_M15.parquet"
)
OUT = Path(__file__).resolve().parents[1] / "data" / "XAUUSD_M15.csv"


def main() -> None:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    request = Request(URL, headers={"User-Agent": "MadarAI-GoldPro/1.0"})
    with urlopen(request, timeout=90) as response:
        payload = response.read()
    if len(payload) < 100_000:
        raise RuntimeError(f"Historical dataset download is unexpectedly small: {len(payload)} bytes")
    parquet_path = OUT.with_suffix(".parquet")
    parquet_path.write_bytes(payload)
    try:
        frame = pd.read_parquet(parquet_path)
    finally:
        parquet_path.unlink(missing_ok=True)

    required = {"open", "high", "low", "close"}
    missing = required - set(frame.columns)
    if missing:
        raise ValueError(f"Dataset missing OHLC columns: {sorted(missing)}")
    time_col = "time_utc" if "time_utc" in frame.columns else "time_server"
    if time_col not in frame.columns:
        raise ValueError("Dataset has no supported timestamp column.")

    out = pd.DataFrame({
        "time": pd.to_datetime(frame[time_col], utc=True, errors="coerce"),
        "open": pd.to_numeric(frame["open"], errors="coerce"),
        "high": pd.to_numeric(frame["high"], errors="coerce"),
        "low": pd.to_numeric(frame["low"], errors="coerce"),
        "close": pd.to_numeric(frame["close"], errors="coerce"),
        "volume": pd.to_numeric(frame.get("tick_volume", 0), errors="coerce"),
    })
    if "spread" in frame.columns:
        out["spread"] = pd.to_numeric(frame["spread"], errors="coerce")
    out = out.dropna(subset=["time", "open", "high", "low", "close"])
    out = out.sort_values("time", kind="stable").reset_index(drop=True)
    if out["time"].duplicated().any():
        raise ValueError("Dataset contains duplicate M15 timestamps.")
    if len(out) < 100_000:
        raise ValueError(f"Expected a substantial M15 history; found only {len(out):,} rows.")
    invalid = (
        (out[["open", "high", "low", "close"]] <= 0).any(axis=1)
        | (out["high"] < out[["open", "close", "low"]].max(axis=1))
        | (out["low"] > out[["open", "close", "high"]].min(axis=1))
    )
    if invalid.any():
        raise ValueError(f"Dataset contains {int(invalid.sum())} invalid OHLC rows.")
    out["time"] = out["time"].dt.strftime("%Y-%m-%dT%H:%M:%SZ")
    out.to_csv(OUT, index=False)
    print(f"Validated {len(out):,} XAUUSD M15 bars.")
    print(f"UTC range: {out['time'].iloc[0]} -> {out['time'].iloc[-1]}")
    print(f"CSV: {OUT}")


if __name__ == "__main__":
    main()
