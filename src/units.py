from __future__ import annotations

KINDS = {"current", "resistance", "voltage"}
UNIT_SYSTEMS = {"ma", "si"}


def to_internal(value: float, kind: str, units: str) -> float:
    """Convert an input value to internal units (mA, kOhm, V).

    Internal representation is always mA / kOhm / V.
    - units="ma": values are already in mA, kOhm, V.
    - units="si": current A -> mA, resistance Ohm -> kOhm, voltage unchanged.
    """
    if kind not in KINDS:
        raise ValueError(f"unknown kind: {kind!r}")
    if units not in UNIT_SYSTEMS:
        raise ValueError(f"unknown units: {units!r}")

    value = float(value)
    if units == "ma":
        return value

    # units == "si"
    if kind == "current":
        return value * 1000.0
    if kind == "resistance":
        return value / 1000.0
    # voltage
    return value


def to_display(value: float, kind: str, units: str) -> float:
    """Convert an internal value (mA, kOhm, V) to the requested display units."""
    if kind not in KINDS:
        raise ValueError(f"unknown kind: {kind!r}")
    if units not in UNIT_SYSTEMS:
        raise ValueError(f"unknown units: {units!r}")

    value = float(value)
    if units == "ma":
        return value

    # units == "si"
    if kind == "current":
        return value / 1000.0
    if kind == "resistance":
        return value * 1000.0
    # voltage
    return value


def validate(idss: float, vp: float, rd: float, rs: float, vdd: float) -> list[str]:
    """Validate physical parameters (values in internal units: mA, kOhm, V).

    Returns a list of error messages. An empty list means the inputs are valid.
    """
    errors: list[str] = []
    if float(idss) <= 0:
        errors.append("IDSS must be > 0")
    if float(vp) >= 0:
        errors.append("VP must be < 0 (N-channel JFET)")
    if float(rd) < 0:
        errors.append("RD must be >= 0")
    if float(rs) < 0:
        errors.append("RS must be >= 0")
    return errors
