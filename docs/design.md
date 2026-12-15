# JFET Analyzer — Design

## Problem Statement

โปรแกรมนี้มีไว้สำหรับนักศึกษาวิศวกรรมไฟฟ้าชั้นปีที่ 2 ที่ต้องการวิเคราะห์ N-channel JFET ด้าน Transfer Characteristic และ DC Self-Bias โดยแก้ปัญหาการแทนค่าสมการซ้ำ ๆ การเลือกรากสมการผิดช่วง และความผิดพลาดจากหน่วยที่ไม่ตรงกัน ประโยชน์ที่ได้คือช่วยคำนวณเส้นโค้งและจุดทำงาน Q-point ได้อย่างรวดเร็ว พร้อมตรวจสอบเงื่อนไขทางฟิสิกส์และแจ้งเตือนเมื่อแบบจำลองไม่ครอบคลุม

## Functional Requirements

- **FR-01:** รับค่า $I_{DSS}$ และ $V_P$ (โดย $V_P < 0$) พร้อมช่วงแรงดัน $V_{GS}$ → คำนวณกระแส $I_D$ ตามสมการ Shockley ในช่วง $V_P \le V_{GS} \le 0$ (กำหนดกระแสเป็น $0$ เมื่อ $V_{GS} \le V_P$) และสร้างชุดข้อมูลพร้อมกราฟ $I_D$ เทียบกับ $V_{GS}$
- **FR-02 (solver):** รับค่าพารามิเตอร์วงจร Self-Bias ได้แก่ $V_{DD}, R_D, R_S, I_{DSS}, V_P$ → แก้สมการร่วมกับ $V_{GS} = -I_D R_S$ **เลือกเฉพาะรากที่อยู่ในช่วงทางฟิสิกส์ $V_P \le V_{GS} \le 0$** แล้วคืนค่า $I_{DQ}$ (mA) และ $V_{GSQ}$ (V)
- **FR-03 (checker):** รับ $I_{DQ}$ (mA), $V_{GSQ}$ (V), $V_{DD}$ (V), $R_D$ (kΩ), $R_S$ (kΩ) และ $V_P$ (V) → คำนวณ $V_{DSQ} = V_{DD} - I_{DQ}(R_D + R_S)$ พร้อมตรวจเงื่อนไข Saturation ($V_{DS} \ge V_{GS} - V_P$) และแสดงสถานะ Valid / Warning **โดยไม่คำนวณรากซ้ำ**

> **เหตุผลที่แยก FR-02/FR-03 (นักศึกษาเลือกแบบ A):** แยก *solve* กับ *verify* ให้ชัด → ฟังก์ชันเล็ก ทดสอบแยกได้ และใช้ตรวจ J4 (ปกติ) กับ J5 (Warning) จากรากเดียวกันได้โดยไม่ต้องรัน solver ใหม่
>
> *หมายเหตุการแก้ของ AI:* ผู้แนะนำเสนอให้ FR-03 รับเฉพาะ `IDQ, VGSQ, VDD, RD, RS` แต่การตรวจ $V_{DS} \ge V_{GS} - V_P$ **ต้องใช้ $V_P$ ด้วย** จึงเพิ่ม $V_P$ เข้า Input ของ FR-03 (แก้ไขเล็กน้อยจากคำแนะนำเดิมในแชท)

## Non-functional Requirements

- **NFR-01:** ทุกค่า Input และ Output ต้องระบุหน่วยชัดเจนและใช้ระบบหน่วยเดียวกันตลอดทั้งโปรแกรม (เช่น $\text{mA}$, $\text{k}\Omega$, $\text{V}$ หรือแปลงหน่วยก่อนคำนวณ) โดยไม่นำค่าต่างหน่วยมาคูณกันตรง ๆ
- **NFR-02:** เมื่อพบ Input ไม่ถูกต้องหรืออยู่นอกขอบเขตแบบจำลอง โปรแกรมต้องปฏิเสธหรือแสดงข้อความเตือนที่ชัดเจน ไม่แสดงผลลัพธ์เป็นค่าที่เชื่อถือได้

## Acceptance Criteria

