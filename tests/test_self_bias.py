import unittest

from src.self_bias import check_operating_region, solve_q_point


class TestSelfBias(unittest.TestCase):
    def test_j4_solver_picks_physical_root(self):
        idq, vgsq = solve_q_point(15.0, 2.0, 1.0, 8.0, -4.0)
        self.assertAlmostEqual(idq, 2.0, places=6)
        self.assertAlmostEqual(vgsq, -2.0, places=6)

    def test_j4_checker_valid(self):
        r = check_operating_region(2.0, -2.0, 15.0, 2.0, 1.0, -4.0)
        self.assertAlmostEqual(r["vdsq"], 9.0, places=6)
        self.assertEqual(r["status"], "VALID")

    def test_j5_checker_warning(self):
        r = check_operating_region(2.0, -2.0, 6.0, 2.0, 1.0, -4.0)
        self.assertAlmostEqual(r["vdsq"], 0.0, places=6)
        self.assertEqual(r["status"], "WARNING")
        self.assertIn("VGS - VP", r["message"])

    def test_rs_zero(self):
        idq, vgsq = solve_q_point(15.0, 2.0, 0.0, 8.0, -4.0)
        self.assertAlmostEqual(idq, 8.0, places=6)
        self.assertAlmostEqual(vgsq, 0.0, places=6)


if __name__ == "__main__":
    unittest.main()
