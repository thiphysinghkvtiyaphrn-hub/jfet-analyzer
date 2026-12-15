# Validation — JFET Analyzer

สภาพแวดล้อมที่ทดสอบ (เครื่องนี้):
- Python 3.12.10 (`C:\Users\CCS\AppData\Local\Programs\Python\Python312\python.exe`)
- matplotlib 3.11.2
- OS: Windows (win32)

คำสั่งรันทดสอบอัตโนมัติ:

```powershell
python -m unittest discover -s tests -v
```

ผล: `Ran 62 tests ... OK` (รวม tests ของ Desktop App, Web App (Python), Static Web App (HTML/JS) และการแปลงหน่วยเมื่อสลับระบบหน่วย)

ตรวจอิสระเทียบสมการ (ทุกเคส J1–J6 + หน่วย SI):

```powershell
python verify.py
```

ผล: `Total: 13 checks | PASS: 13 | FAIL: 0` → `RESULT: ALL CHECKS PASSED`

## ตารางผลการตรวจ (J1–J6)

| Case | Input | Expected | Observed (จาก CLI/ฟังก์ชัน) | PASS/FAIL |
|---|---|---|---|---|
| J1 ($V_{GS}=0$) | $I_{DSS}=8\text{ mA}, V_P=-4\text{ V}, V_{GS}=0\text{ V}$ | $I_D = 8.0\text{ mA}$ | `transfer_current(8,-4,0) = 8.0` / ตาราง CLI แถว `VGS=0.000` ให้ `ID=8.000 mA` | PASS |
| J2 (Cutoff) | $I_{DSS}=8\text{ mA}, V_P=-4\text{ V}, V_{GS}=-4\text{ V}$ | $I_D = 0.0\text{ mA}$ | `transfer_current(8,-4,-4) = 0.0` / ตาราง CLI แถว `VGS=-4.000` ให้ `ID=0.000 mA` | PASS |
| J3 (กลางช่วง) | $I_{DSS}=8\text{ mA}, V_P=-4\text{ V}, V_{GS}=-2\text{ V}$ | $I_D = 2.0\text{ mA}$ | `transfer_current(8,-4,-2) = 2.0` / ตาราง CLI แถว `VGS=-2.000` ให้ `ID=2.000 mA` | PASS |
| J4 (Self-Bias ปกติ) | $V_{DD}=15\text{ V}, R_D=2\text{ k}\Omega, R_S=1\text{ k}\Omega, I_{DSS}=8\text{ mA}, V_P=-4\text{ V}$ | $I_{DQ}=2\text{ mA}, V_{GSQ}=-2\text{ V}, V_{DSQ}=9\text{ V},$ ผ่าน $V_{DS}\ge V_{GS}-V_P$ | `IDQ = 2.000 mA`, `VGSQ = -2.000 V`, `VDSQ = 9.000 V`, `STATUS: VALID` | PASS |
| J5 (Warning / นอก Saturation) | เดิมแต่ $V_{DD}=6\text{ V}$ | ต้องเตือนเพราะ $V_{DS} < V_{GS}-V_P$ | `IDQ = 2.000 mA`, `VGSQ = -2.000 V`, `VDSQ = 0.000 V`, `STATUS: WARNING`, ข้อความ `VDSQ = 0.000 V < VGS - VP = 2.000 V` | PASS |
| J6 (Input ผิดช่วง) | $V_{GS}=+1\text{ V}$ (หรือ $V_P=+4\text{ V}$) | ปฏิเสธ/แจ้ง Error ไม่คำนวณต่อ | `transfer_current(..., vgs=+1)` raise `ValueError: VGS > 0 is outside Lab 5 scope...`; CLI `--vp 4` คืน exit code 2 และพิมพ์ `ERROR: VP must be < 0 (N-channel JFET)` ทาง stderr | PASS |

## การแทนค่าด้วยมือ (Manual Check)

### 1) Transfer (J3)
สมการ Shockley (ช่วง $V_P \le V_{GS} \le 0$):

$$
I_D = I_{DSS}\left(1-\frac{V_{GS}}{V_P}\right)^2 = 8\,\text{mA}\left(1-\frac{-2}{-4}\right)^2 = 8\,(1-0.5)^2 = 8\,(0.25)=2.0\,\text{mA}
$$

ตรงกับผลโปรแกรม (`2.000 mA`).

### 2) Self-Bias (J4)
จากวงจร self-bias: $V_{GS}=-I_D R_S = -I_D(1\,\text{k}\Omega)$ (หน่วย mA·kΩ = V)

แทนใน Shockley:

$$
I_D = 8\left(1-\frac{-I_D}{-4}\right)^2 = 8\left(1-\frac{I_D}{4}\right)^2
$$

ให้ $x=I_D$ (mA):

$$
x = 8\left(1-\frac{x}{2}+\frac{x^2}{16}\right)=8-4x+\frac{x^2}{2}
$$

