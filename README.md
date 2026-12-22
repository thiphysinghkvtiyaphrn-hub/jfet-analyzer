# Lab 06 — FET Bias & Q-Point Analyzer

[![Static Web App](https://img.shields.io/badge/Web%20App-HTML%20%2B%20CSS%20%2B%20JS-0c7c86)](#-static-web-app)
[![Tests](https://img.shields.io/badge/tests-99%20passing-2f7d5b)](#-การทดสอบ)
[![Verify](https://img.shields.io/badge/verify-61%2F61%20checks-2f7d5b)](#-การทดสอบ)

เครื่องมือวิเคราะห์ DC Q-point ของ N-channel FET สำหรับ Lab 06 (ENG29 2121) ต่อยอดจาก `jfet-analyzer` (Lab 5) รองรับ:

- **FET 3 ตระกูล**: N-channel JFET, N-channel depletion-mode MOSFET (d-MOSFET), N-channel enhancement-mode MOSFET (e-MOSFET)
- **วิธีไบอัส 4 แบบ**: Fixed Bias, Self-Bias, Voltage-Divider Bias, Drain-to-Gate Feedback Bias
- **กรณีอ้างอิง EE01–EE09** ครบพร้อมปุ่มโหลดค่า
- **Static Web App** เปิดได้ทันทีไม่ต้องติดตั้งอะไร ไม่มี backend/fetch ใช้ได้ทั้ง `file://`, local server และ GitHub Pages
- **Python reference core + CLI** สำหรับตรวจสอบย้อนหลังและทำ automated tests
- **Independent verification** 61 checks ตรวจสมการและค่าคาดหมายแยกจาก solver

> รายละเอียดผลตรวจสอบทั้งหมด พร้อมภาพหน้าจอ: [`docs/lab06_validation.md`](docs/lab06_validation.md)

![Lab 06 EE02 JFET Self-Bias](docs/lab06_EE02_jfet_self.png)

## เริ่มใช้งาน

### 1) Static Web App (แนะนำ)

**วิธีที่ง่ายที่สุด:** เปิดไฟล์ [`index.html`](index.html) ด้วยเบราว์เซอร์โดยตรง (double-click) — ทำงานได้แม้ออฟไลน์

หรือรันผ่าน local server:

```bash
python webapp.py
# เปิด http://127.0.0.1:8000/index.html และเปิด browser ให้อัตโนมัติ
# ตัวเลือก: python webapp.py --port 8080 --no-browser

# หรือใช้ stdlib ของ Python โดยตรง
python -m http.server 8000
```

**GitHub Pages:** workflow [`.github/workflows/pages.yml`](.github/workflows/pages.yml) จะ copy `index.html` และ `web/` ไป deploy อัตโนมัติเมื่อ push ขึ้น `main`

- Repository: <https://github.com/thiphysinghkvtiyaphrn-hub/jfet-analyzer>
- Pages (หลัง deploy จาก `main`): <https://thiphysinghkvtiyaphrn-hub.github.io/jfet-analyzer/>

### 2) CLI (Python reference)

```bash
python lab06.py --all                 # ตาราง EE01–EE09
python lab06.py --case EE02           # กรณีเดียว
python lab06.py --case EE03 --json    # JSON เต็ม (มี roots, params, notes)
python lab06.py --case EE02 --vdd 7   # override input -> WARNING
python lab06.py --case EE03 --units si
python lab06.py --device emosfet --bias fixed --vt 2 --k 1 --vdd 15 --vg 4 --rd 2
```

### 3) การทดสอบ

```bash
python -m unittest discover -s tests   # 99 tests (Lab 05 + Lab 06)
python verify_lab06.py                 # 61 independent checks -> ALL CHECKS PASSED
```

## Static Web App ใช้งานอย่างไร

- **แถบ EE01–EE09** ด้านบน: คลิกเพื่อโหลดอุปกรณ์ วิธีไบอัส และค่าอินพุตของกรณีนั้นทันที
- **FET FAMILY / BIAS METHOD / UNIT SYSTEM**: เลือกได้อิสระ; วิธีที่ไม่รองรับจะถูก disable
  - JFET และ d-MOSFET: Fixed, Self-Bias, Voltage-Divider
  - e-MOSFET: Fixed, Voltage-Divider, Feedback (ไม่มี Self-Bias ตามขอบเขตใบงาน)
- **ช่องอินพุต** อัปเดตผลแบบ live ทุกครั้งที่พิมพ์ (`input` event) หรือกด **Analyze & Plot**
  - JFET/d-MOSFET: `IDSS`, `VP`
  - e-MOSFET: `VT`, `K`
  - วงจร: `VDD`, `RD`, และ `VG` (Fixed) / `RS` (Self, Divider) / `R1`, `R2` (Divider)
- **หน่วย**: สลับ `mA / kΩ / V` (K ใน mA/V²) ↔ `A / Ω / V` (K ใน A/V²) ระบบแปลงเฉพาะ `IDSS, K, RD, RS, R1, R2` ให้อัตโนมัติ ไม่แปลงแรงดัน
- **ผลลัพธ์**: `IDQ, VGSQ, VDSQ, VG, VS, VD`, ป้ายสถานะ, node strip (`VG − VS = VGSQ`, `VD − VS = VDSQ`) และ formula note
- **Schematic** (SVG) เปลี่ยนตามอุปกรณ์และวิธีไบอัส:
  - JFET: ลูกศรเกตชี้เข้า channel
  - d-MOSFET: channel ต่อเนื่อง + body arrow ต่อ source
  - e-MOSFET: channel ขาด 3 segment + body arrow ต่อ source
  - แสดง `RG = 1 MΩ` ทุกวงจร (`IG ≈ 0` ⇒ ไม่มี DC voltage drop) และค่า `RD, RS, R1, R2, VDD, VG` ตามอินพุต
- **กราฟ 2 กราฟ (inline SVG, อัปเดตตามอินพุต)**
  1. **Transfer Characteristic × Bias Line** บนแกน VGS–ID: เส้นอุปกรณ์ (clamp `ID = 0` ที่ cutoff), เส้น bias line, จุด Q
  2. **DC Drain Load Line** บนแกน VDS–ID: `VDS = VDD − ID·(RD + RS)` พร้อมจุด Q และบริเวณ saturation/ohmic
- **Calculation details** (กางได้): สมการที่ใช้, การแทนค่า, สมการกำลังสอง, รากทั้งหมดพร้อมเหตุผล Accept/Reject, การแทนค่า node voltages, ตรวจ saturation และ residual
- **Validation**: ถ้าอินพุตผิดจะเห็นเฉพาะ error banner และผลลัพธ์/กราฟ/schematic เดิมถูกล้างเป็น placeholder (ไม่มี stale result)

### สถานะ (Status)

| Status | ความหมาย |
|---|---|
| `VALID` | มีรากทางกายภาพและผ่าน `VDS ≥ VGS − VP` (JFET/d-MOSFET) หรือ `VDS ≥ VGS − VT` (e-MOSFET) |
| `CUTOFF` | `VGS ≤ VP` หรือ `VGS ≤ VT` ⇒ `ID = 0`, `VDS = VDD` |
| `WARNING` | มีราก conducting แต่ `VDS <` threshold ⇒ อยู่นอก saturation (ohmic/triode) จึงไม่ยืนยัน model |
| `OUT_OF_MODEL` | JFET มี `VGS > 0 V` (forward gate bias) นอกขอบเขตแบบจำลอง N-JFET — ไม่ใช่ Q-point ที่ยืนยันแล้ว |
| `NO_ROOT` | ไม่มีรากทางกายภาพใน conducting region |

ไม่มีการรายงาน `VALID` เมื่อ saturation ล้มเหลว

## แบบจำลองและสมการ

### Device equations

| อุปกรณ์ | สมการ | เงื่อนไขอินพุต |
|---|---|---|
| N-channel JFET | `ID = IDSS (1 − VGS/VP)²` สำหรับ `VGS > VP`, `ID = 0` สำหรับ `VGS ≤ VP` | `IDSS > 0`, `VP < 0`; ใช้ได้เฉพาะ `VP ≤ VGS ≤ 0` (ถ้า `VGS > 0` → `OUT_OF_MODEL`) |
| N-channel d-MOSFET | `ID = IDSS (1 − VGS/VP)²` สำหรับ `VGS > VP`, `ID = 0` สำหรับ `VGS ≤ VP` | `IDSS > 0`, `VP < 0`; อนุญาต `VGS > 0` (enhancement mode) |
| N-channel e-MOSFET | `ID = K (VGS − VT)²` สำหรับ `VGS > VT`, `ID = 0` สำหรับ `VGS ≤ VT` | `VT > 0`, `K > 0` |

### Bias relations

| วิธีไบอัส | ความสัมพันธ์ | รูปแบบ `VGS = c − Reff·ID` |
|---|---|---|
| Fixed Bias | `VGS = VG` | `c = VG`, `Reff = 0` |
| Self-Bias | `VGS = −ID·RS` | `c = 0`, `Reff = RS` |
| Voltage-Divider | `VG = VDD·R2/(R1 + R2)`, `VGS = VG − ID·RS` | `c = VG`, `Reff = RS` |
| Drain-to-Gate Feedback | `VG ≈ VD = VDD − ID·RD` (`IG ≈ 0`), `VGS = VDD − ID·(RD + RS)` | `c = VDD`, `Reff = RD + RS` (EE09: `RS = 0`, source grounded) |

`RG = 1 MΩ` ไม่มีผล DC ในอุดมคติเพราะ `IG ≈ 0` จึงไม่มี voltage drop คร่อม `RG` — แสดงใน UI และ schematic ทุกวงจรเพื่ออธิบายว่าเกตถูก reference ไว้เท่านั้น

### Node voltages และ saturation check

```text
VS  = ID · RS
VD  = VDD − ID · RD
VDS = VDD − ID · (RD + RS)
VG  = VS + VGS
```

- JFET / d-MOSFET: saturation เมื่อ `VDS ≥ VGS − VP`
- e-MOSFET: saturation เมื่อ `VDS ≥ VGS − VT`

### การเลือกราก (root selection)

1. แทน `VGS = c − Reff·ID` ลงในสมการอุปกรณ์
2. ถ้า `c ≤ threshold` ⇒ `CUTOFF` ทันที (ไม่แก้สมการกำลังสอง)
3. ถ้า `Reff = 0` (Fixed) ⇒ แทน `VGS = VG` โดยตรง
4. ถ้า `Reff > 0` ⇒ แก้สมการกำลังสอง `a·ID² + b·ID + c = 0`
   - JFET/d-MOSFET: `A = IDSS/VP²`, `B = VP − c` ⇒ `(A·Reff²)ID² + (2A·B·Reff − 1)ID + A·B² = 0`
   - e-MOSFET: `B = c − VT` ⇒ `(K·Reff²)ID² − (2K·B·Reff + 1)ID + K·B² = 0`
5. Reject รากที่ `ID < 0`, รากที่ `VGS ≤ threshold` (cutoff / spurious), และรากที่ JFET ให้ `VGS > 0`
6. ตรวจ saturation ของรากที่เลือก → `VALID` หรือ `WARNING`

ความสำคัญของการ clamp cutoff: ที่ EE09 ราก `ID = 6.25 mA` ให้ `VGS = −0.5 V ≤ VT` ซึ่งเป็นรากปลอมถ้าไม่ clamp — ระบบ reject รากนี้และเลือกราก `ID = 4 mA, VGS = 4 V`; ที่ EE08 ราก `18 mA` ให้ `VGS = −4 V` จึงถูก reject เหลือ `2 mA`, เช่นกัน

## กรณีอ้างอิง EE01–EE09

ค่าต่อไปนี้เป็นผลที่ตรวจแล้วทั้งใน Python core, static web app และ `verify_lab06.py` (หน่วย mA / kΩ / V, K ใน mA/V²)

| Case | Device | Bias | IDQ (mA) | VGSQ (V) | VDSQ (V) | VG (V) | VS (V) | VD (V) | Status |
|---|---|---|---:|---:|---:|---:|---:|---:|---|
| EE01 | JFET | Fixed | 2.000 | −2.000 | 11.000 | −2.000 | 0.000 | 11.000 | VALID |
| EE02 | JFET | Self-Bias | 2.000 | −2.000 | 9.000 | 0.000 | 2.000 | 11.000 | VALID |
| EE03 | JFET | Voltage-Divider | 4.127 | −1.127 | 6.746 | 3.000 | 4.127 | 10.873 | VALID |
| EE04 | d-MOSFET | Fixed | 12.500 | 1.000 | 8.750 | 1.000 | 0.000 | 8.750 | VALID |
| EE05 | d-MOSFET | Self-Bias | 2.000 | −2.000 | 9.000 | 0.000 | 2.000 | 11.000 | VALID |
| EE06 | d-MOSFET | Voltage-Divider | 11.266 | 0.747 | 7.114 | 3.000 | 2.253 | 9.367 | VALID |
| EE07 | e-MOSFET | Fixed | 4.000 | 4.000 | 7.000 | 4.000 | 0.000 | 7.000 | VALID |
| EE08 | e-MOSFET | Voltage-Divider | 2.000 | 4.000 | 10.000 | 5.000 | 1.000 | 11.000 | VALID |
| EE09 | e-MOSFET | Feedback | 4.000 | 4.000 | 4.000 | 4.000 | 0.000 | 4.000 | VALID |

ตัวอย่างผล sensitivity/status ที่ตรวจแล้ว (รายละเอียดทั้งหมดใน [`docs/lab06_validation.md`](docs/lab06_validation.md)):

- EE02 ปรับ `RS` 0.8 → 2.312 mA / `VGS` −1.850 V / `VDS` 8.526 V (VALID); 1.2 → 1.767 mA / −2.120 V / 9.346 V (VALID)
- EE02 ปรับ `VDD`: 10 → `VDS` 4.000 V (VALID), 8 → 2.000 V (VALID ที่ขอบ), 7 → 1.000 V (WARNING)
- EE07 ปรับ `VG`: 1.5 หรือ 2 → CUTOFF; 3 → 1 mA (VALID); 5 → 9 mA, `VDS` −3 V (WARNING)
- EE01 ปรับ `VG = 1` → OUT_OF_MODEL; `VG = −5` → CUTOFF

## ตัวอย่างความสอดคล้องของสมการ

1. **JFET — EE02 (Self-Bias)**: `ID = 8(1 − (−2)/(−4))² = 2.000 mA`, `VGS = −ID·RS = −2.000 V`,
   `VDS = 15 − 2(2 + 1) = 9.000 V`, ตรวจ `9.000 ≥ −2 − (−4) = 2.000 V` → VALID
2. **d-MOSFET — EE06 (Divider)**: `VG = 15×100/(400+100) = 3.000 V`, `VGS = 3 − 0.2(11.266) = 0.7468 V`,
   `ID = 8(1 − 0.7468/(−4))² = 11.266 mA`, `VDS = 15 − 11.266(0.5 + 0.2) = 7.114 V ≥ 4.747 V` → VALID
3. **e-MOSFET — EE09 (Feedback)**: `VGS = 12 − 2ID`, `ID = (VGS − 2)²` ⇒ `4ID² − 41ID + 100 = 0`
   → ราก `4 mA (VGS 4 V)` หรือ `6.25 mA (VGS −0.5 V, ถูก reject)`; ตรวจ `1×(4 − 2)² = 4.000 mA`,
   `VDS = 12 − 4(2) = 4.000 V ≥ 4 − 2 = 2.000 V` → VALID
4. **e-MOSFET — EE08 (Divider)**: `VG = 5 V`, `VGS = 5 − 0.5ID`, `ID = 0.5(VGS − 2)²`
   → ราก `18 mA (VGS −4 V, reject)` และ `2 mA (VGS 4 V, accept)`, `VDS = 15 − 2(2.5) = 10.000 V ≥ 2.000 V` → VALID

## ไฟล์ในโปรเจกต์

```text
jfet-analyzer/
├── index.html                    # Static Web App — Lab 06 (UI shell + preset grid + SVG slots)
├── webapp.py                     # Local static server (stdlib, ไม่ใช้ framework)
├── web/static/
│   ├── lab06.css                 # Lab 06 styling (responsive)
│   ├── app.js                    # Solver ในเบราว์เซอร์ + SVG schematic/charts + DOM wiring
│   └── style.css                 # (legacy Lab 5 — คงไว้)
├── src/fet_lab06.py              # Python reference core: presets, validation, units, root selection
├── lab06.py                      # CLI (--case, --all, --json, --units, overrides)
├── verify_lab06.py               # Independent verification 61 checks
├── tests/
│   ├── test_fet_lab06.py         # Solver/physics/validation/units
│   ├── test_lab06_cli.py         # CLI + verify script
│   ├── test_static_web.py        # Lab 06 HTML/JS/CSS structure checks
│   └── test_*.py (Lab 5 เดิม)     # ยังคงผ่านทั้งหมด
├── docs/
│   ├── lab06_validation.md       # Validation report ฉบับเต็ม
│   └── lab06_*.png               # ภาพหน้าจอหลักฐาน
├── .github/workflows/pages.yml   # Deploy static site ไป GitHub Pages
└── README.md
```

> หมายเหตุ: โค้ด Lab 5 เดิม (`src/jfet_model.py`, `src/self_bias.py`, `src/web_app.py`, `web/templates/index.html`, `web/static/style.css`, desktop/GUI เดิม ฯลฯ) ถูกเก็บไว้และยังผ่าน unittest เดิม; `webapp.py` ถูกปรับให้เสิร์ฟ static Lab 06 app

## ข้อจำกัด

- วิเคราะห์เฉพาะ DC bias/Q-point ไม่มี AC small-signal, temperature effects, P-channel หรือ SPICE
- ใช้แบบจำลอง Shockley กับ d-MOSFET ต่อเนื่องทั้ง depletion (`VGS < 0`) และ enhancement (`VGS > 0`) ตามขอบเขตใบงาน
- JFET ไม่รองรับ forward gate bias (`VGS > 0`) → `OUT_OF_MODEL`
- Feedback bias ในขอบเขตนี้เป็นของ e-MOSFET (source grounded, `RS = 0`); JFET/d-MOSFET + Feedback ถูก reject
- e-MOSFET Self-Bias ไม่อยู่ในขอบเขต EE01–EE09 และถูก disable ใน UI
