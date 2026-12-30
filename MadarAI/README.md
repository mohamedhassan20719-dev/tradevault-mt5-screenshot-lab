# Madar AI Gold Pro (MT5)

A research-first XAUUSD Expert Advisor combining a supervised ML classifier, technical filters, and strict risk controls.

## Important status
This is an initial engineering baseline, **not a finished or profitability-validated trading product**. The EA refuses to trade unless a trained ONNX model is present. No model is bundled because a real model must be trained on broker-relevant historical XAUUSD data and validated out of sample.

## Architecture
- **ML inference:** 3-class logistic-regression model (sell / neutral / buy), exported to ONNX.
- **Technical filter:** EMA trend, RSI, ATR volatility and spread constraints.
- **Risk:** fixed fractional risk sizing, ATR stop/target, one position per symbol, daily equity-loss lockout.
- **No martingale, grid, or loss-recovery sizing.**

## Train the model
Use Python 3.11+ and a CSV with columns: `time,open,high,low,close,volume` (time is optional). Use real XAUUSD bars from the intended broker and timeframe.

```bash
python -m pip install -r requirements.txt
python scripts/train_model.py --csv data/XAUUSD_M15.csv --out ai_gold_model.onnx
```

The trainer uses chronological train/test separation and reports held-out accuracy, balanced accuracy and a confusion matrix. It refuses small or invalid datasets. Inspect the report; do not deploy based on accuracy alone. Check class balance, transaction costs, drawdown and walk-forward performance.

Copy `ai_gold_model.onnx` to MT5's `MQL5/Files` folder. Attach `MadarAI_GoldPro.mq5` to an XAUUSD chart. The model expects one float tensor of shape [1,6] and returns probabilities [1,3] ordered SELL, NEUTRAL, BUY.

## Build and test
- Run `python -m pytest -q` for data/feature/training tests.
- The `Madar AI Gold Pro - Build and Train` GitHub Actions workflow attempts an automated MetaEditor/Wine compile and uploads the EX5 as a workflow artifact if compilation succeeds.
- Add broker-exported XAUUSD M15 CSV data at `MadarAI/data/XAUUSD_M15.csv`, then run the workflow manually to train and export the ONNX model as an artifact. The CSV must contain `open,high,low,close`; `time` and `volume` are recommended.
- A successful compile is only a syntax/build check. Run MT5 Strategy Tester on real broker data, then demo forward-test. GitHub tests and classifier metrics do **not** prove profitability or safe live execution.

## Initial default safeguards
Risk 0.25% per trade, daily loss lockout 2%, max spread 80 points, one position per symbol. Defaults are conservative starting values, not recommendations or guarantees. Validate broker symbol digits, contract size, tick value and stop levels before any live use.

## Release gate
Do not upload to the MQL5 Market until MetaEditor compilation is clean, ONNX inference is verified in MT5, Strategy Tester runs are reproducible, and forward testing plus documentation are complete.