$$
\frac{x^2}{2}-5x+8=0 \;\Rightarrow\; x^2-10x+16=0 \;\Rightarrow\; (x-2)(x-8)=0
$$

ได้ราก $I_D=8\text{ mA}$ หรือ $2\text{ mA}$

- $I_D=8\text{ mA} \Rightarrow V_{GS}=-8\text{ V}$ ซึ่งอยู่นอกช่วง $[V_P,0]=[-4,0]$ (ไม่ใช่รากทางฟิสิกส์)
- $I_D=2\text{ mA} \Rightarrow V_{GS}=-2\text{ V}$ อยู่ในช่วง $[-4,0]$ (รากที่ถูกต้อง)

ดังนั้น $I_{DQ}=2\text{ mA}, V_{GSQ}=-2\text{ V}$

คำนวณ $V_{DSQ}$:

$$
V_{DSQ}=V_{DD}-I_{DQ}(R_D+R_S)=15-2(2+1)=15-6=9\text{ V}
$$

ตรวจ Saturation: $V_{DSQ} \ge V_{GSQ}-V_P \;\Rightarrow\; 9 \ge (-2)-(-4)=2$ ผ่าน (VALID) — ตรงกับโปรแกรม

### 3) ทำไม J5 ต้องเป็น WARNING
ใช้รากเดียวกัน ($I_{DQ}=2\text{ mA}, V_{GSQ}=-2\text{ V}$) แต่ $V_{DD}=6\text{ V}$:

$$
V_{DSQ}=6-2(2+1)=0\text{ V}
$$

เงื่อนไข saturation ต้องการ $V_{DSQ} \ge V_{GS}-V_P = 2\text{ V}$ แต่ได้ $0\text{ V}$ จึงอยู่นอกบริเวณ saturation และผลจากสมการ Shockley ไม่น่าเชื่อถือ — โปรแกรมจึงรายงาน `STATUS: WARNING` แทนการอ้างว่าเป็น Q-point ที่ถูกต้อง

### 4) Step 5 — เปลี่ยน IDSS แล้วกราฟเปลี่ยนจริง

รัน transfer-only ด้วย `IDSS = 8 mA, VP = -4 V` (ค่าเริ่มต้น) แล้วเปลี่ยนเป็น `IDSS = 4 mA` โดยคง `VP = -4 V` และช่วง `[-4, 0] V` (9 จุด) เท่าเดิม:

| VGS (V) | ID (mA) เมื่อ IDSS = 8 mA | ID (mA) เมื่อ IDSS = 4 mA |
|---|---|---|
| -4.0 | 0.000 | 0.000 |
| -3.0 | 0.500 | 0.250 |
| -2.0 | 2.000 | 1.000 |
| -1.0 | 4.500 | 2.250 |
| 0.0 | 8.000 | 4.000 |

- `IDSS = 8 mA` → กราฟ `outputs/transfer_curve.png` (จุด `VGS=0` ให้ `ID=8.000 mA`)
- `IDSS = 4 mA` → กราฟ `outputs/transfer_curve_idss4.png` (จุด `VGS=0` ให้ `ID=4.000 mA`; ค่า ID ทุกจุดเป็นครึ่งหนึ่งของกราฟเดิมตามสมการ Shockley — กราฟเปลี่ยนจริง)

ผลรันจริง (IDSS = 4 mA):

```text
 VGS (V) |  ID (mA)
---------------------
  -4.000 |    0.000
  -3.500 |    0.062
  -3.000 |    0.250
  -2.500 |    0.562
  -2.000 |    1.000
  -1.500 |    1.562
  -1.000 |    2.250
  -0.500 |    3.062
   0.000 |    4.000
Plot saved: outputs/transfer_curve_idss4.png
```

## คำสั่งที่ใช้ตรวจจริง

```powershell
# Transfer-only (Step 5) — IDSS = 8 mA และเปลี่ยนเป็น 4 mA
python transfer.py --idss 8 --vp -4 --vgs-min -4 --vgs-max 0 --steps 9 --out outputs/transfer_curve.png
python transfer.py --idss 4 --vp -4 --vgs-min -4 --vgs-max 0 --steps 9 --out outputs/transfer_curve_idss4.png

# ตาราง Transfer + กราฟ (CLI รวม self-bias)
python -m src.cli --idss 8 --vp -4 --vgs-min -4 --vgs-max 0 --steps 9 --plot --out outputs/transfer_curve.png

# J4: Self-bias ปกติ
python -m src.cli --idss 8 --vp -4 --vdd 15 --rd 2 --rs 1

# J5: Warning (VDS < VGS-VP)
python -m src.cli --idss 8 --vp -4 --vdd 6 --rd 2 --rs 1

# J6: input ผิด (ควร exit code 2)
python -m src.cli --idss 8 --vp 4 --vdd 15 --rd 2 --rs 1

# ตรวจอิสระทุกเคสเทียบสมการ
python verify.py

# Desktop app (tkinter)
python app.py

# Web app (Python stdlib http.server + matplotlib; เปิด http://127.0.0.1:5000/)
python webapp.py

# Static web app (HTML/CSS/JS) — เปิด index.html ตรงๆ หรือ
python -m http.server 8000     # แล้วเปิด http://127.0.0.1:8000/
```

