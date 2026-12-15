# JFET Analyzer (N-channel, Shockley)

เครื่องมือ CLI ภาษา Python สำหรับวิเคราะห์ N-channel JFET ตามแบบจำลอง Shockley:
- สร้างตาราง/กราฟ Transfer Characteristic ($I_D$ vs $V_{GS}$)
- คำนวณจุดทำงาน DC Self-Bias ($I_{DQ}, V_{GSQ}, V_{DSQ}$)
- ตรวจเงื่อนไข Saturation และแจ้ง `WARNING` เมื่อแบบจำลองไม่ครอบคลุม

โปรเจกต์นี้เริ่มจากขอบเขต Lab 5 (N-JFET) — ไม่รวม AC small-signal, MOSFET หรือ SPICE
ต่อมามีการเพิ่มหน้าแอปตามคำขอ:
- **Static Web App (HTML + CSS + JavaScript)** — เปิดได้ทันทีไม่ต้องรันเซิร์ฟเวอร์ และพร้อม deploy บน GitHub Pages — ดูหัวข้อ [Static Web App](#static-web-app--html--css--javascript)
- **Web App (Python stdlib + matplotlib)** — ดูหัวข้อ [Web App](#web-app--python-stdlib--matplotlib)
- **Desktop App (tkinter + matplotlib)** — ดูหัวข้อ [Desktop App (GUI)](#desktop-app-gui--tkinter--matplotlib)

## ข้อกำหนด

- Python 3.10+ (ทดสอบด้วย Python 3.12.10)
- `matplotlib` (สำหรับพล็อตกราฟของ CLI / Desktop / Python Web App)
- **Static Web App** ใช้แค่เว็บเบราว์เซอร์ — ไม่ต้องใช้ Python, Flask หรือติดตั้งอะไรเพิ่ม และไม่ต้องต่ออินเทอร์เน็ต
- Web App (Python server) ใช้เฉพาะ Standard Library (`http.server`) — **ไม่ต้องติดตั้ง Flask หรือเว็บเฟรมเวิร์กเพิ่ม**

ติดตั้ง dependency:

```powershell
python -m pip install -r requirements.txt
```

## โครงสร้างโปรเจกต์

```text
jfet-analyzer/
  index.html        # Static Web App entry page (เปิดได้ทันที / GitHub Pages)
  app.py            # Desktop app launcher (tkinter)
  webapp.py         # Web app launcher (stdlib http.server + matplotlib)
  transfer.py       # Transfer-only script (Step 5)
  verify.py         # Independent equation check (13 checks)
  .github/workflows/
    pages.yml       # Deploy Static Web App to GitHub Pages (main)
  docs/
    ideas.md
    design.md
    validation.md
    app_screenshot.png
    webapp_screenshot.png
    webapp_static_screenshot.png
    superpowers/plans/2026-12-15-jfet-analyzer.md
  web/
    templates/index.html   # Python Web App page template
    static/style.css       # Shared styling (Python + Static Web App)
    static/app.js          # Static Web App logic (JS: solver, SVG chart, UI)
  src/
    units.py        # แปลงหน่วย + ตรวจค่าพารามิเตอร์
    jfet_model.py   # สมการ Shockley และ sampling กราฟ
    self_bias.py    # solver (หาราก Q-point) + checker (saturation)
    plot.py         # พล็อตกราฟ ID-VGS (PNG)
    cli.py          # CLI entrypoint
    app_core.py     # วิเคราะห์ inputs (ใช้ร่วมกันโดย GUI/Web)
    gui.py          # Desktop app (tkinter)
    web_app.py      # Web app (http.server + matplotlib Agg)
  tests/
    test_units.py
    test_jfet_model.py
    test_self_bias.py
    test_cli.py
    test_app_core.py
    test_web_app.py
    test_static_web.py
    test_transfer_script.py
  outputs/
    transfer_curve.png
    transfer_curve_idss4.png
  requirements.txt
  README.md
```

## Static Web App — HTML + CSS + JavaScript

เว็บแอปแบบ static ล้วนที่คำนวณทุกอย่างในเบราว์เซอร์ (ไม่ต้องรัน Python, ไม่มี backend) — เปิดไฟล์ `index.html` ได้ทันที หรือนำขึ้นเว็บจริงบน GitHub Pages ก็ได้ หน้าตาและผลลัพธ์เหมือน Web App ตัว Python ทุกอย่าง (กราฟวาดเป็น SVG ในหน้าเว็บ):

วิธีเปิดดูในเครื่อง:

```powershell
cd C:\Users\CCS\Documents\GitHub\jfet-analyzer
# วิธีที่ 1: ดับเบิลคลิก index.html หรือเปิดไฟล์ตรง ๆ
start index.html

# วิธีที่ 2: เสิร์ฟผ่าน static server (ไม่ต้องใช้ Flask)
python -m http.server 8000
# แล้วเปิด http://127.0.0.1:8000/
```

สิ่งที่ Static Web App ทำได้ (เหมือนตัว Python ทุกข้อ):
- **Input Parameters:** `IDSS`, `VP`, `VGS min`, `VGS max`, `Steps`, `VDD`, `RD`, `RS` + สลับหน่วย `mA / kΩ / V` ↔ `A / Ω / V` โดยแปลงค่าที่กรอกอัตโนมัติ (`8 → 0.008 A`, `2 kΩ → 2000 Ω`, `1 kΩ → 1000 Ω`)
- **Transfer Characteristic:** กราฟ SVG วาดใหม่ทันที (ไม่ต้องโหลดรูป) แกน `VGS (V)` / `ID (mA)` หรือ `ID (A)` + จุด Q-point สีส้ม + กล่องสมการ
- **DC Self-Bias Q-Point:** `IDQ`, `VGSQ`, `VDSQ`, badge `VALID` / `WARNING` + วงจร Self-Bias (SVG) ที่อัปเดตค่าตามที่กรอก
- **แบนเนอร์สถานะสีเขียว/เหลือง, Calculation details, Input ผิดขึ้นแบนเนอร์แดง** — ข้อความและสูตรตรงกับ `src/web_app.py`
- สูตร/อัลกอริทึมใน `web/static/app.js`: Shockley transfer, self-bias bisection solver, saturation check (`VDSQ ≥ VGSQ − VP`) และการ validate อินพุตชุดเดียวกับฝั่ง Python

ไฟล์ที่เกี่ยวข้อง: `index.html`, `web/static/app.js`, `web/static/style.css` — เทสต์โครงสร้างที่ `tests/test_static_web.py`

### ขึ้นเว็บจริงด้วย GitHub Pages

มี workflow `.github/workflows/pages.yml` เตรียมไว้แล้ว — เปิดใช้ครั้งเดียวใน GitHub:
1. ไปที่ repo → **Settings** → **Pages** → **Build and deployment**
2. เลือก **Source: GitHub Actions** (ไม่ต้องเลือก branch)
3. รอ workflow "Deploy static JFET web app to GitHub Pages" ทำงานหลัง push → เปิดเว็บที่
   `https://thiphysinghkvtiyaphrn-hub.github.io/jfet-analyzer/`

หรือทางเลือกที่ไม่ง้อ workflow: **Settings → Pages → Source: Deploy from a branch → main → / (root)** ก็เปิดเว็บได้ทันทีเช่นกัน (เพราะ `index.html` อยู่ที่ root ของ repo)

![JFET Analyzer static web app](docs/webapp_static_screenshot.png)

## Web App — Python stdlib + matplotlib

หน้าเว็บแอปสำหรับกรอกค่า ดูกราฟ Transfer Characteristic และผล Q-point ในหน้าเดียว (ใช้สำหรับสาธิต/แคปส่งงาน) — ดีไซน์เดียวกับ Lab 03 BJT DC Bias Web App แต่ไม่ต้องใช้ Flask:

```powershell
cd C:\Users\CCS\Documents\GitHub\jfet-analyzer
python webapp.py
```

เปิดเบราว์เซอร์อัตโนมัติที่ `http://127.0.0.1:5000/` (หยุดด้วย `Ctrl+C`) หรือกำหนดเอง:

```powershell
python webapp.py --port 8080 --no-browser
```

สิ่งที่หน้าเว็บทำ:
- **Input Parameters (ซ้าย):** ช่อง `IDSS`, `VP`, `VGS min`, `VGS max`, `Steps`, `VDD`, `RD`, `RS` + แท็บหน่วย `mA / kΩ / V` หรือ `A / Ω / V`
  - **สลับหน่วยได้ทันที:** คลิกแท็บอีกหน่วย ระบบจะแปลงค่าที่กรอกอยู่ให้อัตโนมัติ (เช่น `8 mA → 0.008 A`, `2 kΩ → 2000 Ω`, `1 kΩ → 1000 Ω`) แล้วคำนวณใหม่ทันที — แกนกราฟเปลี่ยนเป็น `ID (A)` และผลลัพธ์เป็น `0.002000 A`; คลิกกลับก็แปลงกลับเป็น `8 mA / 2 kΩ / 1 kΩ`
- **Transfer Characteristic (กลาง):** กราฟ PNG จาก matplotlib (Agg) ฝังในหน้า พร้อมแกน `VGS (V)` / `ID (mA)` (หรือ `ID (A)` ในโหมด SI) และจุด Q-point สีส้ม + แสดงสมการ Shockley/self-bias/saturation
- **DC Self-Bias Q-Point (ขวา):** `IDQ`, `VGSQ`, `VDSQ`, `STATUS` (badge เขียว `VALID` / เหลือง `WARNING`) + วงจร Self-Bias (SVG) ที่แสดงค่าที่กรอก
- **แบนเนอร์สถานะ:** `STATUS: VALID — Saturation OK` (เขียว) หรือ `STATUS: WARNING — Outside saturation` (เหลือง) พร้อมเงื่อนไข `VDSQ ≥ VGSQ − VP`
- **Calculation details:** กดเปิดดูการแทนค่า/ตรวจ saturation และตารางจุด Transfer ทั้งหมด
- **Input ผิด** (เช่น `VP = 4`, `IDSS = abc`, ช่วง VGS ไม่ทับ `[VP, 0]`): แบนเนอร์แดง `Invalid input` บอกสาเหตุทุกข้อ, คงค่าที่กรอกไว้, ไม่มีกราฟ/ผลลัพธ์

ทดสอบอัตโนมัติของ Web App: `tests/test_web_app.py` (ทดสอบทั้ง logic, การ render หน้า และ HTTP server จริง)

ไฟล์ที่เกี่ยวข้อง: `webapp.py` (launcher), `src/web_app.py` (HTTP handler + render + plot PNG), `web/templates/index.html`, `web/static/style.css` — เรียกใช้ `src/app_core.py` และโมดูลหลักเดิมทั้งหมด ไม่มีการแก้ physics

![JFET Analyzer web app](docs/webapp_screenshot.png)

### VGS min / VGS max คืออะไร?

`VGS min` และ `VGS max` คือ **ขอบซ้าย–ขวาของแกน VGS ที่จะใช้วาดกราฟ Transfer Characteristic** (คนละช่องกัน):

| ช่อง | ความหมาย | ตัวอย่าง |
|---|---|---|
| `VGS min` | ค่า VGS ต่ำสุด (อยู่ซ้ายสุดของกราฟ, ค่าลบมากกว่า) = จุดเริ่มต้นของเส้นโค้ง | `-4` |
| `VGS max` | ค่า VGS สูงสุด (อยู่ขวาสุดของกราฟ, ใกล้ 0) = จุดสิ้นสุดของเส้นโค้ง | `0` |
| `Steps` | จำนวนจุดข้อมูลที่พล็อตจาก `VGS min` ไป `VGS max` (รวมปลายทั้งสอง) | `9` |

- กรอก **`VGS min` ที่ช่องแรก** และ **`VGS max` ที่ช่องที่สอง** — ค่าเริ่มต้น `VGS min = -4`, `VGS max = 0` วาดกราฟตั้งแต่ `-4 V` ถึง `0 V`
- ต้องมี `VGS min ≤ VGS max` และช่วงต้องทับกับช่วงที่สมการ Shockley ใช้ได้ `[VP, 0]`; ถ้ากรอกสลับกัน (เช่น min = 0, max = -4) จะขึ้น error `no overlap with [VP, 0]`
- ถ้าเว้น `VGS min` ว่างไว้ = เริ่มที่ `VP`; ถ้า `VGS max` เกิน `0` จะถูก clamp เป็น `0` พร้อมข้อความ `NOTE`
- ตัวอย่าง: อยากดูเฉพาะช่วง `-3 V` ถึง `-1 V` → ใส่ `VGS min = -3`, `VGS max = -1`, `Steps = 9` (ได้ 9 จุดจาก -3 ถึง -1 V) — Q-point ยังคำนวณจาก `VDD, RD, RS` เหมือนเดิม
- ค่า `VGS min/max` เป็นแรงดัน หน่วยเป็น **V** เสมอ ทั้งโหมด `mA / kΩ / V` และ `A / Ω / V` (โหมด SI เปลี่ยนเฉพาะ `IDSS` เป็น A และ `RD, RS` เป็น Ω)

## Desktop App (GUI) — tkinter + matplotlib

เปิดแอปหน้าต่างสำหรับกรอกค่าและดูกราฟ/ผล Q-point ได้ทันที (ไม่ใช้เว็บ; ใช้ `tkinter` ที่มากับ Python ไม่ต้องติดตั้งเพิ่ม):

```powershell
cd C:\Users\CCS\Documents\GitHub\jfet-analyzer
python app.py
```

สิ่งที่แอปทำ:
- ช่องกรอก: `IDSS`, `VP (V)`, `VGS min`, `VGS max`, `Steps`, `VDD (V)`, `RD`, `RS` + เลือกหน่วย `mA / kΩ / V` หรือ `A / Ω / V` (เปลี่ยนหน่วยแล้วค่า `IDSS`, `RD`, `RS` ถูกแปลงอัตโนมัติและวิเคราะห์ใหม่ทันที)
- ปุ่ม **Analyze & Plot** → วาดกราฟ `ID (mA)` vs `VGS (V)` (หรือ `ID (A)` เมื่อเลือก SI) พร้อมจุด Q-point บนแกนเดียวกัน
- แสดง `IDQ`, `VGSQ`, `VDSQ`, `STATUS: VALID` (เขียว) หรือ `STATUS: WARNING` (แดง) + ข้อความอธิบาย
- ปุ่ม **Save PNG…** บันทึกกราฟ และ **Reset** กลับค่าเริ่มต้น (J4: 8 mA, −4 V, 15 V, 2 kΩ, 1 kΩ)
- ค่าผิด (เช่น `VP >= 0`, `IDSS <= 0`, ช่วง VGS ไม่ทับ `[VP, 0]`) → กล่อง Error ไม่คำนวณต่อ

ไฟล์ที่เกี่ยวข้อง: `app.py` (launcher), `src/gui.py` (หน้าต่าง tkinter), `src/app_core.py` (ฟังก์ชันวิเคราะห์ที่ไม่ผูกกับ GUI), `tests/test_app_core.py`

![JFET Analyzer desktop app](docs/app_screenshot.png)

## วิธีรัน

รันจากโฟลเดอร์โปรเจกต์ (`jfet-analyzer/`):

### 1) Transfer curve (ค่าเริ่มต้น J1–J3)

```powershell
python -m src.cli --idss 8 --vp -4 --vgs-min -4 --vgs-max 0 --steps 9 --plot --out outputs/transfer_curve.png
```

หรือรันเฉพาะ transfer part ด้วยสคริปต์เล็ก ๆ `transfer.py` (ไม่แตะ self-bias):

```powershell
python transfer.py --idss 8 --vp -4 --vgs-min -4 --vgs-max 0 --steps 9 --out outputs/transfer_curve.png
```

### 2) Self-bias ปกติ (J4 — VALID)

```powershell
python -m src.cli --idss 8 --vp -4 --vdd 15 --rd 2 --rs 1
```

ผลที่คาดหวัง:

```text
IDQ = 2.000 mA
VGSQ = -2.000 V
VDSQ = 9.000 V
STATUS: VALID
```

### 3) Self-bias นอก Saturation (J5 — WARNING)

```powershell
python -m src.cli --idss 8 --vp -4 --vdd 6 --rd 2 --rs 1
```

ผลที่คาดหวัง:

```text
VDSQ = 0.000 V
STATUS: WARNING
WARNING: Q-point is outside saturation: VDSQ = 0.000 V < VGS - VP = 2.000 V. ...
```

### 4) เลือกระบบหน่วย SI

```powershell
python -m src.cli --units si --idss 0.008 --vp -4 --vdd 15 --rd 2000 --rs 1000
```

(`--units si` รับ $I_{DSS}$ เป็น A และ $R_D,R_S$ เป็น $\Omega$ แล้วแปลงภายในเป็น mA/kΩ/V)

## DC Self-Bias — ขั้นตอนการทำงาน (Step by Step)

วงจร self-bias: ขาเกตต่อกราวด์ผ่าน $R_G$ และกระแสเกต $I_G \approx 0$ ดังนั้นแรงดันตกคร่อม $R_G$ เป็น 0 V และได้

$$V_{GS} = -I_D R_S$$

ขั้นตอนในโปรแกรม (`src/self_bias.py` + `src/cli.py`):

1. **รับค่าและตรวจสอบ** — `VDD` (V), `RD` (kΩ), `RS` (kΩ), `IDSS` (mA), `VP` (V, ต้อง `< 0`); ถ้า `IDSS <= 0`, `VP >= 0`, `RD < 0` หรือ `RS < 0` → `ERROR` ทาง stderr + exit code 2
2. **แทนวงจรลงในสมการ Shockley** — $I_D = I_{DSS}\left(1-\frac{V_{GS}}{V_P}\right)^2$ และ $V_{GS} = -I_D R_S$ ทำให้ได้สมการกำลังสองในตัวแปร $I_D$
3. **หารากทางฟิสิกส์** — มองหา $I_D \in [0, \min(I_{DSS}, |V_P|/R_S)]$ ที่ทำให้ $g(I_D) = I_{DSS}\left(1-\frac{-I_D R_S}{V_P}\right)^2 - I_D = 0$ ด้วย bisection; ช่วงนี้สมนัยกับ $V_P \le V_{GS} \le 0$ จึงตัดรากที่อยู่นอกช่วงทิ้งอัตโนมัติ (เช่น J4 มีสองราก 8 mA และ 2 mA → เลือก 2 mA)
4. **คำนวณจุดทำงาน** — $I_{DQ}$ (mA), $V_{GSQ} = -I_{DQ}R_S$ (V), $V_{DSQ} = V_{DD} - I_{DQ}(R_D + R_S)$ (V)
5. **ตรวจ Saturation** — ต้องได้ $V_{DSQ} \ge V_{GSQ} - V_P$; ถ้าผ่าน → `STATUS: VALID`; ถ้าไม่ผ่าน → `STATUS: WARNING` พร้อมข้อความบอกค่า $V_{DSQ}$ เทียบค่า $V_{GS} - V_P$ (ไม่รายงานเป็น Q-point ที่เชื่อถือได้)

ตัวอย่างการแทนค่า (J4: $V_{DD}=15\text{ V}, R_D=2\text{ k}\Omega, R_S=1\text{ k}\Omega, I_{DSS}=8\text{ mA}, V_P=-4\text{ V}$):

- $V_{GS} = -I_D(1) = -I_D$
- $I_D = 8(1 - (-I_D)/(-4))^2 = 8(1 - I_D/4)^2 \Rightarrow I_D^2 - 10I_D + 16 = 0 \Rightarrow I_D = 8 \text{ หรือ } 2\text{ mA}$
- $I_D = 8\text{ mA} \Rightarrow V_{GS} = -8\text{ V}$ (อยู่นอกช่วง $[-4,0]$ → ตัดทิ้ง), $I_D = 2\text{ mA} \Rightarrow V_{GS} = -2\text{ V}$ ✓
- $V_{DSQ} = 15 - 2(2+1) = 9\text{ V}$; ตรวจ $9 \ge (-2)-(-4) = 2$ → `VALID`

กรณี J5 เปลี่ยนเป็น $V_{DD}=6\text{ V}$: $V_{DSQ} = 6 - 6 = 0\text{ V} < 2\text{ V}$ → `WARNING`

### หน่วย (สรุป)

- ภายในใช้ **mA / kΩ / V** → $I_D(\text{mA}) \times R(\text{k}\Omega) = V(\text{V})$ ไม่ต้องแปลงเพิ่ม
- `--units ma` (ค่าเริ่มต้น): `IDSS` = mA, `RD`/`RS` = kΩ, `VDD`/`VP` = V
- `--units si`: `IDSS` = A, `RD`/`RS` = Ω (โปรแกรมแปลงเป็น mA/kΩ ตอนรับ และแปลงกลับตอนแสดงผล/กราฟ)

### คำสั่งรันที่แน่นอน (Self-Bias)

```powershell
cd C:\Users\CCS\Documents\GitHub\jfet-analyzer
python -m src.cli --idss 8 --vp -4 --vdd 15 --rd 2 --rs 1    # J4 → STATUS: VALID
python -m src.cli --idss 8 --vp -4 --vdd 6  --rd 2 --rs 1    # J5 → STATUS: WARNING
```

(ถ้าเครื่องนี้ยังไม่รู้จักคำสั่ง `python` ให้ใช้ `& "C:\Users\CCS\AppData\Local\Programs\Python\Python312\python.exe" -m src.cli ...` แทน)

## ตัวเลือก CLI

| Flag | ความหมาย | ค่าเริ่มต้น |
|---|---|---|
| `--idss` | $I_{DSS}$ (mA หรือ A ตาม `--units`) | `8` |
| `--vp` | $V_P$ (V), ต้อง `< 0` | `-4` |
| `--vgs-min` / `--vgs-max` | ช่วง $V_{GS}$ สำหรับกราฟ (V) | `VP` ถึง `0` |
| `--steps` | จำนวนจุดกราฟ (รวมปลายทาง) | `9` |
| `--vdd` | $V_{DD}$ (V) | `15` |
| `--rd` / `--rs` | $R_D, R_S$ (kΩ หรือ Ω ตาม `--units`) | `2`, `1` |
| `--units` | `ma` (mA,kΩ,V) หรือ `si` (A,Ω,V) | `ma` |
| `--plot` | บันทึกกราฟ PNG | off |
| `--out` | path ไฟล์กราฟ | `outputs/transfer_curve.png` |

## กฎหน่วยและข้อจำกัดแบบจำลอง

- หน่วยภายในของโปรแกรมคือ **mA / kΩ / V** (คูณกันได้ตรงหน่วย เช่น $I$(mA) × $R$(kΩ) = $V$(V))
- N-channel JFET เท่านั้น: ต้องมี $V_P < 0$, $I_{DSS} > 0$, $R_D \ge 0$, $R_S \ge 0$
- ช่วงที่สมการ Shockley ใช้ได้: $V_P \le V_{GS} \le 0$
  - $V_{GS} <= V_P$ (cutoff): $I_D = 0$
  - $V_{GS} > 0$: ปฏิเสธ (นอกขอบเขต Lab 5)
- ช่วงกราฟจะถูก clamp ให้อยู่ใน $[V_P, 0]$ พร้อมแจ้งถ้าผู้ใช้ระบุเกิน
- Self-bias solver เลือกเฉพาะรากที่อยู่ในช่วงทางฟิสิกส์ $V_P \le V_{GSQ} \le 0$
- ตรวจ Saturation: $V_{DSQ} \ge V_{GSQ} - V_P$; ถ้าไม่ผ่านจะแสดง `WARNING` (ไม่อ้างว่าเป็น Q-point ที่เชื่อถือได้)

## การทดสอบ

```powershell
python -m unittest discover -s tests -v
```

ตรวจผลที่โปรแกรมคำนวณเทียบกับสมการโดยตรง (ทุกเคส J1–J6 + หน่วย SI) ด้วยสคริปต์ `verify.py`:

```powershell
python verify.py
```

ผลที่คาดหวัง: `Total: 13 checks | PASS: 13 | FAIL: 0` → `RESULT: ALL CHECKS PASSED` (exit code 0) — สคริปต์คำนวณค่าคาดหวังเองจากสมการ Shockley และสูตรกำลังสองปิด (ไม่ใช้ solver/bisection เดียวกับโปรแกรม) แล้วเทียบกับผลจริงรวมถึงเรียก CLI จริง

ดูหลักฐานการตรวจและการแทนค่าด้วยมือใน [`docs/validation.md`](docs/validation.md)

## คำถามทบทวนก่อนส่ง (Self-review)

1. **อะไรที่คิดเองก่อนใช้ AI?** — แนวคิดและขอบเขตใน `docs/ideas.md` หัวข้อ Before AI (ผู้ใช้, ปัญหา, Inputs/Outputs, ข้อจำกัดวงจร) และ My Scope; AI ช่วย review และสร้างโค้ดตาม Design ที่อนุมัติแล้ว
2. **ฟังก์ชัน Python ใดรับพารามิเตอร์ JFET และคืนอะไร?** — `transfer_current(idss, vp, vgs) -> ID (mA)`; `transfer_curve(idss, vp, vgs_min, vgs_max, steps) -> [(VGS, ID), ...]`; `solve_q_point(vdd, rd, rs, idss, vp) -> (IDQ, VGSQ)`; `check_operating_region(...) -> {"vdsq", "status", "message"}`
3. **ทำไมใช้สมการ Shockley ไม่ได้ในทุกสภาวะ?** — ใช้ได้เฉพาะช่วง `VP <= VGS <= 0` และเมื่อ `VDS >= VGS - VP` (Saturation); ถ้า `VDS` ต่ำกว่านั้นเป็น Ohmic, ถ้า `VGS > 0` เป็น forward gate bias → นอกขอบเขต (J5 ได้ WARNING, J6 ถูก reject)
4. **รู้ได้อย่างไรว่าคำตอบ Self-Bias เป็น Physical Root?** — แทน `VGS = -ID*RS` ใน Shockley แล้วแก้สมการ; รากต้องให้ `VP <= VGS <= 0` เช่น J4 มีราก 8 mA (`VGS=-8 V` นอกช่วง → ตัด) และ 2 mA (`VGS=-2 V` อยู่ในช่วง → เลือก)
5. **Acceptance Criteria ข้อไหนตรวจได้จากหลักฐานใด?** — AC-01/02/03 → `tests/test_jfet_model.py` + ตาราง J1–J3 ใน `docs/validation.md`; AC-04 → `tests/test_self_bias.py`, `tests/test_cli.py` + J4; AC-05 → J5 (`STATUS: WARNING`) + J6 (input ผิด); สรุปอิสระใน `verify.py` (13/13 PASS)