| Case | Input | Expected Behavior |
|---|---|---|
| AC-01 ($V_{GS}=0\text{ V}$) | $I_{DSS}=8\text{ mA}, V_P=-4\text{ V}, V_{GS}=0\text{ V}$ | ได้กระแส $I_D = 8.0\text{ mA}$ |
| AC-02 ($V_{GS}=V_P$) | $I_{DSS}=8\text{ mA}, V_P=-4\text{ V}, V_{GS}=-4\text{ V}$ | ได้กระแส $I_D = 0.0\text{ mA}$ (Cutoff) |
| AC-03 (กลางช่วง) | $I_{DSS}=8\text{ mA}, V_P=-4\text{ V}, V_{GS}=-2\text{ V}$ | คำนวณ $I_D$ ตามสมการ Shockley ได้ **$I_D = 2.0\text{ mA}$** และอยู่ในช่วง $V_P \le V_{GS} \le 0$ |
| AC-04 (Self-Bias ปกติ) | $V_{DD}=15\text{ V}, R_D=2\text{ k}\Omega, R_S=1\text{ k}\Omega, I_{DSS}=8\text{ mA}, V_P=-4\text{ V}$ | ได้ราก $V_{GSQ}$ ในช่วง $[-4,0]\text{ V}$ ที่สอดคล้องกับ $V_{GS}=-I_D R_S$ คำนวณ $I_{DQ}, V_{DSQ}$ ได้ และผ่านเงื่อนไข $V_{DS} \ge V_{GS} - V_P$ |
| AC-05 (Warning / นอกขอบเขต) | เปลี่ยนเป็น $V_{DD}=6\text{ V}$ ในวงจร Self-Bias เดิม (หรือกรณี $V_{DS} < V_{GS}-V_P$, $V_{GS}>0$, $V_P \ge 0$) | แสดง Warning หรือ Error message แทนการอ้างผลว่าเป็น Q-point ที่ถูกต้องในบริเวณ Saturation |

## Input / Output Contract

**Inputs และหน่วย (กำหนดให้ใช้ $\text{mA}, \text{k}\Omega, \text{V}$ เป็นหลัก):**

| พารามิเตอร์ | ความหมาย | หน่วย | ข้อจำกัด |
|---|---|---|---|
| IDSS | กระแสเดรนอิ่มตัวที่ $V_{GS}=0$ | mA | ต้อง $>0$ |
| VP | แรงดัน Pinch-off / cutoff ของ N-channel JFET | V | ต้อง $<0$ |
| VGS | แรงดันเกต-ซอร์สหรือช่วงแรงดันสำหรับพล็อตกราฟ | V | — |
| VDD | แรงดันไฟเลี้ยงเดรน | V | — |
| RD | ความต้านทานที่ขา Drain | kΩ | ต้อง $\ge 0$ |
| RS | ความต้านทานที่ขา Source | kΩ | ต้อง $\ge 0$ |
| **`--units`** | **ตัวเลือกระบบหน่วยของ CLI** | `ma` (default) / `si` | ถ้า `si`: แปลง A→mA, Ω→kΩ ตอนรับค่า และแปลงกลับตอนแสดงผล/label กราฟ |

**Outputs และหน่วย:**

- ชุดข้อมูล/กราฟ Transfer Curve แกน $I_D$ (mA) และ $V_{GS}$ (V)
- ผลลัพธ์ Self-Bias: $I_{DQ}$ (mA), $V_{GSQ}$ (V), $V_{DSQ}$ (V), Operating Status และข้อความ Warning

**กฎช่วงข้อมูลกราฟ (นักศึกษาเลือกแบบ A):**

- สร้างชุดข้อมูลเฉพาะช่วง $V_P \le V_{GS} \le 0$ เท่านั้น
- ถ้าผู้ใช้ระบุช่วง $V_{GS}$ เกิน ให้ clamp หรือแจ้ง Error พร้อมบอกช่วงที่ใช้จริง
- กรณี $V_{GS} \le V_P$ (Cutoff, $I_D = 0$) และ $V_{GS} > 0$ (Invalid) ให้รายงานในตารางผล/validation แทนการ plot บนเส้นโค้ง

**กรณีไม่สามารถให้คำตอบได้อย่างน่าเชื่อถือ:**

