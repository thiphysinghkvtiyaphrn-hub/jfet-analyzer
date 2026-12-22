"""Tests for the Lab 06 FET bias & Q-point reference core (src/fet_lab06.py)."""
import math
import unittest

from src import fet_lab06 as fet


def run_case(case, units="ma", **overrides):
    preset = fet.PRESETS[case]
    values = {"device": preset["device"], "bias": preset["bias"]}
    values.update(preset["values"])
    values.update(overrides)
    return fet.analyze_values(values, units)


class TestPresetsAndCoverage(unittest.TestCase):
    def test_nine_cases_ee01_to_ee09_with_expected_pairs(self):
        self.assertEqual(list(fet.PRESETS.keys()), [f"EE0{i}" for i in range(1, 10)])
        pairs = {
            "EE01": ("jfet", "fixed"),
            "EE02": ("jfet", "self"),
            "EE03": ("jfet", "divider"),
            "EE04": ("dmosfet", "fixed"),
            "EE05": ("dmosfet", "self"),
            "EE06": ("dmosfet", "divider"),
            "EE07": ("emosfet", "fixed"),
            "EE08": ("emosfet", "divider"),
            "EE09": ("emosfet", "feedback"),
        }
        for case, (device, bias) in pairs.items():
            self.assertEqual(fet.PRESETS[case]["device"], device, case)
            self.assertEqual(fet.PRESETS[case]["bias"], bias, case)
            self.assertEqual(fet.PAIRS[(device, bias)], case)

    def test_all_nine_presets_are_valid_with_expected_q_points_and_nodes(self):
        # (IDQ mA, VGSQ V, VDSQ V, VG V, VS V, VD V)
        expected = {
            "EE01": (2.0, -2.0, 11.0, -2.0, 0.0, 11.0),
            "EE02": (2.0, -2.0, 9.0, 0.0, 2.0, 11.0),
            "EE03": (8 - math.sqrt(15), 3 - (8 - math.sqrt(15)), 6.745966692, 3.0,
                     (8 - math.sqrt(15)), 15 - (8 - math.sqrt(15))),
            "EE04": (12.5, 1.0, 8.75, 1.0, 0.0, 8.75),
            "EE05": (2.0, -2.0, 9.0, 0.0, 2.0, 11.0),
            "EE06": (60 - 5 * math.sqrt(95), 3 - 0.2 * (60 - 5 * math.sqrt(95)),
                     15 - 0.7 * (60 - 5 * math.sqrt(95)), 3.0,
                     0.2 * (60 - 5 * math.sqrt(95)),
                     15 - 0.5 * (60 - 5 * math.sqrt(95))),
            "EE07": (4.0, 4.0, 7.0, 4.0, 0.0, 7.0),
            "EE08": (2.0, 4.0, 10.0, 5.0, 1.0, 11.0),
            "EE09": (4.0, 4.0, 4.0, 4.0, 0.0, 4.0),
        }
        for case, (idq, vgsq, vdsq, vg, vs, vd) in expected.items():
            with self.subTest(case=case):
                out = run_case(case)
                self.assertEqual(out["errors"], [])
                r = out["result"]
                self.assertIsNotNone(r)
                self.assertEqual(r["status"], "VALID")
                self.assertTrue(r["saturation"])
                self.assertFalse(r["cutoff"])
                self.assertEqual(r["case"], case)
                self.assertAlmostEqual(r["idq"], idq, places=3)
                self.assertAlmostEqual(r["vgsq"], vgsq, places=3)
                self.assertAlmostEqual(r["vdsq"], vdsq, places=3)
                self.assertAlmostEqual(r["vg"], vg, places=3)
                self.assertAlmostEqual(r["vs"], vs, places=3)
                self.assertAlmostEqual(r["vd"], vd, places=3)
                self.assertAlmostEqual(r["vg"] - r["vs"], r["vgsq"], places=6)
                self.assertAlmostEqual(r["vd"] - r["vs"], r["vdsq"], places=6)
                self.assertAlmostEqual(r["limit"], r["vgsq"] - r["params"]["vp"]
                                       if case in ("EE01", "EE02", "EE03", "EE04", "EE05", "EE06")
                                       else r["vgsq"] - r["params"]["vt"], places=6)
                self.assertGreaterEqual(r["vdsq"] + 1e-9, r["limit"])


