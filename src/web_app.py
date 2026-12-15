"""Web app for the N-channel JFET analyzer (stdlib http.server + matplotlib).

Run:  python webapp.py      ->  http://127.0.0.1:5000/  (opens the browser)

No Flask or other web framework is required. All engineering calculations are
delegated to src/app_core.py, which reuses the untouched src/jfet_model.py,
src/self_bias.py and src/units.py modules. The transfer curve is rendered to
PNG with matplotlib's Agg backend and embedded directly in the page.
"""
from __future__ import annotations

import argparse
import base64
import html
import io
import math
import string
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

from .app_core import analyze_inputs, convert_input_values

ROOT_DIR = Path(__file__).resolve().parent.parent
TEMPLATE_PATH = ROOT_DIR / "web" / "templates" / "index.html"
CSS_PATH = ROOT_DIR / "web" / "static" / "style.css"

DEFAULT_VALUES = {
    "idss": "8",
    "vp": "-4",
    "vgs_min": "-4",
    "vgs_max": "0",
    "steps": "9",
    "vdd": "15",
    "rd": "2",
    "rs": "1",
}

SI_VALUES = {
    "idss": "0.008",
    "vp": "-4",
    "vgs_min": "-4",
    "vgs_max": "0",
    "steps": "9",
    "vdd": "15",
    "rd": "2000",
    "rs": "1000",
}

FIELD_KEYS = ("idss", "vp", "vgs_min", "vgs_max", "steps", "vdd", "rd", "rs")

INPUT_GROUPS = (
    ("JFET Parameters", (("idss", "IDSS"), ("vp", "VP"))),
    (
        "Transfer Curve",
        (("vgs_min", "VGS min"), ("vgs_max", "VGS max"), ("steps", "Steps")),
    ),
    ("Self-Bias Circuit", (("vdd", "VDD"), ("rd", "RD"), ("rs", "RS"))),
)

INPUT_TITLES = {
    "idss": "Saturation drain current at VGS = 0 V",
    "vp": "Pinch-off voltage (must be negative for an N-channel JFET)",
    "vgs_min": "Left end of the VGS axis (more negative, e.g. -4). Leave blank to start at VP.",
    "vgs_max": "Right end of the VGS axis (closer to 0, e.g. 0)",
    "steps": "Number of plotted points on the transfer curve",
    "vdd": "Drain supply voltage",
    "rd": "Drain resistor",
    "rs": "Source resistor (self-bias: VGS = -ID * RS)",
}

PLOT_LOCK = threading.Lock()
_TEMPLATE_LOCK = threading.Lock()
_TEMPLATE_CACHE: string.Template | None = None

CURRENT_SYMBOL = {"ma": "mA", "si": "A"}
RESISTANCE_SYMBOL = {"ma": "kΩ", "si": "Ω"}


# ---------------------------------------------------------------------------
# Formatting / rendering helpers
# ---------------------------------------------------------------------------

def _esc(value: Any) -> str:
    return html.escape(str(value), quote=True)


def _fmt_current(value: float, units: str) -> str:
    if units == "si":
        return f"{value:.6f} A"
    return f"{value:.3f} mA"


def _unit_labels(units: str) -> dict[str, str]:
    return {
        "idss": CURRENT_SYMBOL[units],
        "vp": "V",
        "vgs_min": "V",
        "vgs_max": "V",
        "steps": "pts",
        "vdd": "V",
        "rd": RESISTANCE_SYMBOL[units],
        "rs": RESISTANCE_SYMBOL[units],
    }


def _load_template() -> string.Template:
    global _TEMPLATE_CACHE
    with _TEMPLATE_LOCK:
        if _TEMPLATE_CACHE is None:
            _TEMPLATE_CACHE = string.Template(TEMPLATE_PATH.read_text(encoding="utf-8"))
        return _TEMPLATE_CACHE


# ---------------------------------------------------------------------------
# Analysis of submitted form values
# ---------------------------------------------------------------------------

