import os
import subprocess
import sys
import tempfile
import unittest


class TestTransferScript(unittest.TestCase):
    def test_transfer_only_run_and_plot(self):
        out = os.path.join(tempfile.mkdtemp(), "transfer.png")
        r = subprocess.run(
            [sys.executable, "transfer.py", "--idss", "8", "--vp", "-4",
             "--vgs-min", "-4", "--vgs-max", "0", "--steps", "9", "--out", out],
            capture_output=True, text=True,
        )
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("VGS (V)", r.stdout)
        self.assertIn("ID (mA)", r.stdout)
        self.assertIn("2.000", r.stdout)   # VGS = -2 V -> ID = 2 mA
        self.assertIn("8.000", r.stdout)   # VGS = 0   -> ID = 8 mA
        self.assertTrue(os.path.exists(out))

    def test_transfer_only_rejects_positive_vp_and_idss(self):
        for args in (["--vp", "4"], ["--idss", "0"]):
            r = subprocess.run([sys.executable, "transfer.py", *args], capture_output=True, text=True)
            self.assertEqual(r.returncode, 2)
            self.assertIn("ERROR", r.stderr)


if __name__ == "__main__":
    unittest.main()
