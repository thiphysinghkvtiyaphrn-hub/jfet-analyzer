"""Independent verifier: recompute every case from the equations and compare
with what the program actually returns.

Given data (from docs/design.md / docs/validation.md):
  IDSS = 8 mA, VP = -4 V, RD = 2 kOhm, RS = 1 kOhm
  J4: VDD = 15 V   J5: VDD = 6 V   VGS range = [-4, 0] V (9 points)

The expected values are recomputed independently:
  - transfer: direct Shockley formula (not the program's function)
  - self-bias: closed-form quadratic formula (not the program's bisection)
  - status: direct VDS >= VGS - VP test

Usage:
    python verify.py
Exit code 0 = all checks PASS, 1 = at least one FAIL.
"""
from __future__ import annotations

import math
import subprocess
import sys

from src.jfet_model import transfer_curve, transfer_current
from src.self_bias import check_operating_region, solve_q_point
from src.units import validate

# ---------- Given data ----------
IDSS = 8.0        # mA
VP = -4.0         # V
RD = 2.0          # kOhm
RS = 1.0          # kOhm
VDD_J4 = 15.0     # V
VDD_J5 = 6.0      # V
VGS_LO, VGS_HI = -4.0, 0.0  # V
STEPS = 9
TOL = 1e-6


# ---------- Independent equation helpers ----------
def eq_transfer(idss: float, vp: float, vgs: float) -> float:
    """ID (mA) from Shockley's equation directly; cutoff for VGS <= VP."""
    if vgs > 0:
        raise ValueError("VGS > 0")
    if vgs <= vp:
        return 0.0
    return idss * (1.0 - vgs / vp) ** 2


def eq_self_bias(idss: float, vp: float, rd: float, rs: float, vdd: float):
    """Closed-form quadratic solution of ID = IDSS*(1 + ID*RS/VP)^2.

    Returns (idq, vgsq, vdsq, status) for the physical root VP <= VGS <= 0.
    """
    if rs == 0.0:
        idq, vgsq = idss, 0.0
    else:
        a = idss * (rs / vp) ** 2
        b = 2.0 * idss * rs / vp - 1.0
        c = idss
        disc = b * b - 4.0 * a * c
        roots = [(-b + math.sqrt(disc)) / (2.0 * a), (-b - math.sqrt(disc)) / (2.0 * a)]
        physical = [(i, -i * rs) for i in roots if vp - TOL <= -i * rs <= 0.0 + TOL and i >= -TOL]
        if len(physical) != 1:
            raise ValueError(f"expected exactly 1 physical root, got {physical}")
        idq, vgsq = physical[0]
    vdsq = vdd - idq * (rd + rs)
    status = "VALID" if vdsq >= vgsq - vp else "WARNING"
    return idq, vgsq, vdsq, status


# ---------- Comparison helpers ----------
results: list[tuple[str, str, str, bool]] = []


def record(case: str, expected: str, actual: str, passed: bool) -> None:
    results.append((case, expected, actual, passed))


def close(a: float, b: float, tol: float = TOL) -> bool:
    return abs(a - b) <= tol


def run_cli(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "-m", "src.cli", *args], capture_output=True, text=True
    )


def raises(exc_type, fn, *args) -> tuple[bool, str]:
    try:
        fn(*args)
    except exc_type as exc:
        return True, f"{exc_type.__name__}: {exc}"
    return False, "no error raised"