def analyze_values(values: dict[str, str], units: str = "ma") -> dict[str, Any]:
    """Parse raw form strings, run the analysis and return a page state.

    Never raises for bad user input: parse / validation problems are returned
    in state["errors"] and state["result"] is None.
    """
    units = "si" if str(units).strip().lower() == "si" else "ma"
    clean = {key: str(values.get(key, "")).strip() for key in FIELD_KEYS}
    errors: list[str] = []
    parsed: dict[str, Any] = {}

    for key, label in (
        ("idss", "IDSS"),
        ("vp", "VP"),
        ("vdd", "VDD"),
        ("rd", "RD"),
        ("rs", "RS"),
    ):
        raw = clean[key]
        if raw == "":
            errors.append(f"{label} is required")
            continue
        try:
            number = float(raw)
        except ValueError:
            errors.append(f"{label} must be a number (got {raw!r})")
            continue
        if not math.isfinite(number):
            errors.append(f"{label} must be a finite number (got {raw!r})")
            continue
        parsed[key] = number

    raw = clean["vgs_min"]
    if raw == "":
        parsed["vgs_min"] = None  # blank means "start at VP"
    else:
        try:
            number = float(raw)
            if not math.isfinite(number):
                raise ValueError
            parsed["vgs_min"] = number
        except ValueError:
            errors.append(f"VGS min must be a finite number or blank (got {raw!r})")

    raw = clean["vgs_max"]
    if raw == "":
        errors.append("VGS max is required")
    else:
        try:
            number = float(raw)
            if not math.isfinite(number):
                raise ValueError
            parsed["vgs_max"] = number
        except ValueError:
            errors.append(f"VGS max must be a finite number (got {raw!r})")

    raw = clean["steps"]
    steps: int | None = None
    if raw == "":
        errors.append("Steps is required")
    else:
        try:
            steps = int(raw)
        except ValueError:
            errors.append(f"Steps must be an integer (got {raw!r})")
        else:
            if steps > 2001:
                errors.append("Steps must be <= 2001")

    result: dict[str, Any] | None = None
    if not errors:
        try:
            result = analyze_inputs(
                idss=parsed["idss"],
                vp=parsed["vp"],
                vgs_min=parsed["vgs_min"],
                vgs_max=parsed["vgs_max"],
                steps=steps,
                vdd=parsed["vdd"],
                rd=parsed["rd"],
                rs=parsed["rs"],
                units=units,
            )
        except ValueError as exc:
            errors = [part.strip() for part in str(exc).split("; ") if part.strip()]
            if not errors:
                errors = [str(exc)]

    return {
        "units": units,
        "values": clean,
        "errors": errors,
        "result": result,
        "plot_data_uri": plot_data_uri(result) if result is not None else "",
    }


# ---------------------------------------------------------------------------
# Transfer-curve plot (matplotlib Agg -> PNG bytes -> data URI)
# ---------------------------------------------------------------------------

def plot_png(result: dict[str, Any]) -> bytes:
    """Render the transfer curve with the Q-point and return PNG bytes."""
    with PLOT_LOCK:
        import matplotlib

        matplotlib.use("Agg")
        from matplotlib.backends.backend_agg import FigureCanvasAgg
        from matplotlib.figure import Figure

        units = result["units"]
        vgs_vals = [p[0] for p in result["curve"]]
        id_vals = [p[1] for p in result["curve"]]
        idq = result["idq_display"]
        vgsq = result["vgsq"]

        fig = Figure(figsize=(6.6, 4.05), dpi=130)
        fig.patch.set_facecolor("#ffffff")
        FigureCanvasAgg(fig)
        ax = fig.add_subplot(111)
        ax.set_facecolor("#ffffff")

        ax.plot(
            vgs_vals,
            id_vals,
            marker="o",
            markersize=5,
            linewidth=2.0,
            color="#1d638b",
            label="Transfer curve (Shockley)",
            zorder=3,
        )
        ax.plot(
            [vgsq],
            [idq],
            marker="s",
            markersize=8,
            color="#d35400",
            markeredgecolor="#8a3600",
            linestyle="none",
            label=(
                f"Q-point (VGSQ = {vgsq:.3f} V, "
                f"IDQ = {_fmt_current(idq, units)})"
            ),
            zorder=5,
        )
        ax.vlines(vgsq, 0.0, idq, colors="#d35400", linestyles="--", linewidth=1.1, alpha=0.75, zorder=2)
        ax.hlines(
            idq,
            min(vgs_vals),
            vgsq,
            colors="#d35400",
            linestyles="--",
            linewidth=1.1,
            alpha=0.75,
            zorder=2,
        )
        ax.axhline(0.0, color="#33475b", linewidth=0.9, zorder=1)
        ax.axvline(0.0, color="#33475b", linewidth=0.9, zorder=1)

        ax.set_xlabel("VGS (V)", fontsize=10.5, color="#17344b")
        ax.set_ylabel(result["current_label"], fontsize=10.5, color="#17344b")
        ax.set_title(
            "N-channel JFET Transfer Characteristic",
            fontsize=11.5,
            color="#103658",
            pad=8,
        )
        ax.grid(True, linestyle="--", alpha=0.35)
        ax.tick_params(labelsize=9, colors="#33475b")
        for spine in ("top", "right"):
            ax.spines[spine].set_visible(False)
        for spine in ("left", "bottom"):
            ax.spines[spine].set_color("#9fb3c8")

        x_lo, x_hi = min(vgs_vals + [0.0]), max(vgs_vals + [0.0])
        x_span = max(x_hi - x_lo, 1e-9)
        ax.set_xlim(x_lo - 0.06 * x_span, x_hi + 0.06 * x_span)

        y_top = max(max(id_vals), idq)
        if y_top <= 0:
            y_top = 1.0
        ax.set_ylim(0.0, y_top * 1.16)

        ax.legend(loc="upper left", fontsize=8.5, frameon=True, framealpha=0.92)
        fig.tight_layout(pad=0.9)

        buf = io.BytesIO()
        fig.savefig(buf, format="png", facecolor=fig.get_facecolor())
        return buf.getvalue()


