# Lab 06 — FET Bias & Q-Point Analyzer: Validation Report

วันที่ตรวจสอบ: 2026-12-22  
ขอบเขต: N-channel JFET, d-MOSFET, e-MOSFET × Fixed, Self-Bias, Voltage-Divider, Drain-to-Gate Feedback (EE01–EE09)

## 1. วิธีรันและสิ่งที่ตรวจ

| ส่วน | วิธีรัน | ผลที่ตรวจได้ |
|---|---|---|
| Static Web App | เปิด `index.html` โดยตรง หรือ `python webapp.py` หรือ `python -m http.server 8000` | UI, schematic, กราฟ SVG, Q-point, status, details อัปเดตตาม input |
| Python reference core | `python lab06.py --all` | ตาราง EE01–EE09 |
| Independent verification | `python verify_lab06.py` | `Total: 61 checks \| PASS: 61 \| FAIL: 0` → `RESULT: ALL CHECKS PASSED` |
| Unit tests | `python -m unittest discover -s tests` | `Ran 99 tests ... OK` |

หมายเหตุ: เว็บแอปเป็น static ล้วน ไม่มี `fetch`/`XHR`/backend และโหลดผ่าน `file://` ได้ (ตรวจแล้วใน browser: โหลด `index.html` จาก disk แล้วได้ผล EE02 `IDQ = 2.000 mA`, กราฟ 2 กราฟ, schematic 1 วงจร, ไม่มี console error)

## 2. ตารางอ้างอิง EE01–EE09

ค่าทั้งหมดในหน่วย mA / kΩ / V, K ใน mA/V²; ทุกกรณีสถานะ `VALID`

| Case | Device | Bias | IDQ (mA) | VGSQ (V) | VDSQ (V) | VG (V) | VS (V) | VD (V) | VDS(sat) = VGSQ − VP/VT (V) | Status |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| EE01 | JFET | Fixed | 2.000 | −2.000 | 11.000 | −2.000 | 0.000 | 11.000 | 2.000 | VALID |
| EE02 | JFET | Self-Bias | 2.000 | −2.000 | 9.000 | 0.000 | 2.000 | 11.000 | 2.000 | VALID |
| EE03 | JFET | Voltage-Divider | 4.127 | −1.127 | 6.746 | 3.000 | 4.127 | 10.873 | 2.873 | VALID |
| EE04 | d-MOSFET | Fixed | 12.500 | 1.000 | 8.750 | 1.000 | 0.000 | 8.750 | 5.000 | VALID |
| EE05 | d-MOSFET | Self-Bias | 2.000 | −2.000 | 9.000 | 0.000 | 2.000 | 11.000 | 2.000 | VALID |
| EE06 | d-MOSFET | Voltage-Divider | 11.266 | 0.747 | 7.114 | 3.000 | 2.253 | 9.367 | 4.747 | VALID |
| EE07 | e-MOSFET | Fixed | 4.000 | 4.000 | 7.000 | 4.000 | 0.000 | 7.000 | 2.000 | VALID |
| EE08 | e-MOSFET | Voltage-Divider | 2.000 | 4.000 | 10.000 | 5.000 | 1.000 | 11.000 | 2.000 | VALID |
| EE09 | e-MOSFET | Feedback | 4.000 | 4.000 | 4.000 | 4.000 | 0.000 | 4.000 | 2.000 | VALID |

ค่าพารามิเตอร์ตั้งต้นของแต่ละกรณี (ดูซ้ำได้จากปุ่ม EE01–EE09 และ `src/fet_lab06.py`):

- EE01: VDD 15, RD 2, RS 0, VG −2, IDSS 8, VP −4
- EE02: VDD 15, RD 2, RS 1, IDSS 8, VP −4
- EE03: VDD 15, RD 1, RS 1, R1 400, R2 100, IDSS 8, VP −4
- EE04: VDD 15, RD 0.5, RS 0, VG 1, IDSS 8, VP −4
- EE05: VDD 15, RD 2, RS 1, IDSS 8, VP −4 (ค่าเดียวกับ EE02 แต่เป็น d-MOSFET)
- EE06: VDD 15, RD 0.5, RS 0.2, R1 400, R2 100, IDSS 8, VP −4
- EE07: VDD 15, RD 2, RS 0, VG 4, VT 2, K 1
- EE08: VDD 15, RD 2, RS 0.5, R1 200, R2 100, VT 2, K 0.5
- EE09: VDD 12, RD 2, RS 0, VT 2, K 1 (Feedback, source grounded)

