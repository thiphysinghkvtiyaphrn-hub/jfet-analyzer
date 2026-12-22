"""Lab 06 — N-channel FET Bias & Q-Point Analyzer (reference core).

Supports JFET, d-MOSFET and e-MOSFET with Fixed, Self, Voltage-Divider and
Drain-to-Gate Feedback bias (EE01-EE09).  This module mirrors the browser
solver in ``web/static/app.js``: same fields, same status names, same
equations.

Internal units: current mA, resistance kOhm, voltage V, K mA/V^2.
"""
from __future__ import annotations

import math
import re
from typing import Any, Dict, List, Tuple

DEVICE_LABELS = {
    "jfet": "N-channel JFET",
    "dmosfet": "N-channel d-MOSFET",
    "emosfet": "N-channel e-MOSFET",
}
BIAS_LABELS = {
    "fixed": "Fixed Bias",
    "self": "Self-Bias",
    "divider": "Voltage-Divider Bias",
    "feedback": "Drain-to-Gate Feedback Bias",
}
SUPPORTED_BIASES = {
    "jfet": ("fixed", "self", "divider"),
    "dmosfet": ("fixed", "self", "divider"),
    "emosfet": ("fixed", "divider", "feedback"),
}
PAIRS = {
    ("jfet", "fixed"): "EE01",
    ("jfet", "self"): "EE02",
    ("jfet", "divider"): "EE03",
    ("dmosfet", "fixed"): "EE04",
    ("dmosfet", "self"): "EE05",
    ("dmosfet", "divider"): "EE06",
    ("emosfet", "fixed"): "EE07",
    ("emosfet", "divider"): "EE08",
    ("emosfet", "feedback"): "EE09",
}
CASE_ORDER = ["EE01", "EE02", "EE03", "EE04", "EE05", "EE06", "EE07", "EE08", "EE09"]
FIELD_LABELS = {
    "idss": "IDSS", "vp": "VP", "vt": "VT", "k": "K",
    "vdd": "VDD", "vg": "VG", "rd": "RD", "rs": "RS", "r1": "R1", "r2": "R2",
}
FIELD_ORDER = ["idss", "vp", "vt", "k", "vdd", "vg", "rd", "rs", "r1", "r2"]
UNIT_DEPENDENT = {
    "idss": "current",
    "k": "conductance",
    "rd": "resistance",
    "rs": "resistance",
    "r1": "resistance",
    "r2": "resistance",
}
BASELINE_VALUES = {
    "idss": "8", "vp": "-4", "vt": "2", "k": "1", "vdd": "15",
    "vg": "0", "rd": "2", "rs": "1", "r1": "400", "r2": "100",
}


def _preset(device: str, bias: str, **overrides: str) -> Dict[str, Any]:
    values = dict(BASELINE_VALUES)
    values.update(overrides)
    return {"device": device, "bias": bias, "values": values}


# Common reference inputs from the Lab 06 sheet (all values in V, kOhm, mA;
# K in mA/V^2).  EE01 and EE05 use documented values chosen from the sheet's
# suggestion (see docs/lab06_validation.md).
PRESETS: Dict[str, Dict[str, Any]] = {
    "EE01": _preset("jfet", "fixed", vdd="15", rd="2", rs="0", vg="-2"),
    "EE02": _preset("jfet", "self", vdd="15", rd="2", rs="1"),
    "EE03": _preset("jfet", "divider", vdd="15", rd="1", rs="1", r1="400", r2="100"),
    "EE04": _preset("dmosfet", "fixed", vdd="15", rd="0.5", rs="0", vg="1"),
    "EE05": _preset("dmosfet", "self", vdd="15", rd="2", rs="1"),
    "EE06": _preset("dmosfet", "divider", vdd="15", rd="0.5", rs="0.2", r1="400", r2="100"),
    "EE07": _preset("emosfet", "fixed", vdd="15", rd="2", rs="0", vg="4", vt="2", k="1"),
    "EE08": _preset("emosfet", "divider", vdd="15", rd="2", rs="0.5", vt="2", k="0.5",
                    r1="200", r2="100"),
    "EE09": _preset("emosfet", "feedback", vdd="12", rd="2", rs="0", vt="2", k="1"),
}

_NUMBER_RE = re.compile(r"^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?$")
_NONFINITE_RE = re.compile(r"^[+-]?(?:nan|inf(?:inity)?)$", re.IGNORECASE)


# ---------------------------------------------------------------------------
# Units
# ---------------------------------------------------------------------------