- พารามิเตอร์ผิดเงื่อนไข เช่น IDSS $\le 0$, VP $\ge 0$, RD $<0$ หรือ RS $<0$ → แจ้ง Error และไม่คำนวณต่อ
- ค่า $V_{GS} > 0$ → แจ้งว่าอยู่นอกขอบเขตของ Lab นี้
- จุดทำงานไม่เข้าเงื่อนไข $V_{DS} \ge V_{GS}-V_P$ หรือไม่พบรากที่อยู่ในช่วง $V_P \le V_{GS} \le 0$ → แสดง Warning ว่าแบบจำลองไม่ครอบคลุมกรณีนี้

## Out-of-Scope

- AC small-signal analysis
- MOSFET
- Web UI / GUI
- SPICE / ngspice

## Architecture / Data Flow

*`diagram-design` skill ไม่พร้อมใน session นี้ (ตรวจแล้วไม่มีในโฟลเดอร์ skills) → ใช้ Mermaid ตามที่ใบงานระบุ ("หรือ Mermaid หาก Skill ยังไม่พร้อม")*

```mermaid
flowchart LR
    A["Input<br/>IDSS, VP, VGS range<br/>VDD, RD, RS<br/>--units ma/si"] --> B{"Validation<br/>units / ranges<br/>VP < 0"}
    B -->|"Invalid"| W["Warning / Error<br/>no result"]
    B -->|"Valid"| T["Transfer Model<br/>ID = IDSS(1 - VGS/VP)^2<br/>VP <= VGS <= 0"]
    B -->|"Valid"| S["Self-Bias Solver<br/>VGS = -ID*RS<br/>physical root -> IDQ, VGSQ, VDSQ"]
    T --> P["Plot<br/>ID (mA) vs VGS (V)"]
    S -->|"VDS >= VGS - VP"| P
    S -->|"VDS < VGS - VP"| W
```

**หน้าที่แต่ละโมดูล:**

| โมดูล | รับ | ส่ง |
|---|---|---|
| Input | `IDSS, VP, VGS range, VDD, RD, RS, --units` | ค่าดิบส่งเข้าตรวจสอบ |
| Validation | ค่าจาก Input | ค่า mA/kΩ/V ที่แปลงแล้ว หรือ Warning/Error |
| Transfer Model | `IDSS, VP, VGS range` | ชุดข้อมูล `(VGS, ID)` ในช่วง `VP <= VGS <= 0` |
| Self-Bias Solver | `VDD, RD, RS, IDSS, VP` | `IDQ, VGSQ, VDSQ` จากรากทางฟิสิกส์ |
| Plot | ชุดข้อมูล Transfer (+ จุด Q) | กราฟ `ID` (mA) เทียบ `VGS` (V) |
| Warning | ผลจาก Validation / Solver | ข้อความเตือนเมื่อ input ผิดหรือแบบจำลองไม่ครอบคลุม |

## Design Decision

Design reviewed and approved by me

เหตุผล: แยก solver กับ checker ทำให้ตรวจ J4 (ปกติ) และ J5 (Warning)
จากรากเดียวกันได้ --units กับหน่วย mA/kΩ ตรงกับค่าที่ใบงานให้ตรวจ

---

## AI Review / ความครบถ้วน (Step 3–4)

**ผ่าน Checklist:** FR 3 ข้อ ✅ · NFR 2 ข้อ ✅ · Acceptance Criteria 5 กรณี ✅ · I/O ครบ 6 ตัวแปร + `--units` ✅ · Out-of-Scope ✅ · Data Flow ครบ Input→Validation→Transfer/Self-Bias→Plot/Warning ✅ (6 กล่อง ตามคำสั่ง ไม่เพิ่มฟีเจอร์)

**ข้อเสนอที่นักศึกษายืนยันและ AI อัปเดตแล้ว:**

1. เพิ่ม `--units ma` (default) / `--units si` ลงใน I/O Contract พร้อมกฎแปลงหน่วย ✅
2. AC-03 ระบุตัวเลขอ้างอิง $I_D = 2.0\text{ mA}$ ✅
3. เพิ่มกฎช่วงกราฟ (แบบ A: เฉพาะ $[V_P,0]$, clamp/error, cutoff/invalid อยู่ในตาราง) ลงใน Output Contract ✅
4. แยก FR-02 (solver) กับ FR-03 (checker) ตามที่นักศึกษาเลือกแบบ A ✅ (เพิ่ม $V_P$ เข้า Input ของ checker เพื่อให้ตรวจ $V_{GS}-V_P$ ได้ — แก้ไขเล็กน้อยจากคำแนะนำเดิมของ AI)