`verify_lab06.py` ตรวจทั้ง 9 กรณีด้วยค่าคาดหมายที่คำนวณแยกจาก solver และตรวจ residual ของสมการอุปกรณ์, bias relation, node voltages และ saturation condition ซ้ำอีกชั้น

## 3. ตัวอย่างความสอดคล้องของสมการ (ครบ 3 ตระกูล FET)

### ตัวอย่างที่ 1 — EE02: N-channel JFET, Self-Bias (VALID)

พารามิเตอร์: `IDSS = 8 mA`, `VP = −4 V`, `VDD = 15 V`, `RD = 2 kΩ`, `RS = 1 kΩ`

1. Device: `ID = IDSS(1 − VGS/VP)² = 8(1 − (−2)/(−4))² = 8(0.5)² = 2.000 mA`
2. Bias: `VGS = −ID·RS = −(2.000)(1) = −2.000 V`
3. Nodes: `VS = ID·RS = 2.000 V`; `VD = VDD − ID·RD = 15 − 4 = 11.000 V`;
   `VDS = VD − VS = 9.000 V` (หรือ `15 − 2(2+1) = 9.000 V`); `VG = VS + VGS = 0.000 V`
4. Saturation: `VDSQ = 9.000 V ≥ VGSQ − VP = −2 − (−4) = 2.000 V` → ผ่าน
5. Residual: `IDQ − f(VGSQ) = 0.00e+00 mA`; quadratic roots: 2.000 mA (Accepted), 8.000 mA (Rejected — VGS = −8 V ≤ VP = −4 V, cutoff)

### ตัวอย่างที่ 2 — EE06: N-channel d-MOSFET, Voltage-Divider (VALID)

พารามิเตอร์: `IDSS = 8 mA`, `VP = −4 V`, `VDD = 15 V`, `RD = 0.5 kΩ`, `RS = 0.2 kΩ`, `R1 = 400 kΩ`, `R2 = 100 kΩ`

1. Divider: `VG = VDD·R2/(R1+R2) = 15×100/(400+100) = 3.000 V`
2. Bias: `VGS = VG − ID·RS = 3 − 0.2·ID`
3. Device: `ID = 8(1 − (3 − 0.2ID)/(−4))² ⇒ 11.266 mA` (root ที่สอง 108.734 mA ให้ VGS = −18.747 V ≤ VP → Reject)
4. ตรวจย้อนกลับ: `VGS = 3 − 0.2(11.266) = 0.7468 V`;
   `ID = 8(1 − 0.7468/(−4))² = 8(1.1867)² = 11.266 mA` (residual `−1.78e−15 mA`)
5. Nodes: `VS = 11.266×0.2 = 2.253 V`; `VD = 15 − 11.266×0.5 = 9.367 V`;
   `VDS = 15 − 11.266×(0.5+0.2) = 7.114 V`
6. Saturation: `VDSQ = 7.114 V ≥ VGSQ − VP = 0.747 + 4 = 4.747 V` → ผ่าน

### ตัวอย่างที่ 3 — EE09: N-channel e-MOSFET, Drain-to-Gate Feedback (VALID)

พารามิเตอร์: `VT = 2 V`, `K = 1 mA/V²`, `VDD = 12 V`, `RD = 2 kΩ`, source grounded (`RS = 0`)

1. Feedback: `RG = 1 MΩ` มี `IG ≈ 0` จึงไม่มี voltage drop; `VG ≈ VD` และ
   `VGS = VG − VS = VD = VDD − ID·RD = 12 − 2ID`