## Static Web App (JavaScript) — ผลตรวจเทียบกับฝั่ง Python

รันในเบราว์เซอร์จริง (Chrome/Edge เปิด `index.html` ทั้งผ่าน `http://` และ `file://`) เทียบค่าและข้อความกับ `src/web_app.py`:

| กรณี | ผลใน Static Web App | ตรงกับฝั่ง Python |
|---|---|---|
| J4 ค่าเริ่มต้น `8 mA, −4 V, 15 V, 2 kΩ, 1 kΩ` | `IDQ = 2.000 mA`, `VGSQ = -2.000 V`, `VDSQ = 9.000 V`, `STATUS: VALID` | ตรง |
| J5 `VDD = 6 V` | `IDQ = 2.000 mA`, `VDSQ = 0.000 V`, `STATUS: WARNING` + ข้อความ `Q-point is outside saturation: VDSQ = 0.000 V < VGS - VP = 2.000 V...` | ตรง |
| J6 `VP = 4` | แบนเนอร์แดง `VP must be < 0 (N-channel JFET)`, ผลเป็น `—`, ไม่มีกราฟ | ตรง |
| สลับหน่วยเป็น `A / Ω / V` (คลิกจริง) | `IDSS = 0.008`, `RD = 2000`, `RS = 1000`, `IDQ = 0.002000 A`, แกน `ID (A)`, `STATUS: VALID`; คลิกกลับได้ `8 / 2 / 1` และ `2.000 mA` | ตรง |
| `VGS min = ""` | เริ่มที่ `VP = -4 V` (5 จุด) | ตรง |
| `VGS min = -6, VGS max = 2` | clamp เป็น `[-4, 0]` + `NOTE: VGS range clamped to [-4, 0] V (valid range is [VP, 0])` | ตรง |
| ช่วงไม่ทับ `[VP, 0]` (`1..2`, `0..-4`) | error `VGS range [...] has no overlap with [VP, 0] = [-4, 0]` | ตรง |
| `Steps` ผิด (`1.5`, `0`, `abc`, `3000`) | `Steps must be an integer...`, `Steps must be >= 1`, `Steps must be <= 2001` | ตรง |
| ค่าไม่ใช่ตัวเลข/ไม่ finite (`abc`, `nan`, `Infinity`, `1e999`, ช่องว่าง) | `... must be a number`, `... must be a finite number`, `... is required` | ตรง |
| `RS = 0`, `RD = -1` | `RS = 0` → `IDQ = 8 mA, VDSQ = -1 V, WARNING`; `RD = -1` → `RD must be >= 0` | ตรง |
| `Steps = 1`, `VGS ∈ [-3, -1]` | เส้นโค้ง 1 จุด → `VALID`, `IDQ = 2.000 mA` | ตรง |
| เปิดผ่าน `file://` (ไม่ใช้ server) | หน้าเว็บ/กราฟ/การคำนวณทำงานครบ | — |

## ผลลัพธ์ที่บันทึกไว้

- กราฟ Transfer (IDSS = 8 mA): `outputs/transfer_curve.png` (แกน `VGS (V)` และ `ID (mA)`)
- กราฟ Transfer (IDSS = 4 mA — หลักฐานการเปลี่ยน IDSS ใน Step 5): `outputs/transfer_curve_idss4.png`
- หน้าจอ Desktop App: `docs/app_screenshot.png`
- หน้าจอ Web App (Python server): `docs/webapp_screenshot.png` (J4: `IDQ = 2.000 mA`, `VGSQ = -2.000 V`, `VDSQ = 9.000 V`, `STATUS: VALID`)
- หน้าจอ Static Web App (HTML/JS, พร้อมขึ้น GitHub Pages): `docs/webapp_static_screenshot.png` (J4, กราฟ SVG, 1440×1000)
- โค้ดหลัก: `src/units.py`, `src/jfet_model.py`, `src/self_bias.py`, `src/plot.py`, `src/cli.py`, `transfer.py`, `src/app_core.py`, `src/gui.py`, `app.py`, `src/web_app.py`, `webapp.py`, `web/templates/index.html`, `index.html`, `web/static/style.css`, `web/static/app.js`, `.github/workflows/pages.yml`, `verify.py`
- เทสต์: `tests/test_units.py`, `tests/test_jfet_model.py`, `tests/test_self_bias.py`, `tests/test_cli.py`, `tests/test_transfer_script.py`, `tests/test_app_core.py`, `tests/test_web_app.py`, `tests/test_static_web.py` (รวม 62 tests ผ่าน)
