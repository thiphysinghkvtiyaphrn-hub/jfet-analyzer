import unittest

from src.units import to_display, to_internal, validate


class TestUnits(unittest.TestCase):
    def test_si_current_to_internal(self):
        self.assertAlmostEqual(to_internal(0.008, "current", "si"), 8.0, places=9)

    def test_si_resistance_to_internal(self):
        self.assertAlmostEqual(to_internal(2000.0, "resistance", "si"), 2.0, places=9)

    def test_voltage_unchanged(self):
        self.assertAlmostEqual(to_internal(-4.0, "voltage", "si"), -4.0, places=9)

    def test_display_back_to_si(self):
        self.assertAlmostEqual(to_display(8.0, "current", "si"), 0.008, places=9)

    def test_validate_rejects_nonphysical_params(self):
        self.assertTrue(validate(8.0, 4.0, 2.0, 1.0, 15.0))   # VP >= 0
        self.assertTrue(validate(0.0, -4.0, 2.0, 1.0, 15.0))  # IDSS <= 0

    def test_validate_ok_for_lab_cases(self):
        self.assertEqual(validate(8.0, -4.0, 2.0, 1.0, 15.0), [])


if __name__ == "__main__":
    unittest.main()
