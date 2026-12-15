"""JFET transfer characteristic ONLY: ID (mA) vs VGS (V) using Shockley's equation.

Usage:
    python transfer.py --idss 8 --vp -4 --vgs-min -4 --vgs-max 0 --steps 9
"""
from __future__ import annotations

import argparse
import sys

from src.jfet_model import transfer_curve
from src.plot import plot_transfer


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="N-channel JFET transfer curve (Shockley model)")
    p.add_argument("--idss", type=float, default=8.0, help="IDSS in mA (> 0). Default: 8")
    p.add_argument("--vp", type=float, default=-4.0, help="VP in V (< 0). Default: -4")
    p.add_argument("--vgs-min", type=float, default=None, help="Min VGS in V. Default: VP")
    p.add_argument("--vgs-max", type=float, default=0.0, help="Max VGS in V. Default: 0")
    p.add_argument("--steps", type=int, default=9, help="Number of loop points. Default: 9")
    p.add_argument("--out", default="outputs/transfer_curve.png", help="PNG output path")
    a = p.parse_args(argv)

    # Reject invalid parameters (N-channel JFET: IDSS > 0, VP < 0).
    if a.idss <= 0:
        print("ERROR: IDSS must be > 0", file=sys.stderr)
        return 2
    if a.vp >= 0:
        print("ERROR: VP must be < 0 for an N-channel JFET", file=sys.stderr)
        return 2

    vgs_min = a.vp if a.vgs_min is None else a.vgs_min
    lo, hi = max(vgs_min, a.vp), min(a.vgs_max, 0.0)  # valid range: VP <= VGS <= 0
    if lo > hi:
        print(
            f"ERROR: VGS range [{vgs_min:g}, {a.vgs_max:g}] has no overlap with [VP, 0] = [{a.vp:g}, 0]",
            file=sys.stderr,
        )
        return 2
    if (lo, hi) != (vgs_min, a.vgs_max):
        print(f"NOTE: VGS range clamped to [{lo:g}, {hi:g}] V (valid range is [VP, 0])")

    curve = transfer_curve(a.idss, a.vp, lo, hi, a.steps)  # loops over VGS -> (VGS, ID)

    print(f"{'VGS (V)':>8} | {'ID (mA)':>8}")
    print("-" * 21)
    for vgs, id_ma in curve:
        print(f"{vgs:8.3f} | {id_ma:8.3f}")

    saved = plot_transfer(curve, a.out, current_label="ID (mA)", voltage_label="VGS (V)")
    print(f"Plot saved: {saved}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