def to_internal(value: float, kind: str, units: str) -> float:
    """Convert a display-unit value to internal mA / kOhm / V / mA/V^2."""
    if str(units).lower() != "si":
        return float(value)
    if kind == "current":
        return float(value) * 1000.0
    if kind == "conductance":
        return float(value) * 1000.0
    if kind == "resistance":
        return float(value) / 1000.0
    return float(value)


def to_display(value: float, kind: str, units: str) -> float:
    if str(units).lower() != "si":
        return float(value)
    if kind == "current":
        return float(value) / 1000.0
    if kind == "conductance":
        return float(value) / 1000.0
    if kind == "resistance":
        return float(value) * 1000.0
    return float(value)


def _format_g(value: float) -> str:
    return f"{value:.10g}"


def convert_values(values: Dict[str, Any], from_units: str, to_units: str) -> Dict[str, str]:
    """Convert IDSS, K, RD, RS, R1, R2 strings between "ma" and "si" units."""
    from_units = str(from_units).strip().lower()
    to_units = str(to_units).strip().lower()
    out = {
        key: ("" if value is None else str(value).strip())
        for key, value in values.items()
    }
    if (
        from_units == to_units
        or from_units not in ("ma", "si")
        or to_units not in ("ma", "si")
    ):
        return out
    to_si = from_units == "ma" and to_units == "si"
    for key, kind in UNIT_DEPENDENT.items():
        if key not in out or out[key] == "":
            continue
        raw = out[key]
        if _NONFINITE_RE.match(raw) or not _NUMBER_RE.match(raw):
            continue  # keep invalid text so validation can report it
        number = float(raw)
        if not math.isfinite(number):
            continue
        if kind == "resistance":
            converted = number * 1000.0 if to_si else number / 1000.0
        else:
            converted = number / 1000.0 if to_si else number * 1000.0
        out[key] = _format_g(converted)
    return out


# ---------------------------------------------------------------------------
# Device model
# ---------------------------------------------------------------------------

def device_current(device: str, params: Dict[str, float], vgs: float) -> float:
    """Device transfer current (mA) for a given VGS (V); clamped at cutoff."""
    vgs = float(vgs)
    if device in ("jfet", "dmosfet"):
        idss = float(params["idss"])
        vp = float(params["vp"])
        if vgs <= vp:
            return 0.0
        return idss * (1.0 - vgs / vp) ** 2
    if device == "emosfet":
        vt = float(params["vt"])
        k = float(params["k"])
        if vgs <= vt:
            return 0.0
        return k * (vgs - vt) ** 2
    raise ValueError(f"Unknown device '{device}'")


# ---------------------------------------------------------------------------
# Solver
# ---------------------------------------------------------------------------

def _threshold(device: str, params: Dict[str, float]) -> Tuple[float, str]:
    if device in ("jfet", "dmosfet"):
        return float(params["vp"]), "VP"
    return float(params["vt"]), "VT"


def _bias_constants(device: str, bias: str, params: Dict[str, float]) -> Tuple[float, float, float | None]:
    """Return (c, Reff, vg_node) for the bias relation VGS = c - Reff * ID."""
    vdd = float(params["vdd"])
    rd = float(params["rd"])
    rs = float(params["rs"])
    if bias == "fixed":
        return float(params["vg"]), 0.0, None
    if bias == "self":
        return 0.0, rs, None
    if bias == "divider":
        r1 = float(params["r1"])
        r2 = float(params["r2"])
        vg_node = vdd * r2 / (r1 + r2)
        return vg_node, rs, vg_node
    if bias == "feedback":
        # Gate tied to drain through RG (IG ~ 0): VG = VD, VS = ID*RS
        # -> VGS = VD - VS = VDD - ID*(RD + RS)
        return vdd, rd + rs, None
    raise ValueError(f"Unknown bias '{bias}'")


def _fmt(value: float) -> str:
    return f"{value:.3f}"


def _make_quadratic(mode: str, a: float | None, b: float | None, c: float | None,
                    roots: List[Dict[str, Any]]) -> Dict[str, Any]:
    return {"mode": mode, "a": a, "b": b, "c": c, "roots": roots}


def _accepted_reason(device: str, threshold_name: str) -> str:
    if device == "jfet":
        return f"Accepted: physical root in {threshold_name} < VGS ≤ 0"
    return f"Accepted: physical conducting root with VGS > {threshold_name}"


