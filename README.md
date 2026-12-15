# JFET Analyzer (N-channel, Shockley)

เครื่องมือ CLI ภาษา Python สำหรับวิเคราะห์ N-channel JFET ตามแบบจำลอง Shockley:
- สร้างตาราง/กราฟ Transfer Characteristic ($I_D$ vs $V_{GS}$)
- คำนวณจุดทำงาน DC Self-Bias ($I_{DQ}, V_{GSQ}, V_{DSQ}$)
- ตรวจเงื่อนไข Saturation และแจ้ง `WARNING` เมื่อแบบจำลองไม่ครอบคลุม

โปรเจกต์นี้จัดทำตามขอบเขต Lab 5 (N-JFET) — ไม่รวม AC small-signal, MOSFET, GUI, หรือ SPICE

## ข้อกำหนด

- Python 3.10+ (ทดสอบด้วย Python 3.12.10)
- `matplotlib` (สำหรับพล็อตกราฟ)

ติดตั้ง dependency:

```powershell
python -m pip install -r requirements.txt
```

## โครงสร้างโปรเจกต์

```text
jfet-analyzer/
  docs/
    ideas.md
    design.md
    validation.md
    superpowers/plans/2026-12-15-jfet-analyzer.md
  src/
    units.py        # แปลงหน่วย + ตรวจค่าพารามิเตอร์
    jfet_model.py   # สมการ Shockley และ sampling กราฟ
    self_bias.py    # solver (หาราก Q-point) + checker (saturation)
    plot.py         # พล็อตกราฟ ID-VGS
    cli.py          # CLI entrypoint
  tests/
    test_units.py
    test_jfet_model.py
    test_self_bias.py
    test_cli.py
  outputs/
    transfer_curve.png
  requirements.txt
  README.md
```

## วิธีรัน

รันจากโฟลเดอร์โปรเจกต์ (`jfet-analyzer/`):

### 1) Transfer curve (ค่าเริ่มต้น J1–J3)

```powershell
python -m src.cli --idss 8 --vp -4 --vgs-min -4 --vgs-max 0 --steps 9 --plot --out outputs/transfer_curve.png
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

ดูหลักฐานการตรวจและการแทนค่าด้วยมือใน [`docs/validation.md`](docs/validation.md)
