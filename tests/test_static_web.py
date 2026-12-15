import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / "index.html"
APP_JS = ROOT / "web" / "static" / "app.js"
STYLE_CSS = ROOT / "web" / "static" / "style.css"
PAGES_WORKFLOW = ROOT / ".github" / "workflows" / "pages.yml"


class TestStaticWebApp(unittest.TestCase):
    def test_index_links_relative_assets_and_has_no_server_placeholders(self):
        html = INDEX.read_text(encoding="utf-8")
        self.assertIn('<link rel="stylesheet" href="web/static/style.css">', html)
        self.assertIn('<script src="web/static/app.js" defer></script>', html)
        self.assertNotIn("${", html)
        self.assertTrue(STYLE_CSS.is_file())
        self.assertTrue(APP_JS.is_file())

    def test_all_eight_inputs_present(self):
        html = INDEX.read_text(encoding="utf-8")
        for field in ("idss", "vp", "vgs_min", "vgs_max", "steps", "vdd", "rd", "rs"):
            self.assertIn(f'id="{field}"', html)
            self.assertIn(f'name="{field}"', html)
        self.assertEqual(html.count('type="text"'), 8)

    def test_unit_tabs_are_buttons(self):
        html = INDEX.read_text(encoding="utf-8")
        self.assertIn('data-units="ma"', html)
        self.assertIn('data-units="si"', html)
        tabs = re.findall(r'<button[^>]*class="mode-tab[^"]*"[^>]*data-units="(?:ma|si)"', html)
        self.assertEqual(len(tabs), 2)

    def test_circuit_svg_and_model_box_present(self):
        html = INDEX.read_text(encoding="utf-8")
        for snippet in (
            "ID = IDSS (1 − VGS / VP)²",
            "VGS = −ID · RS",
            "VDSQ ≥ VGSQ − VP",
            'class="circuit"',
            'id="c-vdd"',
            'id="c-rd"',
            'id="c-rs"',
        ):
            self.assertIn(snippet, html)

    def test_element_ids_used_by_script_exist_in_html(self):
        html = INDEX.read_text(encoding="utf-8")
        js = APP_JS.read_text(encoding="utf-8")
        referenced = set(re.findall(r'\$\("([a-z0-9_-]+)"\)', js))
        referenced.add("analyze-form")  # queried with getElementById("analyze-form")
        self.assertTrue(referenced)
        ids_in_html = set(re.findall(r'id="([^"]+)"', html))
        self.assertEqual(sorted(referenced - ids_in_html), [])

    def test_defaults_match_the_python_app(self):
        js = APP_JS.read_text(encoding="utf-8")
        for snippet in (
            'idss: "8"',
            'vp: "-4"',
            'vgs_min: "-4"',
            'vgs_max: "0"',
            'steps: "9"',
            'vdd: "15"',
            'rd: "2"',
            'rs: "1"',
        ):
            self.assertIn(snippet, js)

    def test_equations_messages_and_unit_conversion_present(self):
        js = APP_JS.read_text(encoding="utf-8")
        for snippet in (
            "Shockley: ID = IDSS (1 − VGS / VP)²",
            "Self-bias line: VGS = −ID · RS",
            "Saturation check: VDSQ ≥ VGSQ − VP",
            "VP must be < 0 (N-channel JFET)",
            "STATUS: VALID — Saturation OK",
            "STATUS: WARNING — Outside saturation",
            'label + " is required"',
            "Steps must be an integer",
            "has no overlap with [VP, 0]",
            "ID (A)",
            "ID (mA)",
            "must be a finite number",
            "NOTE: VGS range clamped to [",
        ):
            self.assertIn(snippet, js)
        # Unit conversion factors between mA/kOhm and A/Ohm
        self.assertIn("idss: 0.001, rd: 1000, rs: 1000", js)
        self.assertIn("idss: 1000, rd: 0.001, rs: 0.001", js)

    def test_script_uses_dom_content_loaded_fallback(self):
        js = APP_JS.read_text(encoding="utf-8")
        self.assertIn('document.readyState === "loading"', js)
        self.assertIn('"DOMContentLoaded"', js)
        # Script must not depend on fetch/XHR so it also works from file://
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