class TestRootSelection(unittest.TestCase):
    def test_ee03_voltage_divider_uses_physical_root_and_vg_is_not_vgs(self):
        r = run_case("EE03")["result"]
        self.assertAlmostEqual(r["params"]["vg_node"], 3.0, places=9)
        self.assertAlmostEqual(r["idq"], 4.127, places=3)
        self.assertAlmostEqual(r["vgsq"], -1.127, places=3)
        # VG (3 V) must not be reported as VGS
        self.assertNotAlmostEqual(r["vg"], r["vgsq"], places=1)

    def test_ee06_dmosfet_allows_positive_vgs(self):
        r = run_case("EE06")["result"]
        self.assertGreater(r["vgsq"], 0.7)
        self.assertAlmostEqual(r["idq"], 11.266, places=3)
        self.assertAlmostEqual(r["vdsq"], 7.114, places=3)

    def test_ee04_dmosfet_fixed_positive_vgs(self):
        r = run_case("EE04")["result"]
        self.assertEqual(r["status"], "VALID")
        self.assertAlmostEqual(r["vgsq"], 1.0, places=9)
        self.assertAlmostEqual(r["idq"], 12.5, places=9)

    def test_ee08_quadratic_has_two_roots_but_only_one_is_conducting(self):
        r = run_case("EE08")["result"]
        roots = r["quadratic"]["roots"]
        ids = sorted(round(root["id"], 6) for root in roots)
        self.assertEqual(ids, [2.0, 18.0])
        rejected = [root for root in roots if not root["accepted"]]
        self.assertEqual(len(rejected), 1)
        self.assertAlmostEqual(rejected[0]["id"], 18.0, places=6)
        self.assertFalse(rejected[0]["reason"] == "")
        self.assertAlmostEqual(r["idq"], 2.0, places=9)

    def test_ee09_feedback_rejects_spurious_negative_vgs_root(self):
        r = run_case("EE09")["result"]
        roots = r["quadratic"]["roots"]
        ids = sorted(round(root["id"], 6) for root in roots)
        self.assertEqual(ids, [4.0, 6.25])
        rejected = [root for root in roots if not root["accepted"]]
        self.assertEqual(len(rejected), 1)
        self.assertAlmostEqual(rejected[0]["id"], 6.25, places=6)
        self.assertAlmostEqual(rejected[0]["vgs"], -0.5, places=6)
        self.assertAlmostEqual(r["idq"], 4.0, places=9)

    def test_ee03_rejects_root_below_pinch_off(self):
        r = run_case("EE03")["result"]
        rejected = [root for root in r["quadratic"]["roots"] if not root["accepted"]]
        self.assertEqual(len(rejected), 1)
        self.assertAlmostEqual(rejected[0]["id"], 11.873, places=3)
        self.assertLess(rejected[0]["vgs"], -4.0)


