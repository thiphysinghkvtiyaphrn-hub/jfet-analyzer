#!/usr/bin/env python3
"""Lab 06 CLI — FET Bias & Q-Point Analyzer (reference check for the web app).

Examples:
    python lab06.py --case EE02
    python lab06.py --all
    python lab06.py --case EE03 --json
    python lab06.py --case EE02 --vdd 6
    python lab06.py --device emosfet --bias feedback --vdd 12 --rd 2 --vt 2 --k 1
    python lab06.py --case EE02 --units si
"""
from __future__ import annotations

import argparse
import json
import sys
from typing import Dict, List

from src.fet_lab06 import (
    BASELINE_VALUES,
    BIAS_LABELS,
    CASE_ORDER,
    DEVICE_LABELS,
    FIELD_ORDER,
    PRESETS,
    SUPPORTED_BIASES,
    analyze_values,
    convert_values,
)

SHORT_DEVICE = {"jfet": "JFET", "dmosfet": "d-MOSFET", "emosfet": "e-MOSFET"}
SHORT_BIAS = {"fixed": "Fixed", "self": "Self", "divider": "Divider", "feedback": "Feedback"}


def format_current(value: float, units: str) -> str:
    return f"{value:.6f} A" if units == "si" else f"{value:.3f} mA"


def print_single(out: dict) -> None:
    r = out["result"]
    units = out["units"]
    print(f"=== {r['case']} · {r['device_label']} · {r['bias_label']} ===")
    print(f"IDQ  = {format_current(r['idq_display'], units)}")
    print(f"VGSQ = {r['vgsq']:.3f} V")
    print(f"VDSQ = {r['vdsq']:.3f} V")
    print(f"VG   = {r['vg']:.3f} V, VS = {r['vs']:.3f} V, VD = {r['vd']:.3f} V")
    if r["message"]:
        print(f"STATUS: {r['status']} — {r['message']}")
    else:
        print(f"STATUS: {r['status']}")


def print_table(outs: List[dict]) -> None:
    units = outs[0]["units"]
    unit_label = "A" if units == "si" else "mA"
    print(f"{'Case':<5} {'Device':<9} {'Bias':<9} {'IDQ (' + unit_label + ')':>12} "
          f"{'VGSQ (V)':>9} {'VDSQ (V)':>9}  STATUS")
    print("-" * 72)
    for out in outs:
        r = out["result"]
        idq = f"{r['idq_display']:.6f}" if units == "si" else f"{r['idq_display']:.3f}"
        print(f"{r['case']:<5} {SHORT_DEVICE[r['device']]:<9} {SHORT_BIAS[r['bias']]:<9} "
              f"{idq:>12} {r['vgsq']:>9.3f} {r['vdsq']:>9.3f}  {r['status']}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="lab06.py",
        description="Lab 06 — N-channel FET Bias & Q-Point Analyzer (CLI reference).",
    )
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--case", choices=CASE_ORDER, help="Run a reference case EE01–EE09")
    group.add_argument("--all", action="store_true", help="Run and tabulate EE01–EE09")
    parser.add_argument("--device", choices=list(DEVICE_LABELS), help="Custom run: FET family")
    parser.add_argument("--bias", choices=list(BIAS_LABELS), help="Custom run: bias method")
    parser.add_argument("--units", choices=["ma", "si"], default="ma",
                        help="ma = mA/kOhm/V (default), si = A/Ohm/V with K in A/V^2")
    parser.add_argument("--json", action="store_true", help="Print the full result as JSON")
    for field in FIELD_ORDER:
        parser.add_argument(f"--{field}", dest=field, default=None,
                            help=f"Override input {field.upper()} (in selected units)")
    return parser


def _apply_overrides(values: Dict[str, str], args: argparse.Namespace) -> None:
    for field in FIELD_ORDER:
        override = getattr(args, field)
        if override is not None:
            values[field] = str(override)


def _print_errors(out: dict) -> None:
    for err in out["errors"]:
        sys.stderr.write(f"ERROR: {err}\n")


def main(argv: List[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.all:
        outs = []
        for case in CASE_ORDER:
            preset = PRESETS[case]
            values = {"device": preset["device"], "bias": preset["bias"]}
            values.update(preset["values"])
            if args.units == "si":
                values = convert_values(values, "ma", "si")
            _apply_overrides(values, args)
            out = analyze_values(values, args.units)
            if out["errors"]:
                _print_errors(out)
                return 2
            outs.append(out)
        if args.json:
            print(json.dumps(outs, indent=2, ensure_ascii=False))
        else:
            print_table(outs)
        return 0

    if args.case:
        preset = PRESETS[args.case]
        values = {"device": preset["device"], "bias": preset["bias"]}
        values.update(preset["values"])
        if args.units == "si":
            values = convert_values(values, "ma", "si")
        _apply_overrides(values, args)
    else:
        if not args.device or not args.bias:
            parser.error("provide --case EE01..EE09, --all, or both --device and --bias")
        if args.bias not in SUPPORTED_BIASES[args.device]:
            supported = ", ".join(SUPPORTED_BIASES[args.device])
            sys.stderr.write(
                f"ERROR: Bias '{args.bias}' is not supported for {args.device} "
                f"(supported: {supported})\n"
            )
            return 2
        values = dict(BASELINE_VALUES)
        if args.units == "si":
            values = convert_values(values, "ma", "si")
        values["device"] = args.device
        values["bias"] = args.bias
        _apply_overrides(values, args)

    out = analyze_values(values, args.units)
    if out["errors"]:
        _print_errors(out)
        return 2
    if args.json:
        print(json.dumps(out, indent=2, ensure_ascii=False))
    else:
        print_single(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
