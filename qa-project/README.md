# TradeVault / Madar EA pre-submission QA

This repository contains source-level and rule-simulation gates for Expert Advisors before an MQL5 Market submission.

## Madar AI Speed Scalper checks

The Windows GitHub Actions workflow compiles the current Madar source with MetaEditor and runs the Python QA suite. The Madar-specific tests cover:

- Per-order minimum, maximum and volume-step handling, including refusing to round a risk-sized trade upward to the minimum lot.
- Aggregate same-direction exposure against `SYMBOL_VOLUME_LIMIT`, including existing positions and pending orders.
- Margin pre-checks with `OrderCalcMargin` and formal request validation with `OrderCheck` before `OrderSend`.
- Final tick-rounded initial SL/TP distances against the broker's `SYMBOL_TRADE_STOPS_LEVEL`.
- Supported filling policies for the symbol's execution mode.
- No trailing-stop modification requests (the prior freeze/stop-distance failure path has been removed).
- Indicator buffer read checks, handle release, symbol-generic operation, and absence of DLL / WebRequest dependencies.

## What this does not claim

A green compile and Python QA run are not the same as executing MetaTrader's Strategy Tester, and neither is the official MQL5 Market validator. MetaQuotes states that Market validation runs EAs multiple times under different trading conditions, symbols and timeframes, and checks for programming/runtime errors and actual trading operations. The official tester may use environments and account settings not reproduced by this repository.

Before publication, run the EA in MT5 Strategy Tester on multiple symbols, timeframes, date ranges and deposit sizes; inspect the full Journal/Errors-only output; then submit to Market and resolve any report-specific findings. Never describe a source-level test as proof that the EA has passed Market validation or is profitable.

## Run source QA locally

```bash
python -m unittest discover -s qa-project/tests -p "test_*.py" -v
```
