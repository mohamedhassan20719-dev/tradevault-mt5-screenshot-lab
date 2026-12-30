# Genuine MT5 Strategy Tester integration

This project runs the actual MetaTrader 5 Strategy Tester on a Windows self-hosted GitHub Actions runner. It is not a Python simulation.

## One-time setup
1. Install MT5 on a Windows machine/VM and sign in to the intended broker.
2. Download historical data for the broker's exact gold symbol and requested timeframe/date range.
3. Add a self-hosted GitHub Actions runner to this repository with labels Windows, X64 and mt5-tester.
4. Set runner environment variables MT5_TERMINAL_PATH (full terminal64.exe path) and MT5_DATA_PATH (active terminal data folder from File > Open Data Folder).
5. Compile MadarAI_GoldPro.mq5 in MetaEditor and commit MadarAI_GoldPro.ex5 at MadarAI/MadarAI_GoldPro.ex5.
6. Train the ONNX model from real broker-exported XAUUSD data and place it at MadarAI/data/ai_gold_model.onnx.
7. Run the workflow named Madar AI Gold Pro - Real MT5 Strategy Tester from GitHub Actions.

## Output
The workflow uploads the MT5 HTML report and run summary. Review profit factor, expected payoff, maximum drawdown, trade count, modelling quality and journal. Run separate out-of-sample periods and demo forward tests before release.

The workflow intentionally fails if the compiled EA or real trained ONNX model is absent. No fake data is substituted. This integration has not itself executed a test; an actual report exists only after the Windows runner completes successfully. A report does not guarantee profitability.
