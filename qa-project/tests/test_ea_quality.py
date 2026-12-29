import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
EA = ROOT / "experts" / "TradeVault_Gold_Pulse_AutoTrader.mq5"
SRC = EA.read_text(encoding="utf-8")


def normalize_lots(requested, minimum, maximum, step, directional_limit=0.0, exposure=0.0):
    """Mirror the EA's volume-rounding and directional-limit rules."""
    if step <= 0 or minimum <= 0 or maximum < minimum or requested < minimum:
        return 0.0
    lots = min(maximum, requested)
    if directional_limit > 0:
        remaining = directional_limit - exposure
        if remaining < minimum:
            return 0.0
        lots = min(lots, remaining)
    # Floating-point-safe floor to broker volume step.
    lots = int((lots + 1e-12) / step) * step
    lots = round(lots, 8)
    if lots < minimum or lots > maximum + 1e-10:
        return 0.0
    if directional_limit > 0 and lots + exposure > directional_limit + 1e-8:
        return 0.0
    return lots


class VolumeRuleTests(unittest.TestCase):
    def test_caps_to_per_order_maximum(self):
        self.assertAlmostEqual(normalize_lots(8.0, 0.01, 2.0, 0.01), 2.0)

    def test_rounds_down_to_volume_step(self):
        self.assertAlmostEqual(normalize_lots(0.137, 0.01, 10.0, 0.05), 0.10)

    def test_never_rounds_up_to_minimum(self):
        self.assertEqual(normalize_lots(0.004, 0.01, 10.0, 0.01), 0.0)

    def test_respects_remaining_directional_capacity(self):
        self.assertAlmostEqual(normalize_lots(1.0, 0.01, 10.0, 0.01, 2.0, 1.65), 0.35)

    def test_rejects_when_directional_capacity_below_minimum(self):
        self.assertEqual(normalize_lots(0.5, 0.1, 10.0, 0.1, 2.0, 1.95), 0.0)

    def test_zero_directional_limit_means_no_aggregate_cap(self):
        self.assertAlmostEqual(normalize_lots(0.7, 0.1, 5.0, 0.1, 0.0, 100.0), 0.7)

    def test_invalid_symbol_volume_metadata_is_rejected(self):
        self.assertEqual(normalize_lots(1.0, 0.01, 5.0, 0.0), 0.0)


class SourceSafetyTests(unittest.TestCase):
    def test_ea_source_exists_and_is_not_empty(self):
        self.assertTrue(EA.exists())
        self.assertGreater(EA.stat().st_size, 1000)

    def test_uses_broker_volume_properties_and_directional_exposure(self):
        for token in ("SYMBOL_VOLUME_MIN", "SYMBOL_VOLUME_MAX",
                      "SYMBOL_VOLUME_STEP", "SYMBOL_VOLUME_LIMIT",
                      "DirectionalExposure(type)"):
            with self.subTest(token=token):
                self.assertIn(token, SRC)

    def test_volume_is_rounded_down_and_minimum_is_not_forced(self):
        self.assertRegex(SRC, r"MathFloor\(\(lots\+1e-12\)/step\)\*step")
        self.assertIn("if(lots<minv || lots>maxv+1e-10) return 0.0;", SRC)
        self.assertNotRegex(SRC, r"lots\s*=\s*minv\s*;")

    def test_risk_sizing_uses_effective_stop_and_order_type(self):
        self.assertIn("LotsForRisk(effectiveStopDistance,type)", SRC)
        self.assertIn("SYMBOL_TRADE_TICK_VALUE_LOSS", SRC)
        self.assertIn("SYMBOL_TRADE_TICK_SIZE", SRC)

    def test_preflight_checks_margin_and_order(self):
        self.assertIn("OrderCalcMargin(", SRC)
        self.assertIn("OrderCheck(req,check)", SRC)

    def test_no_dll_or_external_web_request(self):
        self.assertNotIn("#import", SRC)
        self.assertNotIn("WebRequest(", SRC)

    def test_order_send_has_accepted_retcode_handling(self):
        self.assertIn("OrderSend(req,res)", SRC)
        self.assertIn("TRADE_RETCODE_DONE", SRC)
        self.assertIn("TRADE_RETCODE_DONE_PARTIAL", SRC)

    def test_risk_percent_is_bounded(self):
        self.assertIn("InpRiskPercent>5.0", SRC)


if __name__ == "__main__":
    unittest.main(verbosity=2)