def main() -> int:
    # J1-J3: single-point transfer values
    for name, vgs in (("J1 VGS=0", 0.0), ("J2 VGS=VP=-4", -4.0), ("J3 VGS=-2", -2.0)):
        exp = eq_transfer(IDSS, VP, vgs)
        act = transfer_current(IDSS, VP, vgs)
        record(name, f"ID={exp:.3f} mA", f"ID={act:.3f} mA", close(exp, act, 1e-9))

    # Full loop curve: every point must satisfy Shockley
    curve = transfer_curve(IDSS, VP, VGS_LO, VGS_HI, STEPS)
    max_err = max(abs(id_ - eq_transfer(IDSS, VP, vgs)) for vgs, id_ in curve)
    endpoints_ok = close(curve[0][0], VGS_LO, 1e-12) and close(curve[-1][0], VGS_HI, 1e-12)
    record(
        f"Curve {STEPS} pts [{VGS_LO:g},{VGS_HI:g}]",
        "max |ID - eq| = 0",
        f"max err={max_err:.1e}",
        len(curve) == STEPS and endpoints_ok and max_err < 1e-9,
    )

    # J4: self-bias valid case (VDD = 15 V)
    e_idq, e_vgsq, e_vdsq, e_status = eq_self_bias(IDSS, VP, RD, RS, VDD_J4)
    a_idq, a_vgsq = solve_q_point(VDD_J4, RD, RS, IDSS, VP)
    region = check_operating_region(a_idq, a_vgsq, VDD_J4, RD, RS, VP)
    record(
        "J4 Q-point (VDD=15)",
        f"IDQ={e_idq:.3f} mA, VGSQ={e_vgsq:.3f} V",
        f"IDQ={a_idq:.3f} mA, VGSQ={a_vgsq:.3f} V",
        close(a_idq, e_idq, 1e-5) and close(a_vgsq, e_vgsq, 1e-5),
    )
    record(
        "J4 VDSQ + status",
        f"VDSQ={e_vdsq:.3f} V, {e_status}",
        f"VDSQ={region['vdsq']:.3f} V, {region['status']}",
        close(region["vdsq"], e_vdsq) and region["status"] == e_status,
    )

    # J5: VDD = 6 V -> VDS < VGS - VP -> WARNING (same physical root)
    e_idq5, e_vgsq5, e_vdsq5, e_status5 = eq_self_bias(IDSS, VP, RD, RS, VDD_J5)
    a_idq5, a_vgsq5 = solve_q_point(VDD_J5, RD, RS, IDSS, VP)
    region5 = check_operating_region(a_idq5, a_vgsq5, VDD_J5, RD, RS, VP)
    record(
        "J5 Q-point + VDSQ + status",
        f"VDSQ={e_vdsq5:.3f} V, {e_status5}",
        f"VDSQ={region5['vdsq']:.3f} V, {region5['status']}",
        close(region5["vdsq"], e_vdsq5)
        and region5["status"] == e_status5
        and "VGS - VP" in region5["message"],
    )

    # J6: invalid inputs must be rejected
    ok, msg = raises(ValueError, transfer_current, IDSS, VP, 1.0)
    record("J6 VGS=+1 rejected", "ValueError", msg.split(":")[0] if ok else msg, ok)
    ok, msg = raises(ValueError, transfer_curve, IDSS, VP, 1.0, 2.0, 5)
    record("J6 range [1,2] rejected", "ValueError", msg.split(":")[0] if ok else msg, ok)
    vp_errors = validate(IDSS, 4.0, RD, RS, VDD_J4)
    record("J6 VP=+4 rejected", "VP must be < 0", vp_errors[0] if vp_errors else "no error", bool(vp_errors))
    idss_errors = validate(0.0, VP, RD, RS, VDD_J4)
    record("J6 IDSS=0 rejected", "IDSS must be > 0", idss_errors[0] if idss_errors else "no error", bool(idss_errors))
    r = run_cli("--vp", "4", "--vdd", "15", "--rd", "2", "--rs", "1")
    record("J6 CLI --vp 4", "exit 2 + ERROR VP", f"exit {r.returncode}" + (" + ERROR VP" if "VP" in r.stderr else ""),
           r.returncode == 2 and "VP" in r.stderr)

    # Same circuit in SI units (--units si): 0.008 A, 2000 Ohm, 1000 Ohm
    r = run_cli("--units", "si", "--idss", "0.008", "--vp", "-4", "--vdd", "15", "--rd", "2000", "--rs", "1000")
    si_ok = (
        r.returncode == 0
        and "IDQ = 0.002000 A" in r.stdout
        and "VGSQ = -2.000 V" in r.stdout
        and "VDSQ = 9.000 V" in r.stdout
        and "STATUS: VALID" in r.stdout
    )
    record("SI units 0.008A/2000/1000 Ohm", "IDQ=0.002 A, VDSQ=9 V, VALID",
           "IDQ=0.002000 A, VDSQ=9.000 V, VALID" if si_ok else "mismatch", si_ok)

    # ---------- Report ----------
    w_case = max(len("Case"), *(len(r[0]) for r in results)) + 2
    w_exp = max(len("Expected (equation)"), *(len(r[1]) for r in results)) + 2
    w_act = max(len("Actual (program)"), *(len(r[2]) for r in results)) + 2
    line = "-" * (2 + 2 + w_case + w_exp + w_act + 8)
    print(f"{'#':>2}  {'Case':<{w_case}} {'Expected (equation)':<{w_exp}} {'Actual (program)':<{w_act}} Result")
    print(line)
    for i, (case, exp, act, ok) in enumerate(results, 1):
        print(f"{i:>2}  {case:<{w_case}} {exp:<{w_exp}} {act:<{w_act}} {'PASS' if ok else 'FAIL'}")
    failed = sum(1 for *_, ok in results if not ok)
    print(line)
    print(f"Total: {len(results)} checks | PASS: {len(results) - failed} | FAIL: {failed}")
    print("RESULT: ALL CHECKS PASSED" if failed == 0 else "RESULT: SOME CHECKS FAILED")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
