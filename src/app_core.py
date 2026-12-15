"""GUI-agnostic analysis routine used by the desktop app (and tests).

Takes raw user inputs in the selected unit system and returns display-ready
results: transfer curve, Q-point, region status, warning message and notes.
"""
from __future__ import annotations

import math
from typing import Any

from .jfet_model import transfer_curve
from .self_bias import check_operating_region, solve_q_point
from .units import to_display, to_internal, validate

# Editable inputs whose unit depends on the selected unit system.
# Voltage fields (vp, vgs_min, vgs_max, vdd) and steps are unit-independent.
UNIT_DEPENDENT_FIELDS = {
    "idss": "current",
    "rd": "resistance",
    "rs": "resistance",
}


def convert_input_values(
    values: dict[str, str],
    from_units: str,
    to_units: str,
) -> dict[str, str]:
    """Convert editable IDSS / RD / RS strings between unit systems ("ma" <-> "si").

    Used when the user switches the unit selector so the numbers already typed
    keep the same physical value (e.g. 8 mA -> 0.008 A, 2 kOhm -> 2000 Ohm).
    All other fields and non-numeric strings are copied unchanged so normal
    validation can report them.
    """
    from_units = str(from_units).strip().lower()
    to_units = str(to_units).strip().lower()
    out = {key: str(value).strip() for key, value in values.items()}
    if (
        from_units == to_units
        or from_units not in ("ma", "si")
        or to_units not in ("ma", "si")
    ):
        return out

    for key, kind in UNIT_DEPENDENT_FIELDS.items():
        if key not in out:
            continue
        try:
            number = float(out[key])
        except ValueError:
            continue
        if not math.isfinite(number):
            continue
        internal = to_internal(number, kind, from_units)
        converted = to_display(internal, kind, to_units)
        out[key] = f"{converted:.10g}"
    return out


def analyze_inputs(
    idss: float,
    vp: float,
    vgs_min: float | None,
    vgs_max: float,
    steps: int,
    vdd: float,
    rd: float,
    rs: float,
    units: str = "ma",
) -> dict[str, Any]:
    """Run transfer-curve + DC self-bias analysis for the GUI.

    Inputs (in the chosen unit system):
      units="ma": idss [mA], rd/rs [kOhm], vp/vdd/vgs [V]
      units="si": idss [A],  rd/rs [Ohm],  vp/vdd/vgs [V]
      vgs_min=None means VP; vgs_max is clamped to 0; range is clamped to [VP, 0].

    Returns dict with display-ready keys: curve, idq_display, vgsq, vdsq,
    status ("VALID"|"WARNING"), message, note, current_label, etc.
    Raises ValueError for invalid parameters or an empty VGS range.
    """
    units = str(units).lower()
    idss_i = to_internal(idss, "current", units)
    rd_i = to_internal(rd, "resistance", units)
    rs_i = to_internal(rs, "resistance", units)
    vp = float(vp)
    vdd = float(vdd)
    steps = int(steps)

    errors = validate(idss_i, vp, rd_i, rs_i, vdd)
    if errors:
        raise ValueError("; ".join(errors))
    if steps < 1:
        raise ValueError("Steps must be >= 1")

    lo_req = vp if vgs_min is None else float(vgs_min)
    hi_req = float(vgs_max)
    lo, hi = max(lo_req, vp), min(hi_req, 0.0)
    if lo > hi:
        raise ValueError(
            f"VGS range [{lo_req:g}, {hi_req:g}] has no overlap with [VP, 0] = [{vp:g}, 0]"
        )
    clamped = (lo, hi) != (lo_req, hi_req)
    note = (
        f"NOTE: VGS range clamped to [{lo:g}, {hi:g}] V (valid range is [VP, 0])"
        if clamped
        else ""
    )

    curve_internal = transfer_curve(idss_i, vp, lo, hi, steps)
    curve = [(vgs, to_display(id_ma, "current", units)) for vgs, id_ma in curve_internal]

    idq_i, vgsq = solve_q_point(vdd, rd_i, rs_i, idss_i, vp)
    region = check_operating_region(idq_i, vgsq, vdd, rd_i, rs_i, vp)

    si = units == "si"
    return {
        "units": units,
        "curve": curve,
        "current_label": "ID (A)" if si else "ID (mA)",
        "current_unit": "A" if si else "mA",
        "resistance_unit": "Ohm" if si else "kOhm",
        "idq": idq_i,
        "idq_display": to_display(idq_i, "current", units),
        "vgsq": vgsq,
        "vdsq": region["vdsq"],
        "status": region["status"],
        "message": region["message"],
        "idss": float(idss),
        "vp": vp,
        "vdd": vdd,
        "rd": float(rd),
        "rs": float(rs),
        "lo": lo,
        "hi": hi,
        "steps": steps,
        "clamped": clamped,
        "note": note,
    }
