# Madar AI Gold Pro (MT5)

A research-first XAUUSD Expert Advisor combining a supervised ONNX classifier, technical filters, and risk controls.

## Engineering status
This repository contains an engineering baseline, **not a profitability-validated or release-ready trading product**. A successful EX5 compile proves only that MetaEditor accepted the source. It does not prove that the ONNX model loads, that orders execute correctly at a broker, or that the strategy is profitable.

## Architecture
- **ML inference:** 3-class logistic-regression classifier (SELL / NEUTRAL / BUY), exported to ONNX.
- **Technical filters:** EMA 20/50, RSI 14, ATR 14, volatility and spread constraints.
- **Risk:** 0.25% default risk per trade, ATR stop/target, one open position per symbol, daily equity-loss lockout.
- **Execution checks:** free-margin precheck and explicit trade-server retcode validation.
- **No martingale, grid, or loss-recovery sizing.**

## Model feature contract
The EA intentionally enforces EMA 20/50 and RSI/ATR 14 because the training pipeline currently uses those exact periods. Do not change these inputs without changing and revalidating the training pipeline. The ONNX model expects one float tensor [1,6] and returns [1,3] probabilities ordered SELL, NEUTRAL, BUY.

## Train the model
Use Python 3.11+ and real broker-exported XAUUSD bars with columns `open,high,low,close`. A `time` column is recommended and must represent the bar timestamp. The trainer uses chronological train/test separation and reports accuracy, balanced accuracy and a confusion matrix. It refuses small or invalid datasets.

```bash
python -m pip install -r requirements.txt
python scripts/train_model.py --csv data/XAUUSD_M15.csv --out output/ai_gold_model.onnx
```

Copy the trained `ai_gold_model.onnx` to MT5's `MQL5/Files` folder. The model must be trained on broker-relevant data for the symbol and timeframe used. Synthetic test fixtures are used only for automated unit tests and are never treated as market training data.

## Build and test
- Run `python -m pytest -q` for Python training and EA source-contract tests.
- The GitHub Actions workflow attempts a MetaEditor/Wine compile and uploads the EX5 only if the compiler step succeeds.
- Add real data at `MadarAI/data/XAUUSD_M15.csv` to enable model training in the workflow.
- Run MT5 Strategy Tester on the target broker's historical data, then perform a demo forward test.

## Remaining release gates
1. Train and validate ONNX using real XAUUSD data; inspect class balance and out-of-sample metrics.
2. Verify ONNX inference inside the target MT5 terminal.
3. Run reproducible Strategy Tester passes including spread, commission, swap and slippage assumptions.
4. Review profit factor, maximum drawdown, trade count, expectancy and stability across multiple periods.
5. Forward-test on a demo account and inspect actual fills, rejected orders and daily-loss lock behavior.
6. Prepare final EX5, installation instructions, input documentation and marketplace screenshots.

Do not publish or run on a live account until these gates are completed. No performance or profit guarantee is made.