2. Device (conducting ต้อง `VGS > VT = 2 V`): `ID = K(VGS − VT)² = (VGS − 2)²`
3. แทนค่า: `ID = (12 − 2ID − 2)² = (10 − 2ID)² ⇒ 4ID² − 41ID + 100 = 0`
   → รากคือ `ID = 4.000 mA` (`VGS = 4.000 V`) และ `ID = 6.250 mA` (`VGS = −0.500 V`)
4. ถ้าไม่ clamp cutoff อาจหลงเลือกราก `6.250 mA` เป็นคำตอบปลอม เพราะ `VGS = −0.500 V ≤ VT = 2 V`
   อยู่ใน cutoff (สมการที่ใช้กำลังสองใช้ได้เฉพาะ `VGS > VT`) → **Reject**
5. Root ที่ถูกต้อง: `IDQ = 4.000 mA`, `VGSQ = 12 − 2(4) = 4.000 V`; ตรวจ device:
   `1×(4 − 2)² = 4.000 mA` (residual `0.00e+00`); `VDSQ = VD − VS = 4.000 V`; `VG = VD = 4.000 V`
6. Saturation: `VDSQ = 4.000 V ≥ VGSQ − VT = 4 − 2 = 2.000 V` → ผ่าน

### ตัวอย่างที่ 4 — EE08: N-channel e-MOSFET, Voltage-Divider (VALID, root ที่ 18 mA ต้องถูก Reject)

พารามิเตอร์: `VT = 2 V`, `K = 0.5 mA/V²`, `VDD = 15 V`, `RD = 2 kΩ`, `RS = 0.5 kΩ`, `R1 = 200 kΩ`, `R2 = 100 kΩ`

1. `VG = 15×100/(200+100) = 5.000 V`; `VGS = 5 − 0.5ID`
2. Device: `ID = 0.5(VGS − 2)² = 0.5(3 − 0.5ID)²` → ราก `ID = 2.000 mA` และ `ID = 18.000 mA`
3. ราก 18 mA ให้ `VGS = 5 − 9 = −4.000 V ≤ VT = 2 V` → อยู่ใน cutoff จึงเป็นคำตอบปลอม **Reject**
4. รากที่ถูกต้อง: `IDQ = 2.000 mA`, `VGSQ = 5 − 1 = 4.000 V`; ตรวจ device: `0.5×(4 − 2)² = 2.000 mA` (residual `0.00e+00`)
5. `VS = 1.000 V`, `VD = 11.000 V`, `VDS = 10.000 V ≥ VGSQ − VT = 2.000 V` → ผ่าน

## 4. การเลือก root และการ clamp cutoff

| กรณี | Quadratic roots | Root ที่เลือก | เหตุผลของ root ที่ถูก reject |
|---|---|---|---|
| EE02 | 2.000, 8.000 mA | 2.000 mA | 8.000 mA → VGS = −8 V ≤ VP = −4 V (cutoff) |
| EE03 | 4.127, 11.873 mA | 4.127 mA | 11.873 mA → VGS = −8.873 V ≤ VP = −4 V (cutoff) |
| EE06 | 11.266, 108.734 mA | 11.266 mA | 108.734 mA → VGS = −18.747 V ≤ VP = −4 V (cutoff) |
| EE08 | 2.000, 18.000 mA | 2.000 mA | 18.000 mA → VGS = −4 V ≤ VT = 2 V (cutoff / spurious quadratic root) |
| EE09 | 4.000, 6.250 mA | 4.000 mA | 6.250 mA → VGS = −0.5 V ≤ VT = 2 V (cutoff / spurious quadratic root) |

- กราฟ Transfer Characteristic ถูก clamp `ID = 0` ที่บริเวณ cutoff เสมอ ไม่ปล่อยให้เส้นโค้งกำลังสองยื่นลงไปก่อนหน้า threshold
- ตรวจ EE09 ด้วยการ clamp: Q อยู่ที่ `(VGS = 4 V, ID = 4 mA)` ไม่ใช่ `(−0.5 V, 6.25 mA)`

## 5. Sensitivity และ boundary checks

### 5.1 EE02 — ปรับ RS (JFET Self-Bias, VDD 15, RD 2, IDSS 8, VP −4)