def plot_data_uri(result: dict[str, Any]) -> str:
    encoded = base64.b64encode(plot_png(result)).decode("ascii")
    return f"data:image/png;base64,{encoded}"


# ---------------------------------------------------------------------------
# HTML fragments
# ---------------------------------------------------------------------------

def _render_errors(errors: list[str]) -> str:
    if not errors:
        return ""
    items = "".join(f"<li>{_esc(message)}</li>" for message in errors)
    return (
        '<div class="banner banner-error" role="alert">'
        "<strong>Invalid input — please fix the following:</strong>"
        f"<ul>{items}</ul></div>"
    )


def _render_unit_tabs(units: str) -> str:
    """Unit selector buttons; clicking one submits the form with switch_units=<target>."""
    buttons = []
    for key, label in (("ma", "mA / kΩ / V"), ("si", "A / Ω / V")):
        active = " is-active" if key == units else ""
        pressed = "true" if key == units else "false"
        buttons.append(
            f'<button type="submit" form="analyze-form" class="mode-tab{active}" '
            f'name="switch_units" value="{key}" aria-pressed="{pressed}" '
            f'title="Switch units; the values already entered are converted automatically">'
            f"{_esc(label)}</button>"
        )
    return "".join(buttons)


def _render_fieldsets(values: dict[str, str], units: str) -> str:
    labels = _unit_labels(units)
    parts = []
    for legend, fields in INPUT_GROUPS:
        rows = []
        for key, label in fields:
            placeholder = ' placeholder="VP"' if key == "vgs_min" else ""
            title = _esc(INPUT_TITLES.get(key, ""))
            rows.append(
                f'<tr><th scope="row"><label for="{key}">{_esc(label)}</label></th>'
                f'<td><input id="{key}" name="{key}" type="text" inputmode="decimal" '
                f'value="{_esc(values.get(key, ""))}" autocomplete="off"{placeholder} '
                f'title="{title}"></td>'
                f'<td class="unit">{_esc(labels[key])}</td></tr>'
            )
        parts.append(
            f'<fieldset class="input-group"><legend>{_esc(legend)}</legend>'
            f'<table class="inputs"><tbody>{"".join(rows)}</tbody></table></fieldset>'
        )
    return "".join(parts)


