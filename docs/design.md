# JFET Analyzer — Design

> กรอกด้วยคำของคุณเองก่อนให้ AI ตรวจความครบถ้วน (Step 3)

## Problem Statement

*(เขียน 2–3 ประโยค: ผู้ใช้ / ปัญหา / ประโยชน์ที่ได้รับ)*

## Functional Requirements

- FR-01:
- FR-02:
- FR-03:

*(เพิ่มได้มากกว่า 3 ข้อ ถ้าจำเป็น — ทุกข้อต้องระบุ Input → Output)*

## Non-functional Requirements

- NFR-01:
- NFR-02:

## Acceptance Criteria

| Case | Input | Expected Behavior |
|---|---|---|
| AC-01 | | |
| AC-02 | | |
| AC-03 | | |
| AC-04 | | |

*(อย่างน้อย 4 กรณี — แนะนำให้ครอบ VGS = 0, VGS = VP, VGS กลางช่วง, Self-Bias ปกติ, และกรณี Warning)*

## Input / Output Contract

**ระบบหน่วย (ตัดสินใจแล้วใน `ideas.md`):**
- ค่าภายในโปรแกรม: mA / kΩ / V
- CLI flag: `--units ma` (default) หรือ `--units si`
- ถ้าเลือก `si`: แปลง A → mA และ Ω → kΩ ตอนรับค่า แล้วแปลงกลับตอนแสดงผล/label กราฟ
- ชุดข้อมูลกราฟ: เฉพาะช่วง `VP <= VGS <= 0` (ถ้า input เกินให้ clamp หรือ error พร้อมแจ้งช่วงจริง)
- `VGS <= VP` (cutoff) และ `VGS > 0` (invalid): รายงานในตารางผล/validation แทนการ plot

### Inputs

| พารามิเตอร์ | หน่วย | ช่วง/ข้อจำกัด |
|---|---|---|
| IDSS | | |
| VP | | |
| VGS (ช่วงสำหรับกราฟ) | | |
| VDD | | |
| RD | | |
| RS | | |

### Outputs

*(ระบุชื่อผลลัพธ์ หน่วย และสถานะ Valid / Warning / Error)*

### กรณีที่ตอบไม่ได้อย่างน่าเชื่อถือ

*(ระบุเงื่อนไขที่โปรแกรมต้องแจ้ง Warning หรือ Error แทนการอ้างว่าเป็น Q-point ที่ถูกต้อง)*

## Out-of-Scope

*(ระบุสิ่งที่ยังไม่ทำ — เช่น AC analysis, MOSFET, Web UI, SPICE)*

## Architecture / Data Flow

*(Step 4 จะวาด Diagram แล้วใส่ภาพ + อธิบายหน้าที่แต่ละโมดูลที่นี่)*

## Design Decision

*(Step 4 จะเขียน `Design reviewed and approved by me` พร้อมเหตุผลสั้น ๆ ที่นี่)*
