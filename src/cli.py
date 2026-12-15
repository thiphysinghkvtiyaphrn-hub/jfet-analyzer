from __future__ import annotations

import argparse
import os
import sys
from typing import List, Tuple

from .jfet_model import transfer_curve
from .self_bias import check_operating_region, solve_q_point
from .units import to_display, to_internal, validate


def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="jfet-analyzer",
        description="N-channel JFET transfer curve and DC self-bias analyzer (Shockley model).",
    )
    p.add_argument("--idss", type=float, default=8.0, help="IDSS (mA in --units ma, A in --units si). Default: 8")
    p.add_argument("--vp", type=float, default=-4.0, help="Pinch-off voltage VP in V (must be < 0). Default: -4")
    p.add_argument("--vgs-min", type=float, default=None, help="Minimum VGS for curve (V). Default: VP")
    p.add_argument("--vgs-max", type=float, default=0.0, help="Maximum VGS for curve (V). Default: 0")
    p.add_argument("--steps", type=int, default=9, help="Number of curve points including endpoints. Default: 9")
    p.add_argument("--vdd", type=float, default=15.0, help="Supply voltage VDD in V. Default: 15")
    p.add_argument("--rd", type=float, default=2.0, help="Drain resistor RD (kOhm in ma, Ohm in si). Default: 2")
    p.add_argument("--rs", type=float, default=1.0, help="Source resistor RS (kOhm in ma, Ohm in si). Default: 1")
    p.add_argument("--units", choices=["ma", "si"], default="ma", help="Unit system for current/resistance I/O. Default: ma")
    p.add_argument("--plot", action="store_true", help="Save transfer curve plot as PNG")
    p.add_argument("--out", default="outputs/transfer_curve.png", help="Output PNG path when --plot is used")
    return p


def _format_table(curve: List[Tuple[float, float]], units: str) -> str:
    current_label = "ID (mA)" if units == "ma" else "ID (A)"
    lines = [f"{'VGS (V)':>10} | {current_label:>12}", "-" * 27]
    for vgs, id_internal in curve:
        id_disp = to_display(id_internal, "current", units)
        if units == "ma":
            lines.append(f"{vgs:10.3f} | {id_disp:12.3f}")
        else:
            lines.append(f"{vgs:10.3f} | {id_disp:12.6f}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    units = args.units
    idss = to_internal(args.idss, "current", units)
    vp = float(args.vp)  # voltage, unchanged
    vdd = float(args.vdd)
    rd = to_internal(args.rd, "resistance", units)
    rs = to_internal(args.rs, "resistance", units)

    errors = validate(idss, vp, rd, rs, vdd)
    if errors:
        for err in errors:
            print(f"ERROR: {err}", file=sys.stderr)
        return 2

    vgs_min = float(args.vgs_min) if args.vgs_min is not None else vp
    vgs_max = float(args.vgs_max)

    # Clamp the requested VGS range to the physically valid plotting range [VP, 0].
    requested = (vgs_min, vgs_max)
    lo = max(vgs_min, vp)
    hi = min(vgs_max, 0.0)
    if requested != (lo, hi):
        print(
            f"NOTE: VGS range clamped to [{lo:g}, {hi:g}] V (valid Shockley range is [VP, 0] = [{vp:g}, 0]).",
        )

    try:
        curve = transfer_curve(idss, vp, lo, hi, args.steps)
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    print("=== N-channel JFET Transfer Characteristic ===")
    print(f"IDSS = {to_display(idss, 'current', units):g} {'mA' if units=='ma' else 'A'} | VP = {vp:g} V | units = {units}")
    print(_format_table(curve, units))

    # Self-bias Q-point (FR-02 / FR-03)
    print()
    print("=== DC Self-Bias (Shockley + circuit) ===")
    print(
        f"VDD = {vdd:g} V | RD = {to_display(rd, 'resistance', units):g} {'kOhm' if units=='ma' else 'Ohm'}"
        f" | RS = {to_display(rs, 'resistance', units):g} {'kOhm' if units=='ma' else 'Ohm'}"
    )
    try:
        idq, vgsq = solve_q_point(vdd, rd, rs, idss, vp)
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        print("STATUS: ERROR")
        return 2

    region = check_operating_region(idq, vgsq, vdd, rd, rs, vp)
    vdsq = region["vdsq"]
    status = region["status"]
    message = region["message"]

    idq_disp = to_display(idq, "current", units)
    current_unit = "mA" if units == "ma" else "A"
    if units == "ma":
        print(f"IDQ = {idq_disp:.3f} {current_unit}")
    else:
        print(f"IDQ = {idq_disp:.6f} {current_unit}")
    print(f"VGSQ = {vgsq:.3f} V")
    print(f"VDSQ = {vdsq:.3f} V")
    print(f"STATUS: {status}")
    if message:
        print(f"WARNING: {message}")

    if args.plot:
        from .plot import plot_transfer

        # Prepare display curve
        display_curve = [(vgs, to_display(id_mA, "current", units)) for vgs, id_mA in curve]
        current_label = "ID (mA)" if units == "ma" else "ID (A)"
        out_path = args.out
        # Make relative paths resolve from current working directory.
        if not os.path.isabs(out_path):
            out_path = os.path.join(os.getcwd(), out_path)
        saved = plot_transfer(
            display_curve,
            out_path,
            current_label=current_label,
            voltage_label="VGS (V)",
            q_point=(vgsq, idq_disp),
        )
        print(f"Plot saved: {saved}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
