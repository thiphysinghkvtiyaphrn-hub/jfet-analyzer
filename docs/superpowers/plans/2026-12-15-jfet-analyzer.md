# JFET Analyzer Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** สร้าง CLI/Python PoC ที่คำนวณ N-channel JFET Transfer Characteristic และ DC Self-Bias Q-point พร้อมตรวจช่วงทางฟิสิกส์และแจ้ง Warning เมื่อแบบจำลองไม่ครอบคลุม

**Architecture:** แยกชั้นชัดเจน — `units.py` แปลง/ตรวจหน่วยเข้าสู่ mA/kΩ/V · `jfet_model.py` คำนวณ Shockley เฉพาะช่วง `[VP,0]` · `self_bias.py` แยก solver (หารากทางฟิสิกส์) ออกจาก checker (คำนวณ VDSQ + ตรวจ saturation) · `cli.py` ประกอบผลและวาดกราฟ ฟังก์ชันเล็ก ทดสอบด้วย stdlib unittest ได้ทีละส่วน

**Tech Stack:** Python 3.15 · matplotlib 3.11.2 (ติดตั้งแล้ว) · stdlib (`argparse`, `unittest`, `math`) — ไม่ใช้ Pandas/SciPy/Flask/ngspice/GUI

**Spec:** `docs/design.md` (requirements, acceptance criteria, I/O contract, data flow) · `docs/ideas.md` (การตัดสินใจเรื่องหน่วยและช่วงกราฟ)

## Global Constraints

- N-channel JFET เท่านั้น · `VP < 0` · `IDSS > 0` · `RD >= 0` · `RS >= 0`
- เก็บค่าภายในเป็น **mA / kΩ / V** เสมอ; CLI flag `--units ma` (default) หรือ `--units si`
- ถ้า `--units si`: แปลง A→mA (×1000), Ω→kΩ (÷1000) ตอนรับค่า; แปลงกลับตอนพิมพ์ผล/label กราฟ
- ชุดข้อมูลกราฟสร้างเฉพาะ `VP <= VGS <= 0`; ถ้าช่วงที่ระบุเกินให้ clamp พร้อมแจ้งช่วงจริง; `VGS > 0` ปฏิเสธ
- ตรวจ `VDSQ >= VGSQ - VP`; ถ้าไม่ผ่านให้พิมพ์ `WARNING` แทนการอ้างว่าเป็น Q-point ที่เชื่อถือได้
- ห้ามใช้ repo BJT เดิม · ห้ามเพิ่ม Flask / ngspice / Pandas / SciPy / GUI
- ต้องมี `docs/ideas.md`, `docs/design.md`, `docs/validation.md` (≥4 cases), `README.md`, `outputs/transfer_curve.png`

## Review Focus

1. `VGS > 0` — ต้อง raise `ValueError` "outside Lab 5 scope" ไม่ใช่คำนวณต่อ → ทดสอบใน Task 2 (`test_vgs_positive_rejected`)
2. `VP >= 0` หรือ `IDSS <= 0` — ต้อง Error และ exit code 2 → ทดสอบใน Task 1 (`test_validate_rejects_nonphysical_params`) และ Task 5 (`test_cli_rejects_positive_vp`)
3. `RS = 0` — `VGS = 0` → `ID = IDSS` ต้องไม่หารด้วยศูนย์ใน solver → ทดสอบใน Task 4 (`test_rs_zero`)
4. ช่วง `VGS` ที่อยู่นอก `[VP,0]` ทั้งหมด — ต้อง clamp หรือ Error พร้อมบอกช่วงจริง ไม่ปล่อยชุดข้อมูลว่าง → ทดสอบใน Task 2 (`test_curve_clamps_to_valid_range`)
5. สมการกำลังสองมี 2 ราก (J4: 8 mA กับ 2 mA) — ต้องเลือก 2 mA ที่อยู่ในช่วง ไม่ใช่รากที่ "คำนวณได้แต่ผิดฟิสิกส์" → ทดสอบใน Task 4 (`test_j4_solver_picks_physical_root`)

---

### Task 1: Unit normalization + parameter validation

**Files:**
- Create: `src/__init__.py` (empty)
- Create: `tests/__init__.py` (empty)
- Create: `src/units.py`
- Test: `tests/test_units.py`