class TestCutoffAndModelLimits(unittest.TestCase):
    def test_ee07_cutoff_at_and_below_threshold(self):
        for vg in ("2", "1.5", "0"):
            with self.subTest(vg=vg):
                r = run_case("EE07", vg=vg)["result"]
                self.assertEqual(r["status"], "CUTOFF")
                self.assertTrue(r["cutoff"])
                self.assertIsNone(r["saturation"])
                self.assertEqual(r["idq"], 0.0)
                self.assertAlmostEqual(r["vgsq"], float(vg), places=9)
                self.assertAlmostEqual(r["vdsq"], 15.0, places=9)
                self.assertAlmostEqual(r["vd"], 15.0, places=9)
                self.assertAlmostEqual(r["vs"], 0.0, places=9)
                self.assertAlmostEqual(r["vg"], float(vg), places=9)

    def test_ee07_just_above_threshold_conducts(self):
        r = run_case("EE07", vg="3")["result"]
        self.assertEqual(r["status"], "VALID")
        self.assertAlmostEqual(r["idq"], 1.0, places=9)
        self.assertAlmostEqual(r["vdsq"], 13.0, places=9)

    def test_jfet_fixed_below_pinch_off_is_cutoff(self):
        r = run_case("EE01", vg="-5")["result"]
        self.assertEqual(r["status"], "CUTOFF")
        self.assertEqual(r["idq"], 0.0)
        self.assertAlmostEqual(r["vgsq"], -5.0, places=9)
        self.assertAlmostEqual(r["vdsq"], 15.0, places=9)

    def test_feedback_bias_cutoff_when_supply_not_above_threshold(self):
        r = run_case("EE09", vdd="2")["result"]
        self.assertEqual(r["status"], "CUTOFF")
        self.assertEqual(r["idq"], 0.0)
        self.assertAlmostEqual(r["vgsq"], 2.0, places=9)
        self.assertAlmostEqual(r["vdsq"], 2.0, places=9)
        self.assertAlmostEqual(r["vg"], 2.0, places=9)
        self.assertAlmostEqual(r["vd"], 2.0, places=9)

    def test_ee02_vdd_sweep_saturation_boundary(self):
        r8 = run_case("EE02", vdd="8")["result"]
        self.assertEqual(r8["status"], "VALID")
        self.assertAlmostEqual(r8["vdsq"], 2.0, places=9)
        for vdd, expected_vds in (("7", 1.0), ("6", 0.0)):
            with self.subTest(vdd=vdd):
                r = run_case("EE02", vdd=vdd)["result"]
                self.assertEqual(r["status"], "WARNING")
                self.assertFalse(r["saturation"])
                self.assertFalse(r["cutoff"])
                self.assertAlmostEqual(r["vdsq"], expected_vds, places=9)
                self.assertAlmostEqual(r["limit"], 2.0, places=9)
                self.assertIn("VDSQ", r["message"])
                self.assertIn("saturation", r["message"].lower())
                # solved saturation value stays the same, region warns
                self.assertAlmostEqual(r["idq"], 2.0, places=9)
                self.assertAlmostEqual(r["vgsq"], -2.0, places=9)

    def test_emosfet_ohmic_region_warns(self):
        r = run_case("EE07", vdd="5")["result"]
        self.assertEqual(r["status"], "WARNING")
        self.assertFalse(r["saturation"])
        self.assertAlmostEqual(r["vdsq"], -3.0, places=9)
        self.assertIn("VT", r["message"])

    def test_dmosfet_ohmic_region_warns(self):
        r = run_case("EE04", vdd="10")["result"]
        self.assertEqual(r["status"], "WARNING")
        self.assertAlmostEqual(r["vdsq"], 3.75, places=9)
        self.assertAlmostEqual(r["limit"], 5.0, places=9)

    def test_jfet_positive_vgs_fixed_is_out_of_model(self):
        r = run_case("EE01", vg="1")["result"]
        self.assertEqual(r["status"], "OUT_OF_MODEL")
        self.assertFalse(r["cutoff"])
        self.assertIsNone(r["saturation"])
        self.assertIn("forward", r["message"].lower())
        self.assertGreater(r["vgsq"], 0.0)

    def test_jfet_self_bias_vgs_zero_boundary_is_conducting(self):
        # RS = 0 degenerates to VGS = 0 -> ID = IDSS, then region check applies
        r = run_case("EE02", rs="0")["result"]
        self.assertAlmostEqual(r["idq"], 8.0, places=9)
        self.assertAlmostEqual(r["vgsq"], 0.0, places=9)
        self.assertEqual(r["status"], "WARNING")  # VDS = -1 V < 4 V


class TestSensitivity(unittest.TestCase):
    def test_ee02_rs_sensitivity_direction_and_values(self):
        r_lo = run_case("EE02", rs="0.8")["result"]
        r_mid = run_case("EE02")["result"]
        r_hi = run_case("EE02", rs="1.2")["result"]
        self.assertAlmostEqual(r_lo["idq"], 2.312, places=3)
        self.assertAlmostEqual(r_lo["vgsq"], -1.850, places=3)
        self.assertAlmostEqual(r_hi["idq"], 1.767, places=3)
        self.assertAlmostEqual(r_hi["vgsq"], -2.120, places=3)
        self.assertGreater(r_lo["idq"], r_mid["idq"])
        self.assertGreater(r_mid["idq"], r_hi["idq"])
        self.assertGreater(r_lo["vgsq"], r_mid["vgsq"])   # less negative
        self.assertLess(r_hi["vgsq"], r_mid["vgsq"])      # more negative
        for r in (r_lo, r_mid, r_hi):
            self.assertEqual(r["status"], "VALID")

    def test_ee07_vt_sensitivity(self):
        r_base = run_case("EE07")["result"]
        r_hi = run_case("EE07", vt="3")["result"]
        r_cut = run_case("EE07", vt="5")["result"]
        self.assertAlmostEqual(r_base["idq"], 4.0, places=9)
        self.assertAlmostEqual(r_hi["idq"], 1.0, places=9)  # K(4-3)^2
        self.assertEqual(r_hi["status"], "VALID")
        self.assertEqual(r_cut["status"], "CUTOFF")
        self.assertEqual(r_cut["idq"], 0.0)

    def test_ee07_gate_voltage_sensitivity(self):
        r3 = run_case("EE07", vg="3")["result"]
        r4 = run_case("EE07", vg="4")["result"]
        r5 = run_case("EE07", vg="5")["result"]
        self.assertAlmostEqual(r3["idq"], 1.0, places=9)
        self.assertAlmostEqual(r4["idq"], 4.0, places=9)
        self.assertAlmostEqual(r5["idq"], 9.0, places=9)
        self.assertEqual(r5["status"], "WARNING")  # VDS = 15 - 18 = -3 < 3


