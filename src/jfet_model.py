from __future__ import annotations

from typing import List, Tuple


def transfer_current(idss: float, vp: float, vgs: float) -> float:
    """Compute N-channel JFET drain current using the Shockley equation.

    Internal units: idss in mA, vp/vgs in V. Returns ID in mA.

    Rules (per design):
    - VGS > 0 is outside this lab's scope -> ValueError.
    - VGS <= VP is cutoff -> 0.0 mA.
    - Otherwise: ID = IDSS * (1 - VGS/VP)^2 for VP <= VGS <= 0.
    """
    idss = float(idss)
    vp = float(vp)
    vgs = float(vgs)

    if vgs > 0:
        raise ValueError("VGS > 0 is outside Lab 5 scope (forward gate bias not supported)")
    if vgs <= vp:
        return 0.0
    return idss * (1.0 - (vgs / vp)) ** 2


def transfer_curve(
    idss: float,
    vp: float,
    vgs_min: float,
    vgs_max: float,
    steps: int,
) -> List[Tuple[float, float]]:
    """Generate (VGS, ID) points for the transfer curve.

    - Curve data is generated only for VP <= VGS <= 0 (clamped to valid range).
    - If the requested range has no overlap with [VP, 0], raise ValueError.
    - steps is the number of points including endpoints (steps >= 1).
    """
    if steps < 1:
        raise ValueError("steps must be >= 1")

    vp = float(vp)
    lo = max(float(vgs_min), vp)
    hi = min(float(vgs_max), 0.0)

    if lo > hi:
        raise ValueError(
            f"No valid VGS range to plot after clamping to [VP, 0] = [{vp:g}, 0]. "
            f"Requested [{float(vgs_min):g}, {float(vgs_max):g}]."
        )

    if steps == 1:
        vgs_values = [lo]
    else:
        step = (hi - lo) / (steps - 1)
        vgs_values = [lo + i * step for i in range(steps)]
        # Ensure exact endpoint (avoid floating drift).
        vgs_values[-1] = hi

    return [(vgs, transfer_current(idss, vp, vgs)) for vgs in vgs_values]
