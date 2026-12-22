# Lab 06 FET Bias & Q-Point Analyzer Implementation Plan

> **For agentic workers:** Execute task-by-task, inline, TDD. Steps use checkbox (`- [ ]`).

**Goal:** Extend `jfet-analyzer` into a web-based N-channel FET bias/Q-point analyzer covering JFET, d-MOSFET, e-MOSFET × Fixed/Self/Divider/Feedback (EE01–EE09) with equations, graphs, schematic, status and independent verification.

**Architecture:** Static browser app (`index.html`, `web/static/app.js`, `web/static/style.css`) computes everything client-side and draws SVG graphs/schematics. A mirrored Python reference core (`src/fet_lab06.py`) provides the same solver for unittest, CLI and independent verification (`verify_lab06.py`).

**Tech Stack:** HTML5, CSS3, vanilla ES5-compatible JavaScript (no dependencies, no fetch), Python 3.10+ stdlib, unittest.

**Spec:** `docs/superpowers/specs/2026-12-22-lab06-fet-bias-analyzer-design.md`

## Global Constraints

- Internal units mA / kΩ / V; K in mA/V²; SI toggle converts IDSS, K, RD, RS, R1, R2 (not voltages)
- No `fetch(` / `XMLHttpRequest` in `app.js` (must work from `file://`)
- Statuses: `VALID`, `CUTOFF`, `WARNING`, `OUT_OF_MODEL`, `NO_ROOT`; invalid input → error banner only, no results/graphs
- JFET VGS > 0 → `OUT_OF_MODEL`; d-MOSFET allows VGS > 0; e-MOSFET uses threshold square law with cutoff at VGS ≤ VT
- Physical root only: j/d `VGS > VP`; e `VGS > VT`; cutoff root when c ≤ threshold
- Graphs: transfer+bias line on VGS–ID; drain load line on VDS–ID (never mix); clamp transfer to 0 below cutoff
- Presets EE01–EE09 exactly as in `Lab06_FET_AI_Development_2-2569.html`; EE01/EE05 chosen values documented
- All existing Lab 5 tests for legacy modules/CLI/web_app remain green

## Review Focus

- Cutoff edge: VGS exactly at VP/VT and below → ID=0, VDS=VDD, node voltages consistent, no negative zero
- Spurious parabola roots: e.g. EE09 root VGS=−0.5, EE08 root ID=18 must be rejected with reason
- Saturation failure (EE02 VDD=6/7) → WARNING, not VALID; boundary VDD=8 → VALID
- Unit toggle round-trip (ma↔si) preserves physical values and results
- Empty/invalid fields for hidden or visible controls never crash JS or show stale results

---

### Task 1: Python reference core + tests

**Files:** Create `src/fet_lab06.py`, `tests/test_fet_lab06.py`

**Interfaces:**
- `PRESETS: dict[str, dict]` keyed `EE01`..`EE09` with `device`, `bias`, and raw `ma` unit field strings
- `analyze_values(values: dict[str,str], units: str = "ma") -> dict` → `{"units","values","errors","result"}`
- `result` has `status, message, device, bias, idq, vgsq, vdsq, vg, vs, vd, limit, saturation, cutoff, roots, quadratic, ...`
- `convert_values(values, from_units, to_units) -> dict`
- `device_current(device, params, vgs) -> float`

- [ ] Write failing tests for 9 presets, cutoff, warning, out-of-model, sensitivity, validation, units
- [ ] Implement solver & validation in `src/fet_lab06.py`; run tests green

### Task 2: CLI + independent verification

**Files:** Create `lab06.py`, `verify_lab06.py`, `tests/test_lab06_cli.py`

- [ ] Write tests for `--case EE02` numeric output and verify script exit code
- [ ] Implement CLI (`--case`, `--all`, `--json`) and `verify_lab06.py` with independent expected values + residuals
- [ ] Run both; confirm `ALL CHECKS PASSED`

### Task 3: Static web app UI (HTML/CSS/JS)

**Files:** Rewrite `index.html`, `web/static/style.css`, `web/static/app.js`; update `tests/test_static_web.py`

- [ ] Write structural tests first (fields, presets EE01–EE09, unit tabs, no fetch, ids consistent, JS has statuses/equations/preset values)
- [ ] Build HTML layout: header, preset strip, inputs (device/bias tabs, units, dynamic fields), results + schematic, two graph slots, status, details
- [ ] Implement JS solver mirroring `src/fet_lab06.py`, SVG transfer+bias chart, SVG load-line chart, schematic generator for device × bias, renderers, events (presets, tabs, units, auto-update)
- [ ] Style CSS (navy/teal Lab 5 visual language, responsive)
- [ ] Browser smoke test via in-app browser: numeric parity for 9 presets, cutoff/warning cases, SVG count, no console errors, screenshots

### Task 4: Launcher, docs, evidence, final verification

**Files:** Modify `webapp.py` (serve static Lab 06 app), `README.md`; create `docs/lab06_validation.md`; add screenshots; `.github/workflows/pages.yml` unchanged (deploys new index.html)

- [ ] `webapp.py` serves repo root static app (`--port`, `--no-browser`); test it
- [ ] Write validation doc with hand calculations + screenshots + expected case table
- [ ] Update README (Lab 06 primary, how to open, features, cases, tests, legacy Lab 5)
- [ ] Run full unittest suite, verify_lab06.py, browser parity check, git commit
