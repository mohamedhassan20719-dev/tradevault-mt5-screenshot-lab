# TradeVault EA QA Project

This is a pre-submission quality gate for `TradeVault_Gold_Pulse_AutoTrader.mq5`.

## What runs automatically

GitHub Actions runs a repeatable test suite on pushes and pull requests that touch the EA or this QA project. It checks:

- Per-order maximum volume and broker volume-step rounding.
- Aggregate directional volume capacity (`SYMBOL_VOLUME_LIMIT`) against existing exposure.
- Rejection instead of rounding a risk-sized position up to the broker minimum.
- Risk sizing inputs, tick-value/tick-size use, margin pre-check and `OrderCheck`.
- Basic Market-safety source checks (no DLL imports or `WebRequest`).

## Important limitation

A green QA Gate is **not** an MT5 Strategy Tester result and is **not** MQL5 Market validation. The Python tests exercise the volume rules and inspect source-level safeguards; they do not execute the EA inside MetaTrader or prove profitability. Before Market submission, run MT5 Strategy Tester on multiple symbols (including XAUUSD and GBPUSD), timeframes and date ranges, then inspect every failed order retcode and the Market validation report.

## Run locally

```bash
python -m unittest discover -s qa-project/tests -p "test_*.py" -v
```