**Interfaces:**
- Consumes: ไม่มี
- Produces:
  - `to_internal(value: float, kind: str, units: str) -> float` — `kind` ∈ `{"current","resistance","voltage"}`, `units` ∈ `{"ma","si"}`; คืน mA/kΩ/V
  - `to_display(value: float, kind: str, units: str) -> float` — แปลงกลับสำหรับพิมพ์ผล/label
  - `validate(idss: float, vp: float, rd: float, rs: float, vdd: float) -> list[str]` — คืนข้อความ Error; `[]` หมายถึงผ่าน

- [ ] **Step 1: Write failing tests**

```python
import unittest
from src.units import to_internal, to_display, validate

class TestUnits(unittest.TestCase):
    def test_si_current_to_internal(self):
        self.assertAlmostEqual(to_internal(0.008, "current", "si"), 8.0, places=9)
    def test_si_resistance_to_internal(self):
        self.assertAlmostEqual(to_internal(2000.0, "resistance", "si"), 2.0, places=9)
    def test_voltage_unchanged(self):
        self.assertAlmostEqual(to_internal(-4.0, "voltage", "si"), -4.0, places=9)
    def test_display_back_to_si(self):
        self.assertAlmostEqual(to_display(8.0, "current", "si"), 0.008, places=9)
    def test_validate_rejects_nonphysical_params(self):
        self.assertTrue(validate(8.0, 4.0, 2.0, 1.0, 15.0))   # VP >= 0
        self.assertTrue(validate(0.0, -4.0, 2.0, 1.0, 15.0))  # IDSS <= 0
    def test_validate_ok_for_lab_cases(self):
        self.assertEqual(validate(8.0, -4.0, 2.0, 1.0, 15.0), [])
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m unittest tests.test_units -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'src.units'`

- [ ] **Step 3: Implement `src/units.py`**

เขียนตาม signature ข้างต้น; `validate` ตรวจตาม Global Constraints และคืนข้อความที่มีชื่อพารามิเตอร์ (เช่น `"VP must be < 0"`) เพื่อให้ CLI พิมพ์ได้直接进入 stderr

- [ ] **Step 4: Run tests to verify they pass**

Run: `python -m unittest tests.test_units -v`
Expected: OK (6 tests)

- [ ] **Step 5: Commit**

```bash
git add src/__init__.py tests/__init__.py src/units.py tests/test_units.py
git commit -m "feat: add unit conversion and parameter validation"
```

---

### Task 2: Transfer model (FR-01) — Step 5 ของใบงาน

**Files:**
- Create: `src/jfet_model.py`
- Test: `tests/test_jfet_model.py`

**Interfaces:**
- Consumes: `to_internal`/`validate` ไม่จำเป็น (โมดูลรับค่าภายใน mA/kΩ/V อยู่แล้ว)
- Produces:
  - `transfer_current(idss: float, vp: float, vgs: float) -> float` — คืน `ID` (mA)
  - `transfer_curve(idss: float, vp: float, vgs_min: float, vgs_max: float, steps: int) -> list[tuple[float, float]]` — คืน `[(VGS, ID), ...]` แบบรวม endpoints

- [ ] **Step 1: Write failing tests**

```python
import unittest
from src.jfet_model import transfer_current, transfer_curve

class TestTransfer(unittest.TestCase):
    def test_j1_vgs_zero(self):
        self.assertAlmostEqual(transfer_current(8.0, -4.0, 0.0), 8.0, places=9)
    def test_j2_cutoff(self):
        self.assertAlmostEqual(transfer_current(8.0, -4.0, -4.0), 0.0, places=9)
    def test_j3_mid_range(self):
        self.assertAlmostEqual(transfer_current(8.0, -4.0, -2.0), 2.0, places=9)
    def test_vgs_positive_rejected(self):
        with self.assertRaises(ValueError):
            transfer_current(8.0, -4.0, 1.0)
    def test_curve_clamps_to_valid_range(self):
        curve = transfer_curve(8.0, -4.0, -6.0, 2.0, 5)
        self.assertEqual(curve[0][0], -4.0)
        self.assertEqual(curve[-1][0], 0.0)
        self.assertEqual(len(curve), 5)
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m unittest tests.test_jfet_model -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'src.jfet_model'`

- [ ] **Step 3: Implement `src/jfet_model.py`**

`transfer_current`: ถ้า `vgs > 0` → raise `ValueError("VGS > 0 is outside Lab 5 scope")`; ถ้า `vgs <= vp` → คืน `0.0`; มิเช่นนั้นใช้ `idss * (1 - vgs/vp)**2`
`transfer_curve`: `lo = max(vgs_min, vp)`, `hi = min(vgs_max, 0.0)`; ถ้า `lo > hi` → raise `ValueError` พร้อมบอกช่วงจริง; สุ่มจุด `steps` จุดแบบ linear รวม endpoints (`steps=1` คืนจุดเดียวที่ `lo`)