| RS (kΩ) | IDQ (mA) | VGSQ (V) | VDSQ (V) | Status |
|---:|---:|---:|---:|---|
| 0.8 | 2.312 | −1.850 | 8.526 | VALID |
| 1.0 | 2.000 | −2.000 | 9.000 | VALID |
| 1.2 | 1.767 | −2.120 | 9.346 | VALID |

### 5.2 EE02 — ปรับ VDD (ดู saturation boundary)

| VDD (V) | VDSQ (V) | VGSQ − VP (V) | Status | หมายเหตุ |
|---:|---:|---:|---|---|
| 10 | 4.000 | 2.000 | VALID | อยู่ใน saturation |
| 8 | 2.000 | 2.000 | VALID | อยู่ที่ขอบ `VDS = VGS − VP` พอดี |
| 7 | 1.000 | 2.000 | WARNING | `VDS < VGS − VP` → ohmic/triode ไม่ยืนยัน model |
| 6 | 0.000 | 2.000 | WARNING | ยังไม่ใช่ VALID |

### 5.3 EE07 — ปรับ VG (e-MOSFET Fixed-Bias, VT 2, K 1, VDD 15, RD 2)

| VG (V) | IDQ (mA) | VGSQ (V) | VDSQ (V) | Status | หมายเหตุ |
|---:|---:|---:|---:|---|---|
| 1.5 | 0.000 | 1.500 | 15.000 | CUTOFF | VGS ≤ VT |
| 2.0 | 0.000 | 2.000 | 15.000 | CUTOFF | ที่ขอบ cutoff พอดี |
| 3.0 | 1.000 | 3.000 | 13.000 | VALID | 4 ≥ 1 |
| 4.0 | 4.000 | 4.000 | 7.000 | VALID | EE07 ปกติ |
| 5.0 | 9.000 | 5.000 | −3.000 | WARNING | เกิน saturation |

### 5.4 สถานะนอกขอบเขต / ข้อมูลไม่ถูกต้อง

| การทดสอบ | ผลลัพธ์ |
|---|---|
| EE01 ปรับ VG = 1 V (JFET, VGS > 0) | `OUT_OF_MODEL` — แจ้ง forward gate bias อยู่นอกแบบจำลอง N-JFET ไม่รายงาน VALID |
| EE01 ปรับ VG = −5 V | `CUTOFF` — `IDQ = 0`, `VDSQ = VDD = 15 V` |
| JFET/d-MOSFET + Feedback | Error: `Bias 'feedback' is not supported for jfet` (ไม่คำนวณ) |
| `VP = 4` (≥ 0) | Error: `VP must be < 0 (N-channel JFET/d-MOSFET)` |
| `VT = 0` | Error: `VT must be > 0 (enhancement N-channel e-MOSFET)` |
| `K = 0` | Error: `K must be > 0` |
| `VDD = 0` | Error: `VDD must be > 0` |
| ช่องว่าง / ตัวอักษร / `NaN` / `Infinity` | Error: `... is required` / `... must be a number` / `... must be a finite number` |
| ผิดพลาดขณะมีผลเดิมอยู่ | error banner แสดงแทน และผลเก่า (Q-point, กราฟ, schematic) ถูกล้างเป็น placeholder ทั้งหมด ไม่มี stale result |

## 6. หน่วย SI และการแปลงค่า

- ปุ่ม `mA / kΩ / V` ↔ `A / Ω / V` แปลงเฉพาะ `IDSS, K, RD, RS, R1, R2` (ไม่แปลง VDD, VG, VP, VT)
- ตรวจ EE03 ขณะอยู่ SI: `IDSS = 0.008 A`, `RD = 1000 Ω`, `RS = 1000 Ω`, `R1 = 400000 Ω`, `R2 = 100000 Ω`,
  `K = 0.001 A/V²` (สำหรับ e-MOSFET) และผลลัพธ์ `IDQ = 0.004127 A`, `VGSQ = −1.127 V`, `VDSQ = 6.746 V` ตรงกับโหมด mA
- ปุ่ม preset ที่กดขณะอยู่ SI จะโหลดค่าในหน่วย SI และยังได้ Q-point เดิม (ตรวจ EE09: `IDQ = 0.004 A`, `VGSQ = 4 V`, `status = VALID`)

