#!/usr/bin/env python3
"""Independent equation check for Lab 06 (FET Bias & Q-Point Analyzer).

Expected values below were worked out separately from the solver (closed
form / hand calculation from the Lab 06 equations).  Each case is also
checked by substituting the program's answer back into the device equation,
the bias relation and the node-voltage / saturation equations.

Run:  python verify_lab06.py       -> "RESULT: ALL CHECKS PASSED" (exit 0)
"""
from __future__ import annotations

import math
import sys
from typing import Any, Callable, Dict, List

from src.fet_lab06 import PRESETS, analyze_values

PASS = 0
FAIL = 0
LINES: List[str] = []


def check(name: str, condition: bool, detail: str = "") -> None:
    global PASS, FAIL
    if condition:
        PASS += 1
        LINES.append(f"[PASS] {name}")
    else:
        FAIL += 1
        LINES.append(f"[FAIL] {name}" + (f" — {detail}" if detail else ""))


def close(a: float, b: float, tol: float = 1e-4) -> bool:
    return abs(a - b) <= tol * max(1.0, abs(a), abs(b))


def run(case: str, units: str = "ma", **overrides: str) -> Dict[str, Any]:
    preset = PRESETS[case]
    values = {"device": preset["device"], "bias": preset["bias"]}
    values.update(preset["values"])
    values.update(overrides)
    out = analyze_values(values, units)
    if out["errors"]:
        raise RuntimeError(f"{case}: unexpected errors {out['errors']}")
    return out["result"]


def bias_relation(result: Dict[str, Any]) -> float:
    """Independent VGS = c - Reff*ID from the raw internal inputs."""
    p = result["params"]
    device, bias = result["device"], result["bias"]
    vdd, rd, rs = p["vdd"], p["rd"], p["rs"]
    if bias == "fixed":
        c, reff = p["vg"], 0.0
    elif bias == "self":
        c, reff = 0.0, rs
    elif bias == "divider":
        c, reff = vdd * p["r2"] / (p["r1"] + p["r2"]), rs
    else:  # feedback (RS is grounded in the feedback circuit)
        c, reff = vdd, rd
    return c - reff * result["idq"]


def device_residual(result: Dict[str, Any]) -> float:
    """Independent device-equation residual IDQ - f(VGSQ) in mA."""
    p = result["params"]
    vgs = result["vgsq"]
    if result["device"] in ("jfet", "dmosfet"):
        id_model = 0.0 if vgs <= p["vp"] else p["idss"] * (1.0 - vgs / p["vp"]) ** 2
    else:
        id_model = 0.0 if vgs <= p["vt"] else p["k"] * (vgs - p["vt"]) ** 2
    return result["idq"] - id_model


# ---------------------------------------------------------------------------
# 1) EE01-EE09: expected Q-points (hand/closed-form), residuals and nodes
# ---------------------------------------------------------------------------
# (IDQ mA, VGSQ V, VDSQ V, VG V, VS V, VD V)
EXPECTED = {
    "EE01": (2.0, -2.0, 11.0, -2.0, 0.0, 11.0),
    "EE02": (2.0, -2.0, 9.0, 0.0, 2.0, 11.0),
    "EE03": (4.127017, -1.127017, 6.745967, 3.0, 4.127017, 10.872983),
    "EE04": (12.5, 1.0, 8.75, 1.0, 0.0, 8.75),
    "EE05": (2.0, -2.0, 9.0, 0.0, 2.0, 11.0),
    "EE06": (11.266028, 0.746794, 7.113780, 3.0, 2.253206, 9.366986),
    "EE07": (4.0, 4.0, 7.0, 4.0, 0.0, 7.0),
    "EE08": (2.0, 4.0, 10.0, 5.0, 1.0, 11.0),
    "EE09": (4.0, 4.0, 4.0, 4.0, 0.0, 4.0),
}

for case, (idq, vgsq, vdsq, vg, vs, vd) in EXPECTED.items():
    r = run(case)
    values_ok = (
        close(r["idq"], idq) and close(r["vgsq"], vgsq) and close(r["vdsq"], vdsq)
        and close(r["vg"], vg) and close(r["vs"], vs) and close(r["vd"], vd)
        and r["status"] == "VALID"
    )
    check(f"{case} expected Q-point (ID={idq:.3f} mA, VGS={vgsq:.3f} V, VDS={vdsq:.3f} V)",
          values_ok, f"got ID={r['idq']:.6f}, VGS={r['vgsq']:.6f}, VDS={r['vdsq']:.6f}, "
                     f"VG={r['vg']:.6f}, VS={r['vs']:.6f}, VD={r['vd']:.6f}, status={r['status']}")
    check(f"{case} device equation residual", abs(device_residual(r)) < 1e-7,
          f"residual={device_residual(r):.3e} mA")
    check(f"{case} bias relation VGS = c - Reff*ID", abs(r["vgsq"] - bias_relation(r)) < 1e-7,
          f"VGS={r['vgsq']:.6f}, bias={bias_relation(r):.6f}")
    nodes_ok = (
        close(r["vg"] - r["vs"], r["vgsq"], 1e-7)
        and close(r["vd"] - r["vs"], r["vdsq"], 1e-7)
        and close(r["vdsq"], r["params"]["vdd"] - r["idq"] * (r["params"]["rd"] + r["params"]["rs"]), 1e-7)
        and r["vdsq"] >= r["limit"] - 1e-9
    )
    check(f"{case} node voltages, VDS and saturation check", nodes_ok,
          f"VG-VS={r['vg']-r['vs']:.6f}, VD-VS={r['vd']-r['vs']:.6f}, VDS={r['vdsq']:.6f}")

