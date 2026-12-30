from pathlib import Path

def test_ea_requires_real_onnx_model_and_has_guardrails():
    source_path = Path(__file__).resolve().parents[1] / "MadarAI_GoldPro.mq5"
    source = source_path.read_text(encoding="utf-8")
    assert 'OnnxCreateFromBuffer(MadarAIModel, ONNX_DEFAULT)' in source
    model_header = source_path.parent / "MadarAI_GoldPro_Model.mqh"
    assert model_header.is_file()
    assert 'const uchar MadarAIModel[]' in model_header.read_text(encoding="utf-8")
    assert 'OnnxSetInputShape(g_ai, 0, input_shape)' in source
    assert 'OnnxSetOutputShape(g_ai, 0, output_shape)' in source
    assert 'InpDailyLossLimitPercent' in source
    assert 'InpMaxSpreadPoints' in source
    assert 'PositionSelect(_Symbol)' in source
    assert 'trade.Buy' in source and 'trade.Sell' in source

def test_ea_persists_daily_loss_lock_and_checks_execution():
    source_path = Path(__file__).resolve().parents[1] / "MadarAI_GoldPro.mq5"
    source = source_path.read_text(encoding="utf-8")
    assert 'GlobalVariableSet(equity_key, g_day_start_equity)' in source
    assert 'GlobalVariableSet(DailyStateKey(key) + "_LOCK", 1.0)' in source
    assert 'TRADE_RETCODE_DONE_PARTIAL' in source
    assert 'OrderCalcMargin' in source
    assert 'InpFastEMA != 20' in source
    assert 'InpRSIPeriod != 14' in source


def test_directional_signal_is_not_suppressed_by_neutral_class():
    source_path = Path(__file__).resolve().parents[1] / "MadarAI_GoldPro.mq5"
    source = source_path.read_text(encoding="utf-8")
    assert "double edge_buy = p_buy - p_sell;" in source
    assert "double edge_sell = p_sell - p_buy;" in source
    assert "InpMinProbability = 0.30" in source
    assert "InpMinProbabilityEdge = 0.02" in source
