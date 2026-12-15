import unittest

from src.app_core import analyze_inputs, convert_input_values


class TestAppCore(unittest.TestCase):
    def test_j4_defaults_valid(self):
        r = analyze_inputs(8, -4, -4, 0, 9, 15, 2, 1, "ma")
        self.assertEqual(len(r["curve"]), 9)
        self.assertAlmostEqual(r["curve"][-1][1], 8.0, places=9)
        self.assertAlmostEqual(r["curve"][4][1], 2.0, places=9)
        self.assertAlmostEqual(r["idq_display"], 2.0, places=5)
        self.assertAlmostEqual(r["vgsq"], -2.0, places=5)
        self.assertAlmostEqual(r["vdsq"], 9.0, places=5)
        self.assertEqual(r["status"], "VALID")
        self.assertEqual(r["current_label"], "ID (mA)")
        self.assertFalse(r["clamped"])

    def test_j5_warning(self):
        r = analyze_inputs(8, -4, -4, 0, 9, 6, 2, 1, "ma")
        self.assertEqual(r["status"], "WARNING")
        self.assertIn("VGS - VP", r["message"])
        self.assertAlmostEqual(r["vdsq"], 0.0, places=5)

    def test_si_units_same_q_point(self):
        r = analyze_inputs(0.008, -4, -4, 0, 9, 15, 2000, 1000, "si")
        self.assertAlmostEqual(r["idq_display"], 0.002, places=9)
        self.assertAlmostEqual(r["vgsq"], -2.0, places=5)
        self.assertAlmostEqual(r["vdsq"], 9.0, places=5)
        self.assertEqual(r["status"], "VALID")
        self.assertEqual(r["current_label"], "ID (A)")
        self.assertEqual(r["resistance_unit"], "Ohm")

    def test_clamps_vgs_range_with_note(self):
        r = analyze_inputs(8, -4, -6, 2, 5, 15, 2, 1, "ma")
        self.assertTrue(r["clamped"])
        self.assertIn("clamped", r["note"])
        self.assertAlmostEqual(r["curve"][0][0], -4.0)
        self.assertAlmostEqual(r["curve"][-1][0], 0.0)

    def test_invalid_inputs_rejected(self):
        with self.assertRaises(ValueError):
            analyze_inputs(8, 4, -4, 0, 9, 15, 2, 1, "ma")      # VP >= 0
        with self.assertRaises(ValueError):
            analyze_inputs(0, -4, -4, 0, 9, 15, 2, 1, "ma")      # IDSS <= 0
        with self.assertRaises(ValueError):
            analyze_inputs(8, -4, 1, 2, 9, 15, 2, 1, "ma")       # no overlap with [VP, 0]
        with self.assertRaises(ValueError):
            analyze_inputs(8, -4, -4, 0, 0, 15, 2, 1, "ma")      # steps < 1


class TestConvertInputValues(unittest.TestCase):
    def test_ma_to_si_converts_only_current_and_resistance(self):
        values = {
            "idss": "8", "vp": "-4", "vgs_min": "-4", "vgs_max": "0",
            "steps": "9", "vdd": "15", "rd": "2", "rs": "1",
        }
        out = convert_input_values(values, "ma", "si")
        self.assertEqual(out["idss"], "0.008")
        self.assertEqual(out["rd"], "2000")
        self.assertEqual(out["rs"], "1000")
        # volt / steps fields stay unchanged
        for key in ("vp", "vgs_min", "vgs_max", "steps", "vdd"):
            self.assertEqual(out[key], values[key])

    def test_si_to_ma_roundtrip(self):
        si = {
            "idss": "0.008", "vp": "-4", "vgs_min": "-4", "vgs_max": "0",
            "steps": "9", "vdd": "15", "rd": "2000", "rs": "1000",
        }
        out = convert_input_values(si, "si", "ma")
        self.assertEqual(out["idss"], "8")
        self.assertEqual(out["rd"], "2")
        self.assertEqual(out["rs"], "1")

    def test_non_numeric_and_same_units_pass_through(self):
        values = {"idss": "abc", "rd": "", "rs": "1.5", "vp": "-4"}
        out = convert_input_values(values, "ma", "si")
        self.assertEqual(out["idss"], "abc")
        self.assertEqual(out["rd"], "")
        self.assertEqual(out["rs"], "1500")
        self.assertEqual(out["vp"], "-4")
        same = convert_input_values(values, "si", "si")
        self.assertEqual(same, values)


if __name__ == "__main__":
    unittest.main()