---

## Addendum หลังอนุมัติ Design (สถานะไฟล์จริงหลัง Step 5–8)

ส่วนนี้เพิ่มเพื่อให้ Diagram/โมดูลในเอกสารตรงกับไฟล์ที่ส่งจริง โดยไม่แก้ข้อกำหนดที่อนุมัติไว้ด้านบน:

| โมดูลใน Diagram | ไฟล์จริง | หน้าที่ / ฟังก์ชันหลัก |
|---|---|---|
| Input + Validation | `src/units.py`, `src/cli.py`, `src/app_core.py`, `src/gui.py` | `to_internal`, `to_display`, `validate`; รับค่าและแปลงหน่วย mA/kΩ/V |
| Transfer Model | `src/jfet_model.py` | `transfer_current(idss, vp, vgs) -> ID`, `transfer_curve(idss, vp, vgs_min, vgs_max, steps) -> [(VGS, ID)]` |
| Self-Bias Solver | `src/self_bias.py` | `solve_q_point(vdd, rd, rs, idss, vp) -> (IDQ, VGSQ)` (bisection, รากในช่วง `VP <= VGS <= 0`) |
| Region Check / Warning | `src/self_bias.py` | `check_operating_region(...) -> {"vdsq", "status", "message"}`; `VALID` หรือ `WARNING` |
| Plot | `src/plot.py` | `plot_transfer(curve, out_path, ...)` กราฟ `ID (mA)` vs `VGS (V)` |
| ทางเข้าใช้งาน | `transfer.py` (Transfer only), `src/cli.py` (CLI รวม), `app.py` (Desktop GUI) | `python transfer.py ...`, `python -m src.cli ...`, `python app.py` |
| ตรวจสอบอิสระ | `verify.py` | คำนวณค่าจากสมการใหม่ทั้งหมด (Shockley + สูตรกำลังสองปิด) เทียบกับผลโปรแกรม 13 checks |

**เพิ่มหลังอนุมัติ (ตามคำขอผู้ใช้ภายหลัง):**
- **Desktop App** ด้วย `tkinter` + `matplotlib` (`app.py`, `src/gui.py`, `src/app_core.py`, ภาพหน้าจอ `docs/app_screenshot.png`)
- **Web App** ด้วย Python Standard Library (`http.server`) + `matplotlib` Agg (`webapp.py`, `src/web_app.py`, `web/templates/index.html`, `web/static/style.css`, ภาพหน้าจอ `docs/webapp_screenshot.png`) — ไม่ต้องติดตั้ง Flask; เรียกใช้ `src/app_core.py` และโมดูลหลักเดิมทั้งหมด; มีเทสต์ `tests/test_web_app.py` ครอบคลุมทั้ง logic, การ render และ HTTP server จริง
- **Static Web App** ด้วย HTML + CSS + JavaScript ล้วน (`index.html`, `web/static/app.js`, `web/static/style.css`, ภาพหน้าจอ `docs/webapp_static_screenshot.png`, workflow `.github/workflows/pages.yml`) — เปิด `index.html` ได้ทันทีหรือ deploy บน GitHub Pages; คำนวณ Shockley transfer, self-bias bisection solver และ saturation check ในเบราว์เซอร์ด้วยสูตร/เงื่อนไขเดียวกับ `src/jfet_model.py`, `src/self_bias.py`, `src/web_app.py` (ตรวจความตรงกันด้วยการรันเคส J4/J5/J6 + กรณีขอบเขตเทียบกับฝั่ง Python แล้ว); มีเทสต์โครงสร้างที่ `tests/test_static_web.py`

ทั้งสามส่วนยังไม่รวม AC small-signal / MOSFET / SPICE; บรรทัด Out-of-Scope เดิม ("Web UI / GUI") สะท้อนขอบเขตตอนอนุมัติ Design สำหรับ Lab 5 ก่อนมีการขอเพิ่ม GUI/Web App ภายหลัง