def solve_q_point(device: str, bias: str, params: Dict[str, float]) -> Dict[str, Any]:
    """Solve the DC Q-point for one device / bias pair.

    ``params`` uses internal units (mA, kOhm, V, mA/V^2) and must already be
    validated.  Returns a display-ready dict (see module docstring / tests).
    """
    vdd = float(params["vdd"])
    rd = float(params["rd"])
    rs = float(params["rs"])  # 0 for fixed / feedback
    threshold, threshold_name = _threshold(device, params)
    c, reff, vg_node = _bias_constants(device, bias, params)

    out_params = {
        "vdd": vdd, "rd": rd, "rs": rs,
        "r1": float(params.get("r1", 0.0)),
        "r2": float(params.get("r2", 0.0)),
        "vg": float(params.get("vg", 0.0)),
        "idss": float(params.get("idss", 0.0)),
        "vp": float(params.get("vp", 0.0)),
        "vt": float(params.get("vt", 0.0)),
        "k": float(params.get("k", 0.0)),
        "vg_node": vg_node,
    }

    def build(status: str, message: str, idq: float, vgsq: float, vdsq: float,
              vg: float, vs: float, vd: float, limit: float,
              saturation: bool | None, cutoff: bool, out_of_model: bool,
              quadratic: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "device": device,
            "bias": bias,
            "device_label": DEVICE_LABELS[device],
            "bias_label": BIAS_LABELS[bias],
            "case": PAIRS.get((device, bias), "Custom"),
            "status": status,
            "message": message,
            "idq": idq,
            "vgsq": vgsq,
            "vdsq": vdsq,
            "vg": vg,
            "vs": vs,
            "vd": vd,
            "limit": limit,
            "threshold": threshold,
            "threshold_name": threshold_name,
            "saturation": saturation,
            "cutoff": cutoff,
            "out_of_model": out_of_model,
            "bias_c": c,
            "bias_reff": reff,
            "params": out_params,
            "quadratic": quadratic,
        }

    # 1) Cutoff candidate: ID = 0 is the unique root when the zero-current gate
    #    bias (VGS = c) is at or below the device threshold.
    if c <= threshold:
        idq = 0.0
        vgsq = c
        vs = 0.0
        vd = vdd
        vdsq = vdd
        vg = c
        limit = vgsq - threshold
        message = (
            f"Cutoff: VGSQ = {_fmt(vgsq)} V ≤ {threshold_name} = {_fmt(threshold)} V, "
            f"so ID = 0 and the device is off. VDS = VDD = {_fmt(vdd)} V."
        )
        return build("CUTOFF", message, idq, vgsq, vdsq, vg, vs, vd, limit,
                     None, True, False, _make_quadratic("cutoff", None, None, None, []))

    # 2) Conducting-region roots.
    roots: List[Dict[str, Any]] = []
    if reff == 0.0:
        id_raw = device_current(device, params, c)
        vgs_r = c
        if device == "jfet" and vgs_r > 1e-9:
            accepted = False
            reason = "VGS > 0 V (outside N-JFET model: forward gate bias)"
        else:
            accepted = True
            reason = _accepted_reason(device, threshold_name)
        roots.append({"id": id_raw, "vgs": vgs_r, "accepted": accepted, "reason": reason})
        quadratic = _make_quadratic("direct", None, None, None, roots)
    else:
        if device in ("jfet", "dmosfet"):
            a_coef = float(params["idss"]) / (float(params["vp"]) ** 2)
            b_shift = float(params["vp"]) - c
            qa = a_coef * reff * reff
            qb = 2.0 * a_coef * b_shift * reff - 1.0
            qc = a_coef * b_shift * b_shift
        else:
            k_val = float(params["k"])
            b_shift = c - float(params["vt"])
            qa = k_val * reff * reff
            qb = -(2.0 * k_val * b_shift * reff + 1.0)
            qc = k_val * b_shift * b_shift

        disc = qb * qb - 4.0 * qa * qc
        scale = max(1.0, abs(qb * qb), abs(4.0 * qa * qc))
        if disc < 0.0 and abs(disc) <= 1e-12 * scale:
            disc = 0.0

        if disc >= 0.0:
            root_disc = math.sqrt(disc)
            raw_ids = [(-qb - root_disc) / (2.0 * qa), (-qb + root_disc) / (2.0 * qa)]
            if len(raw_ids) == 2 and abs(raw_ids[0] - raw_ids[1]) <= 1e-9 * max(1.0, abs(raw_ids[0])):
                raw_ids = [raw_ids[0]]
            for rid in raw_ids:
                vgs_r = c - reff * rid
                accepted = True
                reason = _accepted_reason(device, threshold_name)
                if rid < -1e-9:
                    accepted = False
                    reason = f"ID = {_fmt(rid)} mA < 0 (non-physical)"
                elif device == "jfet" and vgs_r > 1e-9:
                    accepted = False
                    reason = (
                        f"VGS = {_fmt(vgs_r)} V > 0 V "
                        "(outside N-JFET model: forward gate bias)"
                    )
                elif vgs_r <= threshold + 1e-9:
                    accepted = False
                    if device == "emosfet":
                        reason = (
                            f"VGS = {_fmt(vgs_r)} V ≤ {threshold_name} = {_fmt(threshold)} V "
                            "(cutoff region — spurious quadratic root)"
                        )
                    else:
                        reason = (
                            f"VGS = {_fmt(vgs_r)} V ≤ {threshold_name} = {_fmt(threshold)} V "
                            "(cutoff region — outside the conducting range)"
                        )
                roots.append({"id": rid, "vgs": vgs_r, "accepted": accepted, "reason": reason})
            roots.sort(key=lambda item: item["id"])
        quadratic = _make_quadratic("quadratic", qa, qb, qc, roots)

    accepted_roots = [root for root in roots if root["accepted"]]
    chosen: Dict[str, Any] | None = accepted_roots[0] if accepted_roots else None
    out_of_model_root: Dict[str, Any] | None = None
    if chosen is None and device == "jfet" and not accepted_roots:
        candidates = [root for root in roots if root["id"] >= -1e-9 and root["vgs"] > 1e-9]
        if candidates:
            out_of_model_root = candidates[0]

    if chosen is None and out_of_model_root is None:
        message = (
            "No physical root: the device equation and bias relation do not "
            "intersect in the valid conducting region."
        )
        return build("NO_ROOT", message, 0.0, c - reff * 0.0, 0.0, c, 0.0, vdd,
                     c - threshold, None, False, False, quadratic)

    if out_of_model_root is not None:
        idq = out_of_model_root["id"]
        vgsq = out_of_model_root["vgs"]
        vs = idq * rs
        vd = vdd - idq * rd
        vdsq = vd - vs
        vg = vs + vgsq
        limit = vgsq - threshold
        message = (
            f"Outside model: VGSQ = {vgsq:+.3f} V > 0 V. The N-channel JFET Shockley "
            f"model is limited to {threshold_name} ≤ VGS ≤ 0 (reverse-biased gate); "
            "forward gate bias is not covered, so this is not a verified Q-point."
        )
        return build("OUT_OF_MODEL", message, idq, vgsq, vdsq, vg, vs, vd, limit,
                     None, False, True, quadratic)

    assert chosen is not None
    idq = chosen["id"]
    if abs(idq) < 1e-9:
        idq = 0.0
    vgsq = c - reff * idq
    vs = idq * rs
    vd = vdd - idq * rd
    vdsq = vd - vs
    vg = vs + vgsq
    limit = vgsq - threshold

    if device == "jfet" and vgsq > 1e-9:
        message = (
            f"Outside model: VGSQ = {vgsq:+.3f} V > 0 V. The N-channel JFET Shockley "
            f"model is limited to {threshold_name} ≤ VGS ≤ 0 (reverse-biased gate); "
            "forward gate bias is not covered, so this is not a verified Q-point."
        )
        return build("OUT_OF_MODEL", message, idq, vgsq, vdsq, vg, vs, vd, limit,
                     None, False, True, quadratic)

    if vdsq + 1e-9 >= limit:
        return build("VALID", "", idq, vgsq, vdsq, vg, vs, vd, limit,
                     True, False, False, quadratic)

    message = (
        f"Operating region not verified: VDSQ = {_fmt(vdsq)} V < "
        f"VGSQ − {threshold_name} = {_fmt(limit)} V. The Q-point is outside "
        "saturation (ohmic/triode region), so the saturation-region model does not apply."
    )
    return build("WARNING", message, idq, vgsq, vdsq, vg, vs, vd, limit,
                 False, False, False, quadratic)


