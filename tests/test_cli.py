import os
import subprocess
import sys
import tempfile
import unittest


class TestCliTransfer(unittest.TestCase):
    def test_prints_transfer_table_and_saves_plot(self):
        out = os.path.join(tempfile.mkdtemp(), "curve.png")
        r = subprocess.run(
            [
                sys.executable,
                "-m",
                "src.cli",
                "--idss",
                "8",
                "--vp",
                "-4",
                "--vgs-min",
                "-4",
                "--vgs-max",
                "0",
                "--steps",
                "9",
                "--plot",
                "--out",
                out,
            ],
            capture_output=True,
            text=True,
        )
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("ID (mA)", r.stdout)
        self.assertIn("8.000", r.stdout)
        self.assertTrue(os.path.exists(out))

    def test_cli_j4_valid(self):
        r = subprocess.run(
            [
                sys.executable,
                "-m",
                "src.cli",
                "--idss",
                "8",
                "--vp",
                "-4",
                "--vdd",
                "15",
                "--rd",
                "2",
                "--rs",
                "1",
            ],
            capture_output=True,
            text=True,
        )
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("IDQ = 2.000 mA", r.stdout)
        self.assertIn("VDSQ = 9.000 V", r.stdout)
        self.assertIn("STATUS: VALID", r.stdout)

    def test_cli_j5_warning(self):
        r = subprocess.run(
            [
                sys.executable,
                "-m",
                "src.cli",
                "--idss",
                "8",
                "--vp",
                "-4",
                "--vdd",
                "6",
                "--rd",
                "2",
                "--rs",
                "1",
            ],
            capture_output=True,
            text=True,
        )
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("STATUS: WARNING", r.stdout)
        self.assertIn("VGS - VP", r.stdout)

    def test_cli_rejects_positive_vp(self):
        r = subprocess.run(
            [
                sys.executable,
                "-m",
                "src.cli",
                "--idss",
                "8",
                "--vp",
                "4",
                "--vdd",
                "15",
                "--rd",
                "2",
                "--rs",
                "1",
            ],
            capture_output=True,
            text=True,
        )
        self.assertEqual(r.returncode, 2)
        self.assertIn("VP", r.stderr)


if __name__ == "__main__":
    unittest.main()