def _render_chart(state: dict[str, Any]) -> tuple[str, str]:
    result = state["result"]
    if result is None:
        placeholder = (
            '<div class="placeholder"><p>No plot — fix the input errors above '
            "and run the analysis again.</p></div>"
        )
        return placeholder, "The transfer curve appears here after a successful analysis."

    unit = _esc(result["current_unit"])
    chart = (
        f'<img class="chart" src="{state["plot_data_uri"]}" '
        f'alt="Transfer characteristic: ID ({unit}) versus VGS (V) with the self-bias Q-point marked">'
    )
    hint = (
        f"Transfer curve: {result['steps']} points over VGS ∈ "
        f"[{result['lo']:g}, {result['hi']:g}] V. The orange square marks the "
        "self-bias Q-point on the same curve."
    )
    if result.get("clamped") and result.get("note"):
        hint += f' <span class="note-inline">{_esc(result["note"])}</span>'
    return chart, hint


def _render_results_table(result: dict[str, Any] | None, units: str) -> str:
    if result is None:
        rows = [
            ("IDQ", "—"),
            ("VGSQ", "—"),
            ("VDSQ", "—"),
            ("STATUS", '<span class="badge">—</span>'),
        ]
    else:
        if result["status"] == "VALID":
            badge = '<span class="badge badge-ok">VALID</span>'
        else:
            badge = '<span class="badge badge-warn">WARNING</span>'
        rows = [
            ("IDQ", _esc(_fmt_current(result["idq_display"], units))),
            ("VGSQ", _esc(f"{result['vgsq']:.3f} V")),
            ("VDSQ", _esc(f"{result['vdsq']:.3f} V")),
            ("STATUS", badge),
        ]
    body = "".join(
        f'<tr><th scope="row">{label}</th><td class="value">{value}</td></tr>'
        for label, value in rows
    )
    return f'<table class="results"><tbody>{body}</tbody></table>'


def _render_status(result: dict[str, Any] | None) -> str:
    if result is None:
        return ""
    if result["status"] == "VALID":
        limit = result["vgsq"] - result["vp"]
        return (
            '<div class="banner banner-active" role="status">'
            "<strong>STATUS: VALID — Saturation OK</strong>"
            f"<span>VDSQ = {result['vdsq']:.3f} V ≥ VGSQ − VP = {limit:.3f} V. "
            "The Q-point is in the saturation region, so the Shockley model applies.</span>"
            "</div>"
        )
    return (
        '<div class="banner banner-warning" role="status">'
        "<strong>STATUS: WARNING — Outside saturation</strong>"
        f"<span>{_esc(result['message'])}</span>"
        "</div>"
    )


def _render_details(result: dict[str, Any] | None, units: str) -> str:
    if result is None:
        return ""
    r = result
    valid = r["status"] == "VALID"
    limit = r["vgsq"] - r["vp"]
    idq_str = _fmt_current(r["idq_display"], units)
    res_unit = RESISTANCE_SYMBOL[units]
    cur_unit = CURRENT_SYMBOL[units]

    intermediate = [
        (
            "Shockley: ID = IDSS (1 − VGS / VP)²",
            f"IDSS = {r['idss']:g} {cur_unit}, VP = {r['vp']:g} V",
        ),
        ("Self-bias line: VGS = −ID · RS", f"RS = {r['rs']:g} {res_unit}"),
        ("Q-point root in VP ≤ VGS ≤ 0", f"VGSQ = {r['vgsq']:.3f} V, IDQ = {idq_str}"),
        (
            "VDSQ = VDD − IDQ (RD + RS)",
            f"{r['vdd']:g} V − {idq_str} × ({r['rd']:g} + {r['rs']:g}) {res_unit} "
            f"= {r['vdsq']:.3f} V",
        ),
        (
            "Saturation check: VDSQ ≥ VGSQ − VP",
            f"{r['vdsq']:.3f} V ≥ {limit:.3f} V → {'PASS' if valid else 'FAIL (WARNING)'}",
        ),
        (
            "Transfer curve range",
            f"VGS ∈ [{r['lo']:g}, {r['hi']:g}] V, {r['steps']} points",
        ),
    ]
    inter_rows = "".join(
        f'<tr><th scope="row">{_esc(term)}</th><td>{_esc(value)}</td></tr>'
        for term, value in intermediate
    )

    def _id_text(value: float) -> str:
        return f"{value:.6f}" if units == "si" else f"{value:.3f}"

    point_rows = "".join(
        f"<tr><td>{vgs:.3f}</td><td>{_id_text(drain)}</td></tr>"
        for vgs, drain in r["curve"]
    )
    points_table = (
        '<p class="subhead">Transfer points</p>'
        '<table class="compare"><thead><tr><th scope="col" style="text-align:left">VGS (V)</th>'
        f'<th scope="col">{_esc(r["current_label"])}</th></tr></thead>'
        f"<tbody>{point_rows}</tbody></table>"
    )

    note = ""
    if r.get("clamped") and r.get("note"):
        note = f'<p class="hint note-inline">{_esc(r["note"])}</p>'

    return (
        '<details class="details"><summary>Calculation details</summary>'
        f"{note}"
        f'<table class="intermediate"><tbody>{inter_rows}</tbody></table>'
        f"{points_table}</details>"
    )


