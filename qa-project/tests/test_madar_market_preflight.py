import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
EA = ROOT / "experts" / "Madar_AI_Speed_Scalper_EA.mq5"
SRC = EA.read_text(encoding="utf-8")


def normalize_volume(raw, minimum, maximum, step, limit=0.0, exposure=0.0):
    if minimum <= 0 or maximum < minimum or step <= 0 or raw < minimum:
        return 0.0
    volume = min(raw, maximum)
    if limit > 0:
        remaining = limit - exposure
        if remaining < minimum:
            return 0.0
        volume = min(volume, remaining)
    volume = round(int((volume + 1e-12) / step) * step, 8)
    if volume < minimum or volume > maximum + 1e-10:
        return 0.0
    if limit > 0 and volume + exposure > limit + 1e-8:
        return 0.0
    return volume


class MarketVolumeSimulation(unittest.TestCase):
    def test_per_order_maximum(self):
        self.assertEqual(normalize_volume(9.0, 0.01, 2.0, 0.01), 2.0)

    def test_volume_step_rounds_down(self):
        self.assertAlmostEqual(normalize_volume(0.137, 0.01, 5.0, 0.05), 0.10)

    def test_never_rounds_risk_up_to_minimum(self):
        self.assertEqual(normalize_volume(0.004, 0.01, 5.0, 0.01), 0.0)

    def test_directional_volume_limit_accounts_for_existing_exposure(self):
        self.assertAlmostEqual(normalize_volume(1.0, 0.01, 5.0, 0.01, 2.0, 1.65), 0.35)

    def test_directional_limit_below_minimum_rejects_trade(self):
        self.assertEqual(normalize_volume(0.5, 0.1, 5.0, 0.1, 2.0, 1.95), 0.0)

    def test_zero_limit_means_no_aggregate_limit(self):
        self.assertAlmostEqual(normalize_volume(0.7, 0.1, 5.0, 0.1, 0.0, 100.0), 0.7)

    def test_invalid_symbol_volume_metadata_rejects_trade(self):
        self.assertEqual(normalize_volume(1.0, 0.01, 5.0, 0.0), 0.0)


class MQL5MarketPreflightSourceTests(unittest.TestCase):
    def test_expected_ea_is_checked(self):
        self.assertTrue(EA.exists())
        self.assertGreater(EA.stat().st_size, 5000)

    def test_margin_and_formal_request_validation_before_order_send(self):
        self.assertIn("OrderCalcMargin(", SRC)
        self.assertIn("OrderCheck(request, check)", SRC)
        self.assertIn("check.retcode != 0", SRC)
        self.assertLess(SRC.index("OrderCheck(request, check)"), SRC.index("OrderSend(request, result)"))

    def test_volume_min_max_step_and_aggregate_limit_are_used(self):
        for token in ("SYMBOL_VOLUME_MIN", "SYMBOL_VOLUME_MAX", "SYMBOL_VOLUME_STEP",
                      "SYMBOL_VOLUME_LIMIT", "DirectionalExposure(order_type)"):
            with self.subTest(token=token):
                self.assertIn(token, SRC)

    def test_final_sl_tp_checked_against_broker_stop_level(self):
        self.assertIn("SYMBOL_TRADE_STOPS_LEVEL", SRC)
        self.assertIn("(tick.bid - sl) < stop_floor", SRC)
        self.assertIn("(tp - tick.bid) < stop_floor", SRC)
        self.assertIn("(sl - tick.ask) < stop_floor", SRC)
        self.assertIn("(tick.ask - tp) < stop_floor", SRC)

    def test_filling_policy_respects_symbol_execution_mode(self):
        self.assertIn("SYMBOL_FILLING_FOK", SRC)
        self.assertIn("SYMBOL_FILLING_IOC", SRC)
        self.assertIn("SYMBOL_TRADE_EXECUTION_MARKET", SRC)

    def test_no_trailing_modification_requests_remain(self):
        self.assertNotIn("TRADE_ACTION_SLTP", SRC)
        self.assertNotIn("ModifyPositionStops(", SRC)
        self.assertNotIn("ManageTrailing(", SRC)

    def test_no_dll_or_webrequest_dependencies(self):
        self.assertNotIn("#import", SRC)
        self.assertNotIn("WebRequest(", SRC)

    def test_indicator_reads_are_checked_and_handles_released(self):
        self.assertIn("CopyBuffer(handle, 0, shift, 1, buffer) != 1", SRC)
        self.assertIn("IndicatorRelease(hFast)", SRC)
        self.assertIn("IndicatorRelease(hATR)", SRC)

    def test_any_chart_symbol_is_used_without_symbol_hardcoding(self):
        self.assertIn("SymbolInfoDouble(_Symbol", SRC)
        self.assertIn("iMA(_Symbol", SRC)
        self.assertNotIn('"EURUSD"', SRC)
        self.assertNotIn('"XAUUSD"', SRC)


if __name__ == "__main__":
    unittest.main(verbosity=2)