class TestValidation(unittest.TestCase):
    def _errors(self, values, units="ma"):
        out = fet.analyze_values(values, units)
        self.assertIsNone(out["result"])
        self.assertTrue(out["errors"])
        return out["errors"]

    def test_missing_required_fields_and_bad_numbers(self):
        errs = self._errors({"device": "jfet", "bias": "fixed"})
        joined = " | ".join(errs)
        self.assertIn("IDSS is required", joined)
        self.assertIn("VP is required", joined)
        self.assertIn("VG is required", joined)
        self.assertIn("VDD is required", joined)
        self.assertIn("RD is required", joined)

        errs = self._errors({"device": "jfet", "bias": "self", "idss": "abc", "vp": "nan",
                             "vdd": "15", "rd": "2", "rs": "1"})
        joined = " | ".join(errs)
        self.assertIn("IDSS must be a number (got 'abc')", joined)
        self.assertIn("VP must be a finite number (got 'nan')", joined)

    def test_device_parameter_constraints(self):
        self.assertTrue(any("IDSS must be > 0" in e for e in self._errors(
            {"device": "jfet", "bias": "self", "idss": "0", "vp": "-4", "vdd": "15", "rd": "2", "rs": "1"})))
        self.assertTrue(any("VP must be < 0" in e for e in self._errors(
            {"device": "jfet", "bias": "self", "idss": "8", "vp": "4", "vdd": "15", "rd": "2", "rs": "1"})))
        self.assertTrue(any("VT must be > 0" in e for e in self._errors(
            {"device": "emosfet", "bias": "fixed", "vt": "0", "k": "1", "vg": "4", "vdd": "15", "rd": "2"})))
        self.assertTrue(any("K must be > 0" in e for e in self._errors(
            {"device": "emosfet", "bias": "fixed", "vt": "2", "k": "-1", "vg": "4", "vdd": "15", "rd": "2"})))

    def test_circuit_constraints(self):
        base = {"device": "jfet", "bias": "self", "idss": "8", "vp": "-4", "vdd": "15", "rd": "2", "rs": "1"}
        self.assertTrue(any("VDD must be > 0" in e for e in self._errors({**base, "vdd": "0"})))
        self.assertTrue(any("RD must be >= 0" in e for e in self._errors({**base, "rd": "-1"})))
        self.assertTrue(any("RS must be >= 0" in e for e in self._errors({**base, "rs": "-0.1"})))
        div = {"device": "jfet", "bias": "divider", "idss": "8", "vp": "-4", "vdd": "15",
               "rd": "1", "rs": "1", "r1": "0", "r2": "100"}
        self.assertTrue(any("R1 must be > 0" in e for e in self._errors(div)))
        div2 = {**div, "r1": "400", "r2": "-5"}
        self.assertTrue(any("R2 must be > 0" in e for e in self._errors(div2)))

    def test_unsupported_pair_and_unknown_names(self):
        errs = self._errors({"device": "jfet", "bias": "feedback", "idss": "8", "vp": "-4",
                             "vdd": "15", "rd": "2"})
        self.assertTrue(any("not supported" in e.lower() for e in errs))
        self.assertTrue(any("Unknown device" in e for e in self._errors({"device": "mesfet", "bias": "fixed"})))
        self.assertTrue(any("Unknown bias" in e for e in self._errors({"device": "jfet", "bias": "magic"})))

    def test_hidden_fields_are_ignored(self):
        # JFET fixed must not require RS/R1/R2 and must tolerate junk in hidden fields
        out = fet.analyze_values({"device": "jfet", "bias": "fixed", "idss": "8", "vp": "-4",
                                  "vdd": "15", "rd": "2", "vg": "-2", "rs": "oops",
                                  "r1": "", "r2": "x", "vt": "bad", "k": ""}, "ma")
        self.assertEqual(out["errors"], [])
        self.assertAlmostEqual(out["result"]["idq"], 2.0, places=9)


