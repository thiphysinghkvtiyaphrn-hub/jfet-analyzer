from __future__ import annotations

import os
from typing import List, Tuple


def plot_transfer(
    curve: List[Tuple[float, float]],
    out_path: str,
    current_label: str = "ID (mA)",
    voltage_label: str = "VGS (V)",
    title: str = "N-channel JFET Transfer Characteristic",
    q_point: Tuple[float, float] | None = None,
) -> str:
    """Plot ID vs VGS and save to out_path. Returns the saved path.

    curve: list of (VGS, ID) in display units.
    q_point: optional (VGSQ, IDQ) in display units to mark on the plot.
    """
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)

    vgs_vals = [p[0] for p in curve]
    id_vals = [p[1] for p in curve]

    fig, ax = plt.subplots(figsize=(7, 4.5))
    ax.plot(vgs_vals, id_vals, marker="o", linewidth=1.8, label="Transfer curve (Shockley)")
    ax.axhline(0.0, color="black", linewidth=0.8)
    ax.axvline(0.0, color="black", linewidth=0.8)

    if q_point is not None:
        vgsq, idq = q_point
        ax.plot([vgsq], [idq], marker="s", markersize=7, label=f"Q-point ({vgsq:g}, {idq:g})")

    ax.set_xlabel(voltage_label)
    ax.set_ylabel(current_label)
    ax.set_title(title)
    ax.grid(True, linestyle="--", alpha=0.4)
    ax.legend()
    fig.tight_layout()
    fig.savefig(out_path, dpi=150)
    plt.close(fig)
    return out_path