def _circuit_svg(values: dict[str, str], units: str) -> str:
    vdd = _esc(values.get("vdd") or "—")
    rd = _esc(values.get("rd") or "—")
    rs = _esc(values.get("rs") or "—")
    res_unit = RESISTANCE_SYMBOL[units]
    return f"""<svg class="circuit" viewBox="0 0 320 292" role="img"
     aria-label="N-channel JFET self-bias circuit with RD, RS and RG">
  <!-- VDD rail -->
  <line class="wire" x1="188" y1="26" x2="262" y2="26"/>
  <text class="node-label" x="225" y="17" text-anchor="middle">VDD = {vdd} V</text>

  <!-- RD : VDD to drain -->
  <line class="wire" x1="225" y1="26" x2="225" y2="66"/>
  <rect class="res" x="214" y="66" width="22" height="48" rx="3"/>
  <line class="wire" x1="225" y1="114" x2="225" y2="140"/>
  <text class="part-label" x="242" y="84">RD</text>
  <text class="part-value" x="242" y="100">{rd} {res_unit}</text>
  <line class="wire" x1="225" y1="140" x2="192" y2="140"/>

  <!-- N-channel JFET -->
  <circle class="device" cx="185" cy="160" r="31"/>
  <line class="wire" x1="184" y1="160" x2="58" y2="160"/>
  <line class="channel" x1="192" y1="136" x2="192" y2="184"/>
  <line class="wire" x1="184" y1="147" x2="184" y2="173"/>
  <line class="wire" x1="192" y1="180" x2="225" y2="180"/>
  <polygon class="arrow" points="192,180 201,175 201,185"/>
  <text class="mini-label" x="72" y="150">IG ≈ 0</text>
  <text class="part-label" x="242" y="164">Q1</text>
  <text class="part-value" x="242" y="180">N-JFET</text>

  <!-- RS : source to ground -->
  <line class="wire" x1="225" y1="180" x2="225" y2="202"/>
  <rect class="res" x="214" y="202" width="22" height="46" rx="3"/>
  <line class="wire" x1="225" y1="248" x2="225" y2="272"/>
  <text class="part-label" x="242" y="222">RS</text>
  <text class="part-value" x="242" y="238">{rs} {res_unit}</text>
  <line class="gnd" x1="207" y1="272" x2="243" y2="272"/>
  <line class="gnd" x1="215" y1="278" x2="235" y2="278"/>
  <line class="gnd" x1="221" y1="284" x2="229" y2="284"/>

  <!-- RG : gate to ground -->
  <line class="wire" x1="58" y1="160" x2="58" y2="176"/>
  <rect class="res" x="47" y="176" width="22" height="38" rx="3"/>
  <line class="wire" x1="58" y1="214" x2="58" y2="272"/>
  <text class="part-label" x="10" y="191">RG</text>
  <text class="part-value" x="10" y="207">1 MΩ</text>
  <line class="gnd" x1="40" y1="272" x2="76" y2="272"/>
  <line class="gnd" x1="48" y1="278" x2="68" y2="278"/>
  <line class="gnd" x1="54" y1="284" x2="62" y2="284"/>
</svg>"""


# ---------------------------------------------------------------------------
# Full page
# ---------------------------------------------------------------------------