- [ ] **Step 4: Run tests to verify they pass**

Run: `python -m unittest tests.test_jfet_model -v`
Expected: OK (5 tests)

- [ ] **Step 5: Commit**

```bash
git add src/jfet_model.py tests/test_jfet_model.py
git commit -m "feat: add JFET transfer model and curve sampling"
```

---

### Task 3: CLI + Plot สำหรับ Transfer (รันได้จริงก่อนทำ Self-Bias)

**Files:**
- Create: `src/plot.py`
- Create: `src/cli.py`
- Test: `tests/test_cli.py`

**Interfaces:**
- Consumes: `transfer_current`, `transfer_curve` (Task 2), `to_internal`, `to_display`, `validate` (Task 1)
- Produces:
  - `python -m src.cli ...` — พิมพ์ตาราง `VGS (V) | ID (mA)` (หรือ A ถ้า `--units si`) และเซฟ PNG
  - `plot_transfer(curve: list[tuple[float,float]], out_path: str, current_label: str) -> None`

- [ ] **Step 1: Write failing test (subprocess)**

```python
import subprocess, sys, tempfile, os, unittest

class TestCliTransfer(unittest.TestCase):
    def test_prints_transfer_table_and_saves_plot(self):
        out = os.path.join(tempfile.mkdtemp(), "curve.png")
        r = subprocess.run([sys.executable, "-m", "src.cli", "--idss", "8", "--vp", "-4",
                            "--vgs-min", "-4", "--vgs-max", "0", "--steps", "9",
                            "--plot", "--out", out], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("ID (mA)", r.stdout)
        self.assertIn("8.000", r.stdout)
        self.assertTrue(os.path.exists(out))
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m unittest tests.test_cli -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'src.cli'`

- [ ] **Step 3: Implement `src/cli.py` + `src/plot.py`**

`argparse` flags: `--idss` (default 8), `--vp` (default -4), `--vgs-min` (default = vp), `--vgs-max` (default 0), `--steps` (default 9), `--vdd` (default 15), `--rd` (default 2), `--rs` (default 1), `--units {ma,si}` (default ma), `--plot`, `--out` (default `outputs/transfer_curve.png`) · แปลง input ด้วย `to_internal`, ตรวจด้วย `validate` → ถ้าผิดพิมพ์ `ERROR: ...` ใส่ stderr แล้ว `sys.exit(2)` · พิมพ์ตารางด้วย `to_display` · `--plot` เรียก `plot_transfer` กับแกนที่ label หน่วยตาม `--units`

- [ ] **Step 4: Run test and the real command**

Run: `python -m unittest tests.test_cli -v` → OK (1 test)
Run: `python -m src.cli --idss 8 --vp -4 --plot`
Expected: ตาราง 9 แถวจาก −4 ถึง 0 V, `ID` ที่ 0 V = 8.000 mA, มีไฟล์ `outputs/transfer_curve.png` พร้อม label แกน

- [ ] **Step 5: Commit**

```bash
git add src/cli.py src/plot.py tests/test_cli.py outputs/transfer_curve.png
git commit -m "feat: add runnable transfer CLI with unit options and plot"
```

---

### Task 4: Self-Bias solver + region checker (FR-02, FR-03)

**Files:**
- Create: `src/self_bias.py`
- Test: `tests/test_self_bias.py`

**Interfaces:**
- Consumes: ไม่มี (รับค่าภายใน mA/kΩ/V)
- Produces:
  - `solve_q_point(vdd: float, rd: float, rs: float, idss: float, vp: float) -> tuple[float, float]` — คืน `(IDQ, VGSQ)` จาก**รากทางฟิสิกส์**_only_
  - `check_operating_region(idq: float, vgsq: float, vdd: float, rd: float, rs: float, vp: float) -> dict` — คืน `{"vdsq": float, "status": "VALID"|"WARNING", "message": str}`

- [ ] **Step 1: Write failing tests**

