"""Tests for the Lab 06 CLI (lab06.py) and independent verification script."""
import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run_script(*args):
    return subprocess.run(
        [sys.executable, *args],
        cwd=str(ROOT), capture_output=True, text=True, timeout=60,
    )


class TestLab06Cli(unittest.TestCase):
    def test_single_case_ee02_prints_expected_values(self):
        proc = run_script("lab06.py", "--case", "EE02")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        out = proc.stdout
        self.assertIn("EE02", out)
        self.assertIn("IDQ  = 2.000 mA", out)
        self.assertIn("VGSQ = -2.000 V", out)
        self.assertIn("VDSQ = 9.000 V", out)
        self.assertIn("STATUS: VALID", out)
        self.assertIn("VS = 2.000 V", out)
        self.assertIn("VD = 11.000 V", out)

    def test_ee03_json_and_warning_status(self):
        proc = run_script("lab06.py", "--case", "EE03", "--json")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        payload = json.loads(proc.stdout)
        r = payload["result"]
        self.assertEqual(r["case"], "EE03")
        self.assertAlmostEqual(r["idq"], 4.127, places=3)
        self.assertAlmostEqual(r["vg"], 3.0, places=6)
        self.assertEqual(r["status"], "VALID")

        proc = run_script("lab06.py", "--case", "EE02", "--vdd", "6")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("STATUS: WARNING", proc.stdout)
        self.assertIn("VDSQ = 0.000 V", proc.stdout)

    def test_all_cases_table_lists_ee01_to_ee09(self):
        proc = run_script("lab06.py", "--all")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        out = proc.stdout
        for i in range(1, 10):
            self.assertIn(f"EE0{i}", out)
        self.assertEqual(out.count("VALID"), 9)

    def test_cutoff_and_invalid_input(self):
        proc = run_script("lab06.py", "--case", "EE07", "--vg", "2")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("STATUS: CUTOFF", proc.stdout)
        self.assertIn("IDQ  = 0.000 mA", proc.stdout)

        proc = run_script("lab06.py", "--case", "EE02", "--vp", "4")
        self.assertEqual(proc.returncode, 2)
        self.assertIn("VP must be < 0", proc.stderr)
        self.assertEqual(proc.stdout.strip(), "")

    def test_custom_device_bias_and_si_units(self):
        proc = run_script("lab06.py", "--device", "emosfet", "--bias", "fixed",
                          "--vg", "4", "--vt", "2", "--k", "1", "--vdd", "15", "--rd", "2")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("EE07", proc.stdout)
        self.assertIn("IDQ  = 4.000 mA", proc.stdout)

        proc = run_script("lab06.py", "--case", "EE02", "--units", "si")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("0.002000 A", proc.stdout)
        self.assertIn("VGSQ = -2.000 V", proc.stdout)

    def test_unsupported_pair_is_rejected(self):
        proc = run_script("lab06.py", "--device", "jfet", "--bias", "feedback")
        self.assertEqual(proc.returncode, 2)
        self.assertIn("not supported", proc.stderr)


class TestVerifyScript(unittest.TestCase):
    def test_verify_lab06_all_checks_pass(self):
        proc = run_script("verify_lab06.py")
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("RESULT: ALL CHECKS PASSED", proc.stdout)
        self.assertIn("FAIL: 0", proc.stdout)


if __name__ == "__main__":
    unittest.main()