# ---------------------------------------------------------------------------
# Raw input parsing / validation (mirrors the browser analyzeValues())
# ---------------------------------------------------------------------------

def _required_fields(device: str, bias: str) -> List[str]:
    needed = ["vdd", "rd"]
    if device in ("jfet", "dmosfet"):
        needed = ["idss", "vp"] + needed
    else:
        needed = ["vt", "k"] + needed
    if bias == "fixed":
        needed.append("vg")
    elif bias == "self":
        needed.append("rs")
    elif bias == "divider":
        needed.extend(["r1", "r2", "rs"])
    return [key for key in FIELD_ORDER if key in needed]


def analyze_values(values: Dict[str, Any], units: str = "ma") -> Dict[str, Any]:
    """Parse raw UI strings, validate and solve the Q-point.

    Returns ``{"units", "values", "errors", "result"}``.  When ``errors`` is
    non-empty, ``result`` is ``None`` (never a stale answer).
    """
    units = "si" if str(units).strip().lower() == "si" else "ma"
    clean: Dict[str, str] = {}
    for key in set(values.keys()) | set(FIELD_ORDER) | {"device", "bias"}:
        raw = values.get(key, "")
        clean[key] = "" if raw is None else str(raw).strip()
    clean["device"] = clean.get("device", "").lower()
    clean["bias"] = clean.get("bias", "").lower()

    errors: List[str] = []
    device = clean["device"]
    bias = clean["bias"]
    if device not in DEVICE_LABELS:
        errors.append(f"Unknown device '{clean.get('device', '')}' (expected jfet, dmosfet or emosfet)")
    if bias not in BIAS_LABELS:
        errors.append(f"Unknown bias '{clean.get('bias', '')}' (expected fixed, self, divider or feedback)")
    if errors:
        return {"units": units, "values": clean, "errors": errors, "result": None}
    if bias not in SUPPORTED_BIASES[device]:
        supported = ", ".join(SUPPORTED_BIASES[device])
        errors.append(
            f"Bias '{bias}' is not supported for {device} (supported: {supported})"
        )
        return {"units": units, "values": clean, "errors": errors, "result": None}

    parsed: Dict[str, float] = {}
    for key in _required_fields(device, bias):
        raw = clean[key]
        label = FIELD_LABELS[key]
        if raw == "":
            errors.append(f"{label} is required")
        elif _NONFINITE_RE.match(raw):
            errors.append(f"{label} must be a finite number (got '{raw}')")
        elif not _NUMBER_RE.match(raw):
            errors.append(f"{label} must be a number (got '{raw}')")
        else:
            number = float(raw)
            if not math.isfinite(number):
                errors.append(f"{label} must be a finite number (got '{raw}')")
            else:
                parsed[key] = number
    if errors:
        return {"units": units, "values": clean, "errors": errors, "result": None}

    internal: Dict[str, float] = {}
    for key, number in parsed.items():
        internal[key] = to_internal(number, UNIT_DEPENDENT.get(key, "voltage"), units)

    # Circuit / device constraints (internal units).
    if internal["vdd"] <= 0:
        errors.append("VDD must be > 0")
    if internal["rd"] < 0:
        errors.append("RD must be >= 0")
    if device in ("jfet", "dmosfet"):
        if internal["idss"] <= 0:
            errors.append("IDSS must be > 0")
        if internal["vp"] >= 0:
            errors.append("VP must be < 0 (N-channel JFET/d-MOSFET)")
    else:
        if internal["vt"] <= 0:
            errors.append("VT must be > 0 (enhancement N-channel e-MOSFET)")
        if internal["k"] <= 0:
            errors.append("K must be > 0")
    if bias in ("self", "divider") and internal["rs"] < 0:
        errors.append("RS must be >= 0")
    if bias == "divider":
        if internal["r1"] <= 0:
            errors.append("R1 must be > 0")
        if internal["r2"] <= 0:
            errors.append("R2 must be > 0")
    if errors:
        return {"units": units, "values": clean, "errors": errors, "result": None}

    params: Dict[str, float] = {
        "vdd": internal["vdd"],
        "rd": internal["rd"],
        "rs": internal.get("rs", 0.0) if bias in ("self", "divider") else 0.0,
        "r1": internal.get("r1", 0.0),
        "r2": internal.get("r2", 0.0),
        "vg": internal.get("vg", 0.0),
        "idss": internal.get("idss", 0.0),
        "vp": internal.get("vp", 0.0),
        "vt": internal.get("vt", 0.0),
        "k": internal.get("k", 0.0),
    }
    result = solve_q_point(device, bias, params)
    result["units"] = units
    result["idq_display"] = to_display(result["idq"], "current", units)
    return {"units": units, "values": clean, "errors": [], "result": result}