```python
import unittest
from src.self_bias import solve_q_point, check_operating_region

class TestSelfBias(unittest.TestCase):
    def test_j4_solver_picks_physical_root(self):
        idq, vgsq = solve_q_point(15.0, 2.0, 1.0, 8.0, -4.0)
        self.assertAlmostEqual(idq, 2.0, places=6)
        self.assertAlmostEqual(vgsq, -2.0, places=6)
    def test_j4_checker_valid(self):
        r = check_operating_region(2.0, -2.0, 15.0, 2.0, 1.0, -4.0)
        self.assertAlmostEqual(r["vdsq"], 9.0, places=6)
        self.assertEqual(r["status"], "VALID")
    def test_j5_checker_warning(self):
        r = check_operating_region(2.0, -2.0, 6.0, 2.0, 1.0, -4.0)
        self.assertAlmostEqual(r["vdsq"], 0.0, places=6)
        self.assertEqual(r["status"], "WARNING")
    def test_rs_zero(self):
        idq, vgsq = solve_q_point(15.0, 2.0, 0.0, 8.0, -4.0)
        self.assertAlmostEqual(idq, 8.0, places=6)
        self.assertAlmostEqual(vgsq, 0.0, places=6)
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m unittest tests.test_self_bias -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'src.self_bias'`

- [ ] **Step 3: Implement `src/self_bias.py`**

`solve_q_point`: ถ้า `rs == 0` คืน `(idss, 0.0)`; มิเช่นนั้น bisection บน `ID ∈ [0, min(idss, abs(vp)/rs)]` ของ `g(ID) = idss*(1 + ID*rs/vp)**2 - ID` จน `abs(hi-lo) < 1e-9` หรือ 100 iterations แล้วคืนจุดกึ่งกลาง; ถ้า `g` ไม่เปลี่ยนเครื่องหมายภายในช่วง → raise `ValueError("no physical root in VP <= VGS <= 0")`
`check_operating_region`: `vdsq = vdd - idq*(rd+rs)`; ถ้า `vdsq >= vgsq - vp` → `VALID` พร้อม message ว่าง; มิเช่นนั้น `WARNING` พร้อมข้อความที่มี `"VDS"` และ `"VGS - VP"`

- [ ] **Step 4: Run tests to verify they pass**

Run: `python -m unittest tests.test_self_bias -v`
Expected: OK (4 tests)

- [ ] **Step 5: Commit**

```bash
git add src/self_bias.py tests/test_self_bias.py
git commit -m "feat: add self-bias solver and operating-region checker"
```

---

### Task 5: เชื่อม Self-Bias เข้า CLI + กรณี Warning

**Files:**
- Modify: `src/cli.py`
- Test: `tests/test_cli.py` (เพิ่ม 3 method ลงใน class `TestCliTransfer` ที่มีอยู่แล้ว)

**Interfaces:**
- Consumes: `solve_q_point`, `check_operating_region` (Task 4), `to_display` (Task 1)
- Produces: CLI พิมพ์ `IDQ`, `VGSQ`, `VDSQ`, `STATUS: VALID|WARNING`; invalid params → stderr + exit 2

- [ ] **Step 1: Add failing tests**

```python
def test_cli_j4_valid(self):
    r = subprocess.run([sys.executable, "-m", "src.cli", "--idss", "8", "--vp", "-4",
                        "--vdd", "15", "--rd", "2", "--rs", "1"], capture_output=True, text=True)
    self.assertEqual(r.returncode, 0, r.stderr)
    self.assertIn("IDQ = 2.000 mA", r.stdout)
    self.assertIn("VDSQ = 9.000 V", r.stdout)
    self.assertIn("STATUS: VALID", r.stdout)

def test_cli_j5_warning(self):
    r = subprocess.run([sys.executable, "-m", "src.cli", "--idss", "8", "--vp", "-4",
                        "--vdd", "6", "--rd", "2", "--rs", "1"], capture_output=True, text=True)
    self.assertEqual(r.returncode, 0, r.stderr)
    self.assertIn("STATUS: WARNING", r.stdout)
    self.assertIn("VGS - VP", r.stdout)

def test_cli_rejects_positive_vp(self):
    r = subprocess.run([sys.executable, "-m", "src.cli", "--idss", "8", "--vp", "4",
                        "--vdd", "15", "--rd", "2", "--rs", "1"], capture_output=True, text=True)
    self.assertEqual(r.returncode, 2)
    self.assertIn("VP", r.stderr)
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m unittest tests.test_cli -v`
Expected: 2 วิธีใหม่ FAIL (ไม่มี `IDQ`/`STATUS` ใน stdout)

- [ ] **Step 3: Wire solver + checker into CLI**

เรียก `solve_q_point` แล้ว `check_operating_region` หลังพิมพ์ตาราง Transfer; แปลงผลด้วย `to_display` ตาม `--units`; `WARNING` พิมพ์ลง stdout แต่ exit code ยังเป็น 0

