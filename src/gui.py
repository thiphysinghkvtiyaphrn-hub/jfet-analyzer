"""Tkinter desktop GUI for the N-channel JFET analyzer (no web, no extra deps).

Run:  python app.py
Inputs: IDSS, VP, VGS range, steps, VDD, RD, RS and unit system (ma/si).
Shows the Shockley transfer curve with the self-bias Q-point and the
IDQ / VGSQ / VDSQ / STATUS (VALID or WARNING) result.
"""
from __future__ import annotations

import os
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from typing import Any

from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
from matplotlib.figure import Figure

from .app_core import analyze_inputs, convert_input_values

DEFAULTS = {
    "idss": "8",
    "vp": "-4",
    "vgs_min": "-4",
    "vgs_max": "0",
    "steps": "9",
    "vdd": "15",
    "rd": "2",
    "rs": "1",
}


class JfetAnalyzerApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.result: dict[str, Any] | None = None
        root.title("JFET Analyzer — N-channel (Shockley)")
        root.geometry("1040x700")
        root.minsize(940, 620)

        main = ttk.Frame(root, padding=10)
        main.pack(fill="both", expand=True)
        main.columnconfigure(0, weight=0)
        main.columnconfigure(1, weight=1)
        main.rowconfigure(0, weight=1)

        left = ttk.Frame(main)
        left.grid(row=0, column=0, sticky="nsw", padx=(0, 10))
        right = ttk.Frame(main)
        right.grid(row=0, column=1, sticky="nsew")
        right.rowconfigure(0, weight=1)
        right.columnconfigure(0, weight=1)

        # ---------------- Inputs ----------------
        inp = ttk.LabelFrame(left, text="Inputs", padding=8)
        inp.grid(row=0, column=0, sticky="ew")

        self.units_var = tk.StringVar(value="ma")
        self._current_units = self.units_var.get()
        ttk.Label(inp, text="Units").grid(row=0, column=0, sticky="w", pady=2)
        units_row = ttk.Frame(inp)
        units_row.grid(row=0, column=1, sticky="w")
        ttk.Radiobutton(
            units_row, text="mA / kΩ / V", value="ma",
            variable=self.units_var, command=self._on_units_change,
        ).pack(side="left")
        ttk.Radiobutton(
            units_row, text="A / Ω / V", value="si",
            variable=self.units_var, command=self._on_units_change,
        ).pack(side="left", padx=(8, 0))

        self.vars = {k: tk.StringVar(value=v) for k, v in DEFAULTS.items()}
        self.entry_labels: dict[str, ttk.Label] = {}
        rows = [
            ("idss", "IDSS (mA)"), ("vp", "VP (V)"), ("vgs_min", "VGS min (V)"),
            ("vgs_max", "VGS max (V)"), ("steps", "Steps (points)"),
            ("vdd", "VDD (V)"), ("rd", "RD (kΩ)"), ("rs", "RS (kΩ)"),
        ]
        for i, (key, label) in enumerate(rows, start=1):
            lbl = ttk.Label(inp, text=label)
            lbl.grid(row=i, column=0, sticky="w", pady=2, padx=(0, 10))
            ent = ttk.Entry(inp, textvariable=self.vars[key], width=14)
            ent.grid(row=i, column=1, sticky="w", pady=2)
            ent.bind("<Return>", lambda _e: self._analyze())
            self.entry_labels[key] = lbl

        btns = ttk.Frame(inp)
        btns.grid(row=len(rows) + 1, column=0, columnspan=2, sticky="ew", pady=(10, 0))
        ttk.Button(btns, text="Analyze & Plot", command=self._analyze).pack(side="left")
        ttk.Button(btns, text="Save PNG…", command=self._save_png).pack(side="left", padx=(6, 0))
        ttk.Button(btns, text="Reset", command=self._reset).pack(side="left", padx=(6, 0))

        # ---------------- Results ----------------
        res = ttk.LabelFrame(left, text="DC Self-Bias Result", padding=8)
        res.grid(row=1, column=0, sticky="ew", pady=(10, 0))

        self.idq_var = tk.StringVar(value="IDQ  = —")
        self.vgsq_var = tk.StringVar(value="VGSQ = —")
        self.vdsq_var = tk.StringVar(value="VDSQ = —")
        self.status_var = tk.StringVar(value="STATUS: —")
        self.msg_var = tk.StringVar(value="")
        self.note_var = tk.StringVar(value="")

        mono = ("Consolas", 11, "bold")
        ttk.Label(res, textvariable=self.idq_var, font=mono).pack(anchor="w")
        ttk.Label(res, textvariable=self.vgsq_var, font=mono).pack(anchor="w")
        ttk.Label(res, textvariable=self.vdsq_var, font=mono).pack(anchor="w")
        self.status_label = tk.Label(res, textvariable=self.status_var, font=mono, fg="#555555")
        self.status_label.pack(anchor="w", pady=(4, 0))
        ttk.Label(
            res, textvariable=self.msg_var, wraplength=300, justify="left", foreground="#b03a2e",
        ).pack(anchor="w", pady=(4, 0))
        ttk.Label(
            res, textvariable=self.note_var, wraplength=300, justify="left", foreground="#7a5c00",
        ).pack(anchor="w")

        ttk.Label(
            left,
            text=("Model: ID = IDSS·(1 − VGS/VP)², VP < 0, valid VP ≤ VGS ≤ 0.\n"
                  "Self-bias: VGS = −ID·RS; saturation check: VDSQ ≥ VGSQ − VP."),
            wraplength=310, justify="left", foreground="#555555",
        ).grid(row=2, column=0, sticky="w", pady=(8, 0))

        # ---------------- Plot ----------------
        self.fig = Figure(figsize=(6.4, 5.2), dpi=100)
        self.ax = self.fig.add_subplot(111)
        self.canvas = FigureCanvasTkAgg(self.fig, master=right)
        self.canvas.get_tk_widget().grid(row=0, column=0, sticky="nsew")
        toolbar_frame = ttk.Frame(right)
        toolbar_frame.grid(row=1, column=0, sticky="ew")
        self.toolbar = NavigationToolbar2Tk(self.canvas, toolbar_frame)
        self.toolbar.update()

        # ---------------- Status bar ----------------
        self.statusbar_var = tk.StringVar(value="Ready")
        ttk.Label(main, textvariable=self.statusbar_var, anchor="w").grid(
            row=1, column=0, columnspan=2, sticky="ew", pady=(8, 0)
        )

        self._on_units_change()
        self._analyze()

    # ---------------- helpers ----------------
    def _on_units_change(self) -> None:
        new_units = self.units_var.get()
        old_units = self._current_units
        switched = old_units != new_units
        if switched:
            converted = convert_input_values(
                {key: self.vars[key].get() for key in ("idss", "rd", "rs")},
                old_units,
                new_units,
            )
            for key, value in converted.items():
                self.vars[key].set(value)
            self._current_units = new_units
        si = new_units == "si"
        self.entry_labels["idss"].configure(text="IDSS (A)" if si else "IDSS (mA)")
        self.entry_labels["rd"].configure(text="RD (Ω)" if si else "RD (kΩ)")
        self.entry_labels["rs"].configure(text="RS (Ω)" if si else "RS (kΩ)")
        if switched:
            self._analyze()

    def _get_float(self, key: str, label: str, allow_blank: bool = False) -> float | None:
        raw = self.vars[key].get().strip()
        if raw == "":
            if allow_blank:
                return None
            raise ValueError(f"{label} is required")
        try:
            return float(raw)
        except ValueError:
            raise ValueError(f"{label} must be a number (got {raw!r})") from None

    # ---------------- actions ----------------
    def _analyze(self) -> None:
        try:
            steps_raw = self.vars["steps"].get().strip()
            try:
                steps = int(steps_raw)
            except ValueError:
                raise ValueError(f"Steps must be an integer (got {steps_raw!r})") from None
            result = analyze_inputs(
                idss=self._get_float("idss", "IDSS"),
                vp=self._get_float("vp", "VP"),
                vgs_min=self._get_float("vgs_min", "VGS min", allow_blank=True),
                vgs_max=self._get_float("vgs_max", "VGS max"),
                steps=steps,
                vdd=self._get_float("vdd", "VDD"),
                rd=self._get_float("rd", "RD"),
                rs=self._get_float("rs", "RS"),
                units=self.units_var.get(),
            )
        except ValueError as exc:
            messagebox.showerror("Invalid input", str(exc), parent=self.root)
            self.statusbar_var.set("Invalid input — please fix the values and try again")
            return

        self.result = result
        self._draw(result)
        self._show_result(result)
        self.statusbar_var.set(
            f"Analyzed: IDSS={result['idss']:g}, VP={result['vp']:g} V, VDD={result['vdd']:g} V, "
            f"RD={result['rd']:g} {result['resistance_unit']}, RS={result['rs']:g} {result['resistance_unit']}"
        )

    def _draw(self, r: dict[str, Any]) -> None:
        self.ax.clear()
        vgs = [p[0] for p in r["curve"]]
        ids = [p[1] for p in r["curve"]]
        self.ax.plot(vgs, ids, marker="o", lw=1.8, color="#1f6feb", label="Transfer curve (Shockley)")
        self.ax.plot([r["vgsq"]], [r["idq_display"]], "s", ms=8, color="#d35400", label="Q-point (self-bias)")
        self.ax.axhline(0.0, color="black", lw=0.8)
        self.ax.axvline(0.0, color="black", lw=0.8)
        self.ax.set_xlabel("VGS (V)")
        self.ax.set_ylabel(r["current_label"])
        self.ax.set_title("N-channel JFET Transfer Characteristic")
        self.ax.grid(True, ls="--", alpha=0.4)
        self.ax.legend(loc="best")
        self.fig.tight_layout()
        self.canvas.draw_idle()

    def _show_result(self, r: dict[str, Any]) -> None:
        fmt = ".6f" if r["units"] == "si" else ".3f"
        self.idq_var.set(f"IDQ  = {r['idq_display']:{fmt}} {r['current_unit']}")
        self.vgsq_var.set(f"VGSQ = {r['vgsq']:.3f} V")
        self.vdsq_var.set(f"VDSQ = {r['vdsq']:.3f} V")
        self.status_var.set(f"STATUS: {r['status']}")
        valid = r["status"] == "VALID"
        self.status_label.configure(fg="#1e7e34" if valid else "#c0392b")
        if valid:
            limit = r["vgsq"] - r["vp"]
            self.msg_var.set(
                f"Saturation OK: VDSQ = {r['vdsq']:.3f} V >= VGSQ - VP = {limit:.3f} V"
            )
        else:
            self.msg_var.set(f"WARNING: {r['message']}")
        self.note_var.set(r["note"])

    def _save_png(self) -> None:
        if self.result is None:
            messagebox.showinfo("Save PNG", "Run Analyze & Plot first.", parent=self.root)
            return
        initial_dir = "outputs" if os.path.isdir("outputs") else "."
        path = filedialog.asksaveasfilename(
            parent=self.root,
            title="Save transfer curve PNG",
            defaultextension=".png",
            filetypes=[("PNG image", "*.png")],
            initialfile="transfer_curve.png",
            initialdir=initial_dir,
        )
        if not path:
            return
        self.fig.savefig(path, dpi=150)
        self.statusbar_var.set(f"Saved plot: {path}")

    def _reset(self) -> None:
        self.units_var.set("ma")
        self._current_units = "ma"
        self._on_units_change()
        for key, value in DEFAULTS.items():
            self.vars[key].set(value)
        self._analyze()


def main() -> None:
    root = tk.Tk()
    JfetAnalyzerApp(root)
    root.mainloop()