# ---------------------------------------------------------------------------
# 2) Bias / device specific principles
# ---------------------------------------------------------------------------
r_ee03 = run("EE03")
check("EE03 voltage divider VG = 15*100/(400+100) = 3 V and VG != VGS",
      close(r_ee03["params"]["vg_node"], 3.0, 1e-9) and not close(r_ee03["vg"], r_ee03["vgsq"], 1e-2),
      f"VG={r_ee03['vg']}, VGS={r_ee03['vgsq']}")
r_ee03_roots = r_ee03["quadratic"]["roots"]
check("EE03 rejects the root VGS < VP (ID ~ 11.873 mA, VGS ~ -8.873 V)",
      any((not root["accepted"]) and close(root["id"], 11.873, 1e-3) and root["vgs"] < -4.0
          for root in r_ee03_roots))
r_ee08 = run("EE08")
check("EE08 picks ID = 2 mA and rejects the spurious quadratic root ID = 18 mA (VGS = -4 V <= VT)",
      close(r_ee08["idq"], 2.0, 1e-9)
      and any((not root["accepted"]) and close(root["id"], 18.0, 1e-9) and root["vgs"] <= 2.0
              for root in r_ee08["quadratic"]["roots"]))
r_ee09 = run("EE09")
check("EE09 feedback VGS = VD = VDD - ID*RD = 4 V and rejects ID = 6.25 mA (VGS = -0.5 V)",
      close(r_ee09["vgsq"], 4.0, 1e-9) and close(r_ee09["vg"], r_ee09["vd"], 1e-9)
      and close(r_ee09["vdsq"], 4.0, 1e-9)
      and any((not root["accepted"]) and close(root["id"], 6.25, 1e-6) and close(root["vgs"], -0.5, 1e-6)
              for root in r_ee09["quadratic"]["roots"]))
check("EE04 d-MOSFET operates with positive VGS = +1 V (ID = 12.5 mA)",
      run("EE04")["vgsq"] > 0 and close(run("EE04")["idq"], 12.5, 1e-9))
check("EE06 d-MOSFET divider operates with positive VGS (+0.747 V) and VG = 3 V",
      run("EE06")["vgsq"] > 0.7 and close(run("EE06")["vg"], 3.0, 1e-9))

# ---------------------------------------------------------------------------
# 3) Cutoff cases
# ---------------------------------------------------------------------------
r = run("EE07", vg="2")
check("EE07 cutoff at VG = VT = 2 V: ID = 0, VGS = 2 V, VDS = VDD = 15 V, status CUTOFF",
      r["status"] == "CUTOFF" and r["idq"] == 0 and close(r["vgsq"], 2.0, 1e-9)
      and close(r["vdsq"], 15.0, 1e-9) and close(r["vd"], 15.0, 1e-9))
r = run("EE07", vg="1.5")
check("EE07 cutoff below VT (VG = 1.5 V): ID = 0, status CUTOFF",
      r["status"] == "CUTOFF" and r["idq"] == 0 and close(r["vgsq"], 1.5, 1e-9))
r = run("EE01", vg="-5")
check("EE01 JFET fixed bias below pinch-off (VG = -5 V <= VP = -4 V): cutoff, ID = 0",
      r["status"] == "CUTOFF" and r["idq"] == 0 and close(r["vgsq"], -5.0, 1e-9))
r = run("EE09", vdd="2")
check("EE09 feedback cutoff when VDD = VT = 2 V: ID = 0, VDS = VDD = 2 V, status CUTOFF",
      r["status"] == "CUTOFF" and r["idq"] == 0 and close(r["vgsq"], 2.0, 1e-9)
      and close(r["vdsq"], 2.0, 1e-9))

# ---------------------------------------------------------------------------
# 4) Operating-region warnings and model limits
# ---------------------------------------------------------------------------
r6 = run("EE02", vdd="6")
check("EE02 VDD = 6 V -> WARNING (VDS = 0 V < VGS - VP = 2 V), not VALID",
      r6["status"] == "WARNING" and not r6["saturation"] and close(r6["vdsq"], 0.0, 1e-9)
      and close(r6["limit"], 2.0, 1e-9) and close(r6["idq"], 2.0, 1e-9))
r7 = run("EE02", vdd="7")
check("EE02 VDD = 7 V -> WARNING (VDS = 1 V < 2 V)",
      r7["status"] == "WARNING" and close(r7["vdsq"], 1.0, 1e-9))