- [ ] **Step 4: Run tests and real J4/J5 commands**

Run: `python -m unittest tests.test_cli -v` → OK (4 tests)
Run: `python -m src.cli --idss 8 --vp -4 --vdd 15 --rd 2 --rs 1` → `IDQ 2.000 mA / VGSQ -2.000 V / VDSQ 9.000 V / STATUS: VALID`
Run: `python -m src.cli --idss 8 --vp -4 --vdd 6 --rd 2 --rs 1` → `VDSQ 0.000 V / STATUS: WARNING ...`

- [ ] **Step 5: Commit**

```bash
git add src/cli.py tests/test_cli.py
git commit -m "feat: report self-bias Q-point and saturation warning in CLI"
```

---

### Task 6: Evidence สำหรับส่งงาน (validation.md + README) — Step 7–8

**Files:**
- Create: `docs/validation.md`
- Create: `README.md`
- Create: `requirements.txt`

**Interfaces:**
- Consumes: ทุกคำสั่งจาก Task 3–5
- Produces: หลักฐานที่อาจารย์ตรวจได้ — ตาราง J1–J6, การแทนค่าด้วยมือ, คำสั่งรันซ้ำ, Commit SHA

- [ ] **Step 1: Write `docs/validation.md`**

ตาราง ≥4 แถว (J1, J3, J4, J5 แนะนำ; เพิ่ม J2, J6 ได้) คอลัมน์ `Input | Expected | Observed | PASS/FAIL` · แทนค่าด้วยมือ 1 กรณี Transfer (`8(1-(-2)/(-4))^2 = 2 mA`) และ 1 กรณี Self-Bias (`ID^2 - 10ID + 16 = 0 → 8 หรือ 2; เลือก 2 เพราะ VGS=-2 อยู่ใน [-4,0]`) · อธิบายว่า J5 ผ่านไม่ได้เพราะ `VDS=0 < VGS-VP=2`

- [ ] **Step 2: Write `README.md` + `requirements.txt`**

`requirements.txt`: `matplotlib` 1 บรรทัด · README: วิธี install (`python -m pip install -r requirements.txt`), คำสั่งรัน Transfer/self-bias/`--units si`, ตัวอย่าง Output, กฎหน่วย mA/kΩ/V และข้อจำกัดแบบจำลอง

- [ ] **Step 3: Run full verification**

Run: `python -m unittest discover -s tests -v`
Expected: OK (19 tests = units 6 + model 5 + CLI 4 + self-bias 4)
Run: `python -m src.cli --idss 8 --vp -4 --plot` และ `python -m src.cli --idss 8 --vp -4 --vdd 15 --rd 2 --rs 1` และ `python -m src.cli --idss 8 --vp -4 --vdd 6 --rd 2 --rs 1`
Expected: กราฟมีแกน/หน่วย · J4 VALID · J5 WARNING
Run: `git status --short`

- [ ] **Step 4: Commit and record SHA**

```bash
git add docs/validation.md README.md requirements.txt outputs/transfer_curve.png
git commit -m "docs: add validation evidence and README"
git rev-parse HEAD
```

คัดลอก SHA ไปส่ง Moodle พร้อม GitHub URL หลัง `git remote add origin ...` และ `git push -u origin main` (Step 8)

---

## Self-Review

- **Spec coverage:** FR-01 → Task 2–3 · FR-02 → Task 4 · FR-03 → Task 4–5 · NFR-01 → Task 1 + CLI label · NFR-02 → Task 1/2/5 · AC-01–AC-05 → Task 2/4/5 tests + Task 6 table · I/O contract (including `--units`) → Task 1/3/5 · Data flow → Task 1–5 · Out-of-Scope → Global Constraints
- **Review Focus:** 5 รายการข้างต้นมี test ตรงใน Task 1/2/4/5 ครบ
- **Type consistency:** `to_internal/to_display` ใช้ `kind` เดียวกันทุก task; `solve_q_point` คืน tuple `(idq, vgsq)` และ `check_operating_region` รับตามลำดับเดียวกันใน Task 4–5; `transfer_curve` คืน `(VGS, ID)` ตรงกับ `plot_transfer`
- **Proportion:** โค้ดใน plan เป็นเฉพาะ test assertions + signature + algorithm ที่ spec ไม่ได้กำหนด (bisection) ไม่ได้เขียน body ของ CLI/plot ซ้ำ