class TestUnits(unittest.TestCase):
    def test_si_mode_gives_same_physical_result(self):
        values = {"device": "jfet", "bias": "self", "idss": "0.008", "vp": "-4",
                  "vdd": "15", "rd": "2000", "rs": "1000"}
        out = fet.analyze_values(values, "si")
        self.assertEqual(out["errors"], [])
        r = out["result"]
        self.assertEqual(r["status"], "VALID")
        self.assertAlmostEqual(r["idq"], 2.0, places=9)              # internal mA
        self.assertAlmostEqual(r["idq_display"], 0.002, places=12)    # displayed A
        self.assertAlmostEqual(r["vgsq"], -2.0, places=9)
        self.assertAlmostEqual(r["vdsq"], 9.0, places=9)
        self.assertEqual(r["units"], "si")

    def test_emosfet_k_in_si_units(self):
        values = {"device": "emosfet", "bias": "fixed", "vt": "2", "k": "0.001",
                  "vdd": "15", "rd": "2000", "vg": "4"}
        out = fet.analyze_values(values, "si")
        self.assertEqual(out["errors"], [])
        r = out["result"]
        self.assertAlmostEqual(r["idq"], 4.0, places=9)
        self.assertAlmostEqual(r["idq_display"], 0.004, places=12)
        self.assertEqual(r["status"], "VALID")

    def test_convert_values_round_trip_covers_all_unit_dependent_fields(self):
        values = {"device": "emosfet", "bias": "divider", "idss": "8", "vp": "-4",
                  "vt": "2", "k": "0.5", "vdd": "15", "vg": "0", "rd": "2", "rs": "0.5",
                  "r1": "200", "r2": "100"}
        si = fet.convert_values(values, "ma", "si")
        self.assertAlmostEqual(float(si["k"]), 0.0005, places=12)
        self.assertAlmostEqual(float(si["idss"]), 0.008, places=12)
        self.assertAlmostEqual(float(si["rd"]), 2000.0, places=9)
        self.assertAlmostEqual(float(si["rs"]), 500.0, places=9)
        self.assertAlmostEqual(float(si["r1"]), 200000.0, places=9)
        self.assertAlmostEqual(float(si["r2"]), 100000.0, places=9)
        self.assertEqual(si["vdd"], "15")  # voltages unchanged
        self.assertEqual(si["vt"], "2")
        back = fet.convert_values(si, "si", "ma")
        for key in ("idss", "k", "rd", "rs", "r1", "r2", "vdd", "vt"):
            self.assertAlmostEqual(float(back[key]), float(values[key]), places=9, msg=key)
        self.assertEqual(back["device"], "emosfet")
        # junk text is preserved so validation can report it
        junk = fet.convert_values({"k": "abc", "rd": ""}, "ma", "si")
        self.assertEqual(junk["k"], "abc")
        self.assertEqual(junk["rd"], "")


class TestDeviceCurrent(unittest.TestCase):
    def test_shockley_and_threshold_models(self):
        self.assertEqual(fet.device_current("jfet", {"idss": 8.0, "vp": -4.0}, -5.0), 0.0)
        self.assertEqual(fet.device_current("jfet", {"idss": 8.0, "vp": -4.0}, -4.0), 0.0)
        self.assertAlmostEqual(fet.device_current("jfet", {"idss": 8.0, "vp": -4.0}, -2.0), 2.0)
        self.assertAlmostEqual(fet.device_current("dmosfet", {"idss": 8.0, "vp": -4.0}, 1.0), 12.5)
        self.assertEqual(fet.device_current("dmosfet", {"idss": 8.0, "vp": -4.0}, -4.0), 0.0)
        self.assertEqual(fet.device_current("emosfet", {"vt": 2.0, "k": 1.0}, 2.0), 0.0)
        self.assertEqual(fet.device_current("emosfet", {"vt": 2.0, "k": 1.0}, 1.0), 0.0)
        self.assertAlmostEqual(fet.device_current("emosfet", {"vt": 2.0, "k": 1.0}, 4.0), 4.0)


if __name__ == "__main__":
    unittest.main()
