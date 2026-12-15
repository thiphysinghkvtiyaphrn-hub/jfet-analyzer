from __future__ import annotations

from typing import Dict, Tuple


def _shockley_id_for_vgs(idss: float, vp: float, vgs: float) -> float:
    """Shockley current for a given VGS (internal units mA, V)."""
    if vgs <= vp:
        return 0.0
    if vgs > 0:
        # Outside scope; caller should not request this, but keep safe.
        vgs = 0.0
    return idss * (1.0 - (vgs / vp)) ** 2


def solve_q_point(vdd: float, rd: float, rs: float, idss: float, vp: float) -> Tuple[float, float]:
    """Solve DC self-bias Q-point for an N-channel JFET.

    Circuit: VGS = -ID * RS (gate current ~ 0). Internal units: V, kOhm, mA.
    Uses Shockley: ID = IDSS * (1 - VGS/VP)^2 in the valid region VP <= VGS <= 0.

    Returns (IDQ_mA, VGSQ_V) for the physically valid root only.
    Raises ValueError if no physical root exists in the valid range.
    """
    idss = float(idss)
    vp = float(vp)
    rs = float(rs)
    vdd = float(vdd)  # unused in the equation but part of the contract
    rd = float(rd)

    if rs == 0.0:
        # VGS = 0 => ID = IDSS
        return (idss, 0.0)

    # ID must satisfy: 0 <= ID <= IDSS and VGS = -ID*RS must be within [VP, 0]
    # => ID <= |VP|/RS
    id_upper = min(idss, abs(vp) / rs)
    id_lower = 0.0

    def g(id_ma: float) -> float:
        # g(ID) = IDSS*(1 - (-ID*RS)/VP)^2 - ID = IDSS*(1 + ID*RS/VP)^2 - ID
        vgs = -id_ma * rs
        return _shockley_id_for_vgs(idss, vp, vgs) - id_ma

    g_lo = g(id_lower)
    g_hi = g(id_upper)

    # Check endpoints / exact roots
    if abs(g_lo) < 1e-12:
        return (id_lower, -id_lower * rs)
    if abs(g_hi) < 1e-12:
        return (id_upper, -id_upper * rs)

    # If same sign, try to detect a root by scanning (robustness for edge cases).
    if g_lo * g_hi > 0:
        # Scan for a sign change
        n_scan = 200
        prev_id = id_lower
        prev_g = g_lo
        for i in range(1, n_scan + 1):
            cur_id = id_lower + (id_upper - id_lower) * i / n_scan
            cur_g = g(cur_id)
            if abs(cur_g) < 1e-12:
                return (cur_id, -cur_id * rs)
            if prev_g * cur_g <= 0:
                lo, hi, glo, ghi = prev_id, cur_id, prev_g, cur_g
                break
            prev_id, prev_g = cur_id, cur_g
        else:
            raise ValueError(
                f"No physical self-bias root found in VP <= VGS <= 0 (ID range [0, {id_upper:g}] mA)."
            )
    else:
        lo, hi, glo, ghi = id_lower, id_upper, g_lo, g_hi

    # Bisection
    for _ in range(120):
        mid = (lo + hi) / 2.0
        gmid = g(mid)
        if abs(gmid) < 1e-10 or (hi - lo) < 1e-10:
            vgsq = -mid * rs
            # clamp tiny numerical drift
            if vgsq < vp:
                vgsq = vp
            if vgsq > 0:
                vgsq = 0.0
            return (mid, vgsq)
        if glo * gmid <= 0:
            hi, ghi = mid, gmid
        else:
            lo, glo = mid, gmid

    mid = (lo + hi) / 2.0
    vgsq = -mid * rs
    if vgsq < vp:
        vgsq = vp
    if vgsq > 0:
        vgsq = 0.0
    return (mid, vgsq)


def check_operating_region(
    idq: float,
    vgsq: float,
    vdd: float,
    rd: float,
    rs: float,
    vp: float,
) -> Dict[str, object]:
    """Check whether the solved Q-point is in saturation (valid Shockley region).

    VDSQ = VDD - IDQ*(RD + RS)  (mA * kOhm = V)
    Saturation condition (N-JFET): VDS >= VGS - VP.

    Returns dict with keys: vdsq (float), status ("VALID"|"WARNING"), message (str).
    """
    idq = float(idq)
    vgsq = float(vgsq)
    vdd = float(vdd)
    rd = float(rd)
    rs = float(rs)
    vp = float(vp)

    vdsq = vdd - idq * (rd + rs)
    limit = vgsq - vp  # must have VDS >= VGS - VP

    if vdsq >= limit:
        return {
            "vdsq": vdsq,
            "status": "VALID",
            "message": "",
        }

    return {
        "vdsq": vdsq,
        "status": "WARNING",
        "message": (
            f"Q-point is outside saturation: VDSQ = {vdsq:.3f} V < VGS - VP = {limit:.3f} V. "
            "Shockley-model result is not reliable in this region."
        ),
    }
