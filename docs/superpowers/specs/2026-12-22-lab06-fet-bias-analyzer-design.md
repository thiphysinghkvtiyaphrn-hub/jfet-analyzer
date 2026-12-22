# Lab 06 — FET Bias & Q-Point Analyzer (Design)

## Intent

ต่อยอด `jfet-analyzer` (Lab 5) ให้เป็นระบบวิเคราะห์ DC Q-point ของ N-channel FET
ครบ 3 ตระกูล (JFET, d-MOSFET, e-MOSFET) และ 4 วิธีไบอัส (Fixed, Self, Voltage Divider,
Drain-to-Gate Feedback) ครอบคลุม EE01–EE09 ตามใบงาน Lab 06 โดยผู้ใช้เลือกอุปกรณ์/วงจร
ปรับค่า และเห็น Q-point + กราฟ + สถานะ + วงจรที่อัปเดตตาม Input ปัจจุบัน

## Approaches considered

1. **Static web app (HTML/CSS/JS) + Python reference solver** — เลือกทางนี้
   เปิด `index.html` ได้ทันที, deploy GitHub Pages ได้, Graf SVG ในเบราว์เซอร์,
   และมี solver Python คู่กันสำหรับ unittest / verify / CLI ตรวจสมการอิสระ
2. ขยาย Python `src/web_app.py` (http.server + matplotlib) ต่อ — ต้องรันเซิร์ฟเวอร์
   และผูกกราฟเป็น PNG; ไม่เหมาะกับ GitHub Pages และแก้ UI ยากกว่า
3. ขยาย tkinter desktop app — ไม่ใช่ Web UI ตามโจทย์

## Scope (functional)

- Device: `jfet`, `dmosfet`, `emosfet`; Bias: `fixed`, `self`, `divider`, `feedback`
- Supported pairs: EE01 JFET-Fixed, EE02 JFET-Self, EE03 JFET-Divider,
  EE04 dMOSFET-Fixed, EE05 dMOSFET-Self, EE06 dMOSFET-Divider,
  EE07 eMOSFET-Fixed, EE08 eMOSFET-Divider, EE09 eMOSFET-Feedback
- Inputs (internal units mA, kΩ, V, mA/V²): `idss`, `vp`, `vt`, `k`,
  `vdd`, `vg`, `rd`, `rs`, `r1`, `r2`; `RG` = 1 MΩ constant in schematic (IG≈0)
- Units toggle: `ma` (mA/kΩ/V, K in mA/V²) ↔ `si` (A/Ω/V, K in A/V²), auto-convert fields
- Presets EE01–EE09 buttons (load values + device + bias)
- Outputs: `IDQ`, `VGSQ`, `VDSQ`, `VG`, `VS`, `VD`, device/bias, status badge, message,
  schematic SVG per device+bias, calculation details with quadratic/roots/checks
- Statuses: `VALID` (saturation OK), `CUTOFF` (ID=0, device off), `WARNING`
  (conducting root but saturation check fails → model not verified), `OUT_OF_MODEL`
  (JFET VGS > 0 forward gate bias), `NO_ROOT`
- Graphs (inline SVG, both update with inputs):
  1. Device transfer characteristic clamped at cutoff + circuit bias line + Q
  2. DC drain load line `VDS = VDD − ID(RD+RS)` + Q on VDS–ID axes
- Calculation details: substitution, quadratic coefficients, both roots + rejected
  reason, physical root, node voltage substitution, saturation check

## Equations

- JFET/d-MOSFET: `ID = IDSS (1 − VGS/VP)²` for `VGS > VP`, else 0; require `IDSS>0, VP<0`
  - JFET valid only `VP ≤ VGS ≤ 0`; VGS > 0 → OUT_OF_MODEL
  - d-MOSFET allows `VGS > 0` (enhancement mode under Shockley model)
- e-MOSFET: `ID = K (VGS − VT)²` for `VGS > VT`, else 0; `K>0`, `VT>0`
- Bias relation `VGS = c − Reff·ID`:
  - fixed: `c = VG`, `Reff = 0`
  - self: `c = 0`, `Reff = RS`
  - divider: `c = VG = VDD·R2/(R1+R2)`, `Reff = RS`
  - feedback: `c = VDD`, `Reff = RD + RS` (RS = 0 for e-MOSFET feedback; formula general)
- Quadratic (conducting root):
  - JFET/d: `A = IDSS/VP²`, `B = VP − c`; `(A·Reff²)ID² + (2A·B·Reff − 1)ID + A·B² = 0`
  - e: `B = c − VT`; `(K·Reff²)ID² − (2K·B·Reff + 1)ID + K·B² = 0`
  - select root with `ID ≥ 0` and conducting `VGS > VP` (or `> VT`); cutoff if `c ≤ VP` (or `≤ VT`)
- Node voltages: `VS = ID·RS`, `VD = VDD − ID·RD`, `VDS = VDD − ID(RD+RS)`, `VG = VS + VGS`
- Saturation: j/d `VDS ≥ VGS − VP`; e `VDS ≥ VGS − VT`

## Non-goals

- P-channel, AC small-signal, SPICE, temperature effects
- d-MOSFET/JFET Feedback bias (not in EE01–EE09 scope matrix)

## Verification

- Python unittest: `tests/test_fet_lab06.py` (9 presets, cutoff, warning, out-of-model,
  sensitivity, validation, units, root selection) + updated `tests/test_static_web.py`
- Independent `verify_lab06.py` (hard-coded expected values + residual checks, no solver reuse)
- Browser smoke check via in-app browser: load presets, numeric readouts match Python,
  both SVGs render, schematic renders for all 4 bias types, no console errors
- Screenshots saved in `docs/`; validation note `docs/lab06_validation.md`
