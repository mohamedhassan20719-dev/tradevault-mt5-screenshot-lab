from pathlib import Path

def test_ea_requires_real_onnx_model_and_has_guardrails():
    source_path = Path(__file__).resolve().parents[1] / "MadarAI_GoldPro.mq5"
    source = source_path.read_text(encoding="utf-8")
    assert 'OnnxCreate(InpModelFile, ONNX_DEFAULT)' in source
    assert 'OnnxSetInputShape(g_ai, 0, input_shape)' in source
    assert 'OnnxSetOutputShape(g_ai, 0, output_shape)' in source
    assert 'InpDailyLossLimitPercent' in source
    assert 'InpMaxSpreadPoints' in source
    assert 'PositionSelect(_Symbol)' in source
    assert 'trade.Buy' in source and 'trade.Sell' in source