def handle_post(form: dict[str, str]) -> dict[str, Any]:
    """Process a submitted form, including a unit-system switch.

    When the user clicks the other unit tab, the browser submits the current
    values plus switch_units=<target>. IDSS / RD / RS are converted so the
    physical values stay the same, then the analysis runs in the new units.
    """
    units = str(form.get("units", "ma")).strip().lower()
    if units not in ("ma", "si"):
        units = "ma"
    values = {key: str(form.get(key, "")) for key in FIELD_KEYS}
    switch_to = str(form.get("switch_units", "")).strip().lower()
    if switch_to in ("ma", "si") and switch_to != units:
        values = convert_input_values(values, units, switch_to)
        units = switch_to
    return analyze_values(values, units)


def render_page(state: dict[str, Any]) -> str:
    """Build the complete HTML page for an analysis state."""
    units = state["units"]
    result = state["result"]
    values = state["values"]

    chart_html, chart_hint = _render_chart(state)
    labels = _unit_labels(units)
    mode_label = f"{CURRENT_SYMBOL[units]} / {RESISTANCE_SYMBOL[units]} / V — Shockley + self-bias"

    template = _load_template()
    return template.safe_substitute(
        errors_html=_render_errors(state["errors"]),
        units=units,
        unit_tabs_html=_render_unit_tabs(units),
        fieldsets_html=_render_fieldsets(values, units),
        chart_html=chart_html,
        chart_hint=chart_hint,
        mode_label=_esc(mode_label),
        results_table_html=_render_results_table(result, units),
        circuit_svg=_circuit_svg(values, units),
        status_html=_render_status(result),
        details_html=_render_details(result, units),
    )


# ---------------------------------------------------------------------------
# HTTP server
# ---------------------------------------------------------------------------

class JfetRequestHandler(BaseHTTPRequestHandler):
    server_version = "JfetAnalyzerWeb/1.0"

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        return  # keep the console quiet for a clean demo

    def _send(self, status: int, body: bytes, content_type: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        try:
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def _send_html(self, status: int, state: dict[str, Any]) -> None:
        body = render_page(state).encode("utf-8")
        self._send(status, body, "text/html; charset=utf-8")

    def do_GET(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        path = parsed.path
        if path == "/static/style.css":
            self._send(200, CSS_PATH.read_bytes(), "text/css; charset=utf-8")
            return
        if path == "/favicon.ico":
            self._send(204, b"", "image/x-icon")
            return
        if path in ("/", "/index.html"):
            query = parse_qs(parsed.query)
            units = (query.get("units") or ["ma"])[0].strip().lower()
            if units not in ("ma", "si"):
                units = "ma"
            values = dict(SI_VALUES if units == "si" else DEFAULT_VALUES)
            self._send_html(200, analyze_values(values, units))
            return
        self._send(404, b"<h1>404 Not Found</h1>", "text/html; charset=utf-8")

    def do_POST(self) -> None:  # noqa: N802
        if urlparse(self.path).path != "/analyze":
            self._send(404, b"<h1>404 Not Found</h1>", "text/html; charset=utf-8")
            return
        try:
            length = int(self.headers.get("Content-Length", "0") or "0")
        except ValueError:
            length = -1
        if length < 0 or length > 65536:
            self._send(413, b"<h1>413 Payload Too Large</h1>", "text/html; charset=utf-8")
            return
        raw = self.rfile.read(length).decode("utf-8", errors="replace")
        form = {
            key: values[-1]
            for key, values in parse_qs(raw, keep_blank_values=True).items()
        }
        self._send_html(200, handle_post(form))


def make_server(host: str = "127.0.0.1", port: int = 5000) -> ThreadingHTTPServer:
    """Create the HTTP server (port=0 picks a free port). Caller runs serve_forever()."""
    server = ThreadingHTTPServer((host, port), JfetRequestHandler)
    server.daemon_threads = True
    return server


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        description="Run the JFET Analyzer web app (Python stdlib + matplotlib)."
    )
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=5000)
    parser.add_argument(
        "--no-browser",
        action="store_true",
        help="Do not open the default browser automatically",
    )
    args = parser.parse_args(argv)

    try:
        server = make_server(args.host, args.port)
    except OSError as exc:
        raise SystemExit(
            f"ERROR: cannot start server on {args.host}:{args.port}: {exc}"
        ) from None

    host, port = server.server_address[:2]
    url = f"http://{host}:{port}/"
    print(f"JFET Analyzer web app running at {url}")
    print("Press Ctrl+C to stop.")
    if not args.no_browser:
        threading.Timer(0.4, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