r8 = run("EE02", vdd="8")
check("EE02 VDD = 8 V -> VALID boundary (VDS = 2 V = VGS - VP)",
      r8["status"] == "VALID" and r8["saturation"] and close(r8["vdsq"], 2.0, 1e-9))
r = run("EE07", vdd="5")
check("EE07 VDD = 5 V -> WARNING (VDS = -3 V < VGS - VT = 2 V)",
      r["status"] == "WARNING" and close(r["vdsq"], -3.0, 1e-9) and "VT" in r["message"])
r = run("EE01", vg="1")
check("EE01 JFET fixed VG = +1 V -> OUT_OF_MODEL (N-JFET forward gate bias not covered)",
      r["status"] == "OUT_OF_MODEL" and r["vgsq"] > 0 and r["saturation"] is None)

# ---------------------------------------------------------------------------
# 5) Sensitivity (direction + values)
# ---------------------------------------------------------------------------
r_lo = run("EE02", rs="0.8")
r_hi = run("EE02", rs="1.2")
check("EE02 RS 0.8 kOhm -> ID ~ 2.312 mA, VGS ~ -1.850 V (ID up, VGS less negative)",
      close(r_lo["idq"], 2.312, 2e-3) and close(r_lo["vgsq"], -1.850, 2e-3)
      and r_lo["status"] == "VALID")
check("EE02 RS 1.2 kOhm -> ID ~ 1.767 mA, VGS ~ -2.120 V (ID down, VGS more negative)",
      close(r_hi["idq"], 1.767, 2e-3) and close(r_hi["vgsq"], -2.120, 2e-3)
      and r_hi["status"] == "VALID")
r_vt3 = run("EE07", vt="3")
check("EE07 VT 2 -> 3 V: ID drops 4 mA -> 1 mA = K(VG - VT)^2",
      close(r_vt3["idq"], 1.0, 1e-9) and r_vt3["status"] == "VALID")
r_vt5 = run("EE07", vt="5")
check("EE07 VT 2 -> 5 V (> VG = 4 V): cutoff, ID = 0",
      r_vt5["status"] == "CUTOFF" and r_vt5["idq"] == 0)
r_vg5 = run("EE07", vg="5")
check("EE07 VG 4 -> 5 V: ID increases 4 mA -> 9 mA and region WARNING (VDS = -3 V)",
      close(r_vg5["idq"], 9.0, 1e-9) and r_vg5["status"] == "WARNING")
r_vdd = run("EE02", vdd="10")
check("EE02 VDD 15 -> 10 V: ID, VGS unchanged (2 mA, -2 V), VDS drops to 4 V",
      close(r_vdd["idq"], 2.0, 1e-9) and close(r_vdd["vgsq"], -2.0, 1e-9)
      and close(r_vdd["vdsq"], 4.0, 1e-9) and r_vdd["status"] == "VALID")

# ---------------------------------------------------------------------------
# 6) Units and validation
# ---------------------------------------------------------------------------
si_values = {"device": "jfet", "bias": "self", "idss": "0.008", "vp": "-4",
             "vdd": "15", "rd": "2000", "rs": "1000"}
out_si = analyze_values(si_values, "si")
r_si = out_si["result"]
check("EE02 in SI units (0.008 A, 2000 Ohm, 1000 Ohm) -> same Q-point, IDQ shown as 0.002 A",
      not out_si["errors"] and r_si is not None and close(r_si["idq"], 2.0, 1e-9)
      and close(r_si["idq_display"], 0.002, 1e-12) and close(r_si["vdsq"], 9.0, 1e-9)
      and r_si["status"] == "VALID")
bad = analyze_values({"device": "jfet", "bias": "self", "idss": "8", "vp": "4",
                      "vdd": "15", "rd": "2", "rs": "1"}, "ma")
check("Invalid input VP = +4 V is rejected (errors reported, no result)",
      bool(bad["errors"]) and bad["result"] is None and any("VP must be < 0" in e for e in bad["errors"]))
bad2 = analyze_values({"device": "emosfet", "bias": "fixed", "vt": "2", "k": "0",
                       "vg": "4", "vdd": "15", "rd": "2"}, "ma")
check("Invalid input K = 0 is rejected (errors reported, no result)",
      bool(bad2["errors"]) and bad2["result"] is None and any("K must be > 0" in e for e in bad2["errors"]))
bad3 = analyze_values({"device": "jfet", "bias": "feedback", "idss": "8", "vp": "-4",
                       "vdd": "15", "rd": "2"}, "ma")
check("Unsupported pair (JFET + Feedback) is rejected",
      bool(bad3["errors"]) and bad3["result"] is None and any("not supported" in e.lower() for e in bad3["errors"]))

# ---------------------------------------------------------------------------
# Report
# ---------------------------------------------------------------------------
for line in LINES:
    print(line)
print("-" * 64)
print(f"Total: {PASS + FAIL} checks | PASS: {PASS} | FAIL: {FAIL}")
print("RESULT: ALL CHECKS PASSED" if FAIL == 0 else "RESULT: SOME CHECKS FAILED")
sys.exit(0 if FAIL == 0 else 1)
