import unittest

from src.jfet_model import transfer_current, transfer_curve


class TestTransfer(unittest.TestCase):
    def test_j1_vgs_zero(self):
        self.assertAlmostEqual(transfer_current(8.0, -4.0, 0.0), 8.0, places=9)

    def test_j2_cutoff(self):
        self.assertAlmostEqual(transfer_current(8.0, -4.0, -4.0), 0.0, places=9)

    def test_j3_mid_range(self):
        self.assertAlmostEqual(transfer_current(8.0, -4.0, -2.0), 2.0, places=9)

    def test_vgs_positive_rejected(self):
        with self.assertRaises(ValueError):
            transfer_current(8.0, -4.0, 1.0)

    def test_curve_clamps_to_valid_range(self):
        curve = transfer_curve(8.0, -4.0, -6.0, 2.0, 5)
        self.assertEqual(curve[0][0], -4.0)
        self.assertEqual(curve[-1][0], 0.0)
        self.assertEqual(len(curve), 5)

    def test_curve_endpoints_values(self):
        curve = transfer_curve(8.0, -4.0, -4.0, 0.0, 5)
        self.assertAlmostEqual(curve[0][1], 0.0, places=9)   # VGS = VP -> cutoff
        self.assertAlmostEqual(curve[-1][1], 8.0, places=9)  # VGS = 0  -> IDSS


if __name__ == "__main__":
    unittest.main()
