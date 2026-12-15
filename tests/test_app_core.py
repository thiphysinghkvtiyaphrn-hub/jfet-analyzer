import unittest

from src.app_core import analyze_inputs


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


if __name__ == "__main__":
    unittest.main()