## 7. วงจร (Schematic) ตามอุปกรณ์และวิธีไบอัส

ทุกวงจรแสดง `RG = 1 MΩ` และคำอธิบายว่า `IG ≈ 0` ไม่มี DC voltage drop; ค่า `RD, RS, R1, R2, VDD, VG` ใน schematic เปลี่ยนตาม input ปัจจุบัน

| อุปกรณ์ | Fixed | Self-Bias | Voltage-Divider | Feedback |
|---|---|---|---|---|
| JFET | ✔ terminal VG → RG → gate, ลูกศร gate เข้า channel | ✔ RG จาก gate ลง ground, RS จาก source ลง ground | ✔ R1 จาก VDD, R2 ลง ground, midpoint → RG → gate | — (ไม่รองรับ) |
| d-MOSFET | ✔ gate plate + body arrow ชี้เข้า channel และต่อ source | ✔ | ✔ | — (ไม่รองรับ) |
| e-MOSFET | ✔ channel ขาด 3 segment + body arrow ต่อ source | — (ไม่รองรับ) | ✔ | ✔ RG จาก drain node มาที่ gate, source grounded, `RS = 0` |

- ตรวจด้วย browser: กด EE01, EE02, EE03, EE04, EE05, EE06, EE07, EE08, EE09 แล้ว schematic เปลี่ยนรูปถูกต้องทุกกรณี
- โหมด `Custom` แสดงเมื่อแก้ค่าจนไม่ตรง preset ใดๆ (ตรวจแล้ว เช่น EE02 ปรับ VDD = 7 → chip `Custom`)
- e-MOSFET ปุ่ม Self-Bias ถูก disable และถ้าสลับจาก JFET ขณะอยู่ Self-Bias ระบบ fallback ไป Fixed ให้อัตโนมัติ

## 8. กราฟทั้งสองและพฤติกรรมตอบสนองต่อ input

| กราฟ | แกน | องค์ประกอบ |
|---|---|---|
| Transfer Characteristic × Bias Line | VGS (V) แกน x, ID (mA หรือ A) แกน y | เส้น device transfer (clamp ID = 0 ที่ cutoff), เส้น bias line ( dashed ), จุด Q |
| DC Drain Load Line | VDS (V) แกน x, ID (mA หรือ A) แกน y | เส้น `VDS = VDD − ID(RD+RS)` จาก `(VDD, 0)` ถึง `(0, VDD/(RD+RS))`, shading saturation/ohmic, จุด Q |

ตรวจแล้ว:
- แกน VGS–ID และ VDS–ID แยกกัน ไม่นำ Shockley ไปวาดบน load line
- เปลี่ยน VDD (EE02 15 → 10 → 7): load line เปลี่ยนและ Q ขยับตาม; transfer curve ไม่เปลี่ยนเพราะ self-bias relation ไม่ขึ้นกับ VDD
- เปลี่ยน RS (EE02 1 → 1.2): transfer line, load line และ Q เปลี่ยนตาม
- เปลี่ยน VG (EE07): transfer bias line และ Q เปลี่ยน; load line slope เท่าเดิมแต่ Q ขยับ
- การ clamp cutoff แสดงในกราฟ EE07 VG = 2 V (Q อยู่ที่ ID = 0, VDS = 15 V)
- ทั้งสองกราฟอัปเดตแบบ live ทุกครั้งที่พิมพ์ (`input` event) และเมื่อกด Analyze & Plot

## 9. ภาพหน้าจอหลักฐาน

### EE02 — JFET Self-Bias (VALID) พร้อม calculation details

![EE02 JFET Self-Bias VALID](lab06_EE02_jfet_self.png)

### EE06 — d-MOSFET Voltage-Divider (VALID)

![EE06 d-MOSFET Voltage-Divider VALID](lab06_EE06_dmosfet_divider.png)

### EE09 — e-MOSFET Feedback (VALID) แสดงราก 6.25 mA ถูก reject

![EE09 e-MOSFET Feedback VALID](lab06_EE09_emosfet_feedback.png)

