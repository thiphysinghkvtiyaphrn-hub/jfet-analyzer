"""Structural tests for the Lab 06 static web app (index.html + web/static)."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / "index.html"
APP_JS = ROOT / "web" / "static" / "app.js"
LAB06_CSS = ROOT / "web" / "static" / "lab06.css"
PAGES_WORKFLOW = ROOT / ".github" / "workflows" / "pages.yml"


class TestStaticWebApp(unittest.TestCase):
    def test_index_links_relative_assets_and_has_no_server_placeholders(self):
        html = INDEX.read_text(encoding="utf-8")
        self.assertIn('<link rel="stylesheet" href="web/static/lab06.css">', html)
        self.assertIn('<script src="web/static/app.js" defer></script>', html)
        self.assertNotIn("${", html)
        self.assertTrue(LAB06_CSS.is_file())
        self.assertTrue(APP_JS.is_file())

    def test_lab06_title_and_scope_present(self):
        html = INDEX.read_text(encoding="utf-8")
        for snippet in ("Lab 06", "FET Bias", "JFET", "d-MOSFET", "e-MOSFET",
                        "Fixed", "Self-Bias", "Divider", "Feedback", "EE01", "EE09"):
            self.assertIn(snippet, html)

    def test_all_ten_input_fields_present(self):
        html = INDEX.read_text(encoding="utf-8")
        for field in ("idss", "vp", "vt", "k", "vdd", "vg", "rd", "rs", "r1", "r2"):
            self.assertIn(f'id="{field}"', html)
            self.assertIn(f'name="{field}"', html)
        self.assertEqual(html.count('type="text"'), 10)
        self.assertIn('id="device" name="device" type="hidden"', html)
        self.assertIn('id="bias" name="bias" type="hidden"', html)

    def test_preset_buttons_cover_ee01_to_ee09(self):
        html = INDEX.read_text(encoding="utf-8")
        for i in range(1, 10):
            self.assertIn(f'data-preset="EE0{i}"', html)
        presets = re.findall(r'data-preset="EE0[1-9]"', html)
        self.assertEqual(len(presets), 9)

    def test_device_bias_and_unit_controls_are_buttons(self):
        html = INDEX.read_text(encoding="utf-8")
        for device in ("jfet", "dmosfet", "emosfet"):
            self.assertIn(f'data-device="{device}"', html)
        for bias in ("fixed", "self", "divider", "feedback"):
            self.assertIn(f'data-bias="{bias}"', html)
        for units in ("ma", "si"):
            self.assertIn(f'data-units="{units}"', html)
        self.assertEqual(len(re.findall(r'<button[^>]*data-device="', html)), 3)
        self.assertEqual(len(re.findall(r'<button[^>]*data-bias="', html)), 4)
        self.assertEqual(len(re.findall(r'<button[^>]*data-units="', html)), 2)

    def test_result_graph_and_schematic_slots_exist(self):
        html = INDEX.read_text(encoding="utf-8")
        for slot in (
            "error-slot", "results-body", "node-strip", "status-slot",
            "transfer-slot", "loadline-slot", "schematic-slot", "details-slot",
            "mode-label", "case-chip", "formula-note", "schematic-caption",
            "transfer-hint", "loadline-hint", "eq-device", "eq-bias", "eq-check",
            "device-legend", "analyze-form",
        ):
            self.assertIn(f'id="{slot}"', html)

    def test_element_ids_used_by_script_exist_in_html(self):
        html = INDEX.read_text(encoding="utf-8")
        js = APP_JS.read_text(encoding="utf-8")
        referenced = set(re.findall(r'\$\("([a-z0-9_-]+)"\)', js))
        self.assertTrue(referenced)
        ids_in_html = set(re.findall(r'id="([^"]+)"', html))
        self.assertEqual(sorted(referenced - ids_in_html), [])

    def test_js_mirrors_solver_data_and_equations(self):
        js = APP_JS.read_text(encoding="utf-8")
        for snippet in (
            'EE01', 'EE02', 'EE03', 'EE04', 'EE05', 'EE06', 'EE07', 'EE08', 'EE09',
            'device: "jfet", bias: "fixed"',
            'device: "jfet", bias: "self"',
            'device: "jfet", bias: "divider"',
            'device: "dmosfet", bias: "fixed"',
            'device: "dmosfet", bias: "self"',
            'device: "dmosfet", bias: "divider"',
            'device: "emosfet", bias: "fixed"',
            'device: "emosfet", bias: "divider"',
            'device: "emosfet", bias: "feedback"',
            'ID = IDSS (1 − VGS / VP)²',
            'ID = K (VGS − VT)²',
            'VGS = VG − ID · RS',
            'VGS = VDD − ID · (RD + RS)',
            'VDSQ ≥ VGSQ − VP',
            'VDSQ ≥ VGSQ − VT',
            'VALID', 'CUTOFF', 'WARNING', 'OUT_OF_MODEL', 'NO_ROOT',
            'VP must be < 0 (N-channel JFET/d-MOSFET)',
            'VT must be > 0 (enhancement N-channel e-MOSFET)',
            'K must be > 0',
            'VDD must be > 0',
            'is not supported for',
            'must be a finite number',
            'is required',
            'Unknown device',
            'Unknown bias',
            'ID (mA)', 'ID (A)',
            'Bias line', 'DC Drain Load Line',
        ):
            self.assertIn(snippet, js)

    def test_js_has_no_network_calls_and_has_dom_fallback(self):
        js = APP_JS.read_text(encoding="utf-8")
        self.assertIn('document.readyState === "loading"', js)
        self.assertIn('"DOMContentLoaded"', js)
        self.assertNotIn("fetch(", js)
        self.assertNotIn("XMLHttpRequest", js)

    def test_pages_workflow_publishes_static_site(self):
        text = PAGES_WORKFLOW.read_text(encoding="utf-8")
        for snippet in (
            "actions/configure-pages",
            "actions/upload-pages-artifact",
            "actions/deploy-pages",
            "cp index.html _site/",
            "cp -r web _site/web",
        ):
            self.assertIn(snippet, text)


if __name__ == "__main__":
    unittest.main()