### EE02 ปรับ VDD = 7 V — WARNING (ohmic region)

![EE02 WARNING VDD 7V](lab06_EE02_warning_vdd7.png)

### EE07 ปรับ VG = 2 V — CUTOFF

![EE07 CUTOFF VG 2V](lab06_EE07_cutoff_vg2.png)

## 10. Independent verification (61 checks)

`python verify_lab06.py` ครอบคลุม:
- ค่าคาดหมาย EE01–EE09 (IDQ, VGSQ, VDSQ, VG, VS, VD) และ residual ของ device/bias/node/saturation
- ตรวจ quadratic coefficients และการเลือกราก (รวม EE08/EE09 ที่ราก cutoff ต้องถูก reject)
- ตรวจ sensitivity: EE02 RS sweep, EE02 VDD boundary, EE07 VG sweep
- ตรวจ status: CUTOFF, WARNING, OUT_OF_MODEL, NO_ROOT/unsupported pair
- ตรวจ validation: ค่าติดลบ/ศูนย์/ไม่ใช่ตัวเลข/ไม่มีค่า, VP ≥ 0, VT ≤ 0, K ≤ 0, VDD ≤ 0, R1/R2/RS invalid
- ตรวจหน่วย SI: การแปลง input และผลลัพธ์

สรุปผลรันล่าสุด:

```text
Total: 61 checks | PASS: 61 | FAIL: 0
RESULT: ALL CHECKS PASSED
```

## 11. Mapping กับ rubric (10 คะแนน)

| ข้อ | สิ่งที่ส่ง | หลักฐาน |
|---|---|---|
| 1. ครบ 3 ตระกูล FET × วิธีไบอัส | JFET/d-MOSFET/e-MOSFET, Fixed/Self/Divider/Feedback | `index.html`, `web/static/app.js`, `src/fet_lab06.py`, EE01–EE09 |
| 2. สมการอุปกรณ์และ bias ถูกต้อง | Shockley + square law, bias relation, node voltages | `docs/lab06_validation.md` §3, `verify_lab06.py` |
| 3. เลือกรากทางกายภาพ/clamp cutoff | เลือกราก conducting, reject ราก cutoff/OOM | §4, EE08/EE09 root tables, tests |
| 4. สถานะและไม่รายงาน VALID เกินจริง | VALID/CUTOFF/WARNING/OUT_OF_MODEL/NO_ROOT | §5, tests `test_fet_lab06.py` |
| 5. Transfer graph + bias line | กราฟ VGS–ID พร้อม Q | §8, screenshots EE02/EE06/EE09 |
| 6. DC load line | กราฟ VDS–ID พร้อม Q | §8, screenshot EE02 |
| 7. Schematic ตามอุปกรณ์/ไบอัส | SVG dynamic 9 กรณี + RG 1 MΩ | §7, screenshots |
| 8. Live UI + หน่วย + validation | input event, unit toggle, error banner ล้างผลเดิม | §5, §6, browser checks |
| 9. Verification / tests | unittest 99 tests, verify 61 checks, CLI | §1, §10 |
| 10. เอกสาร README + validation | วิธีรัน, ผล EE01–EE09, ตัวอย่างสมการ, ภาพหน้าจอ | `README.md`, เอกสารนี้ |

## 12. ข้อจำกัด

- เป็น DC bias analysis เท่านั้น ไม่มี AC small-signal, temperature effects, P-channel, SPICE
- d-MOSFET ใช้สมการ Shockley ต่อเนื่องทั้ง depletion (`VGS < 0`) และ enhancement (`VGS > 0`) ตามขอบเขตใบงาน
- JFET ไม่รองรับ forward gate bias (`VGS > 0`) — รายงาน `OUT_OF_MODEL` ไม่ถือเป็น Q-point ที่ยืนยันแล้ว
- Feedback bias ใน Lab 06 ใช้กับ e-MOSFET (source grounded, `RS = 0`) ตาม EE09; JFET/d-MOSFET + Feedback ถูก reject
- e-MOSFET Self-Bias ไม่อยู่ในขอบเขต EE01–EE09 และปุ่มถูก disable
