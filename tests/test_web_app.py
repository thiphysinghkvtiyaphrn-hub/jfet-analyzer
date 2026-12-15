import http.client
import threading
import unittest
from urllib.parse import urlencode

from src.web_app import (
    DEFAULT_VALUES,
    SI_VALUES,
    analyze_values,
    handle_post,
    make_server,
    render_page,
)


class TestWebAnalysis(unittest.TestCase):
    def test_j4_default_valid_with_plot(self):
        state = analyze_values(DEFAULT_VALUES, "ma")
        self.assertEqual(state["errors"], [])
        result = state["result"]
        self.assertIsNotNone(result)
        self.assertAlmostEqual(result["idq_display"], 2.0, places=6)
        self.assertAlmostEqual(result["vgsq"], -2.0, places=6)
        self.assertAlmostEqual(result["vdsq"], 9.0, places=6)
        self.assertEqual(result["status"], "VALID")
        self.assertTrue(state["plot_data_uri"].startswith("data:image/png;base64,"))

        page = render_page(state)
        self.assertIn("Lab 05 · JFET Analyzer", page)
        self.assertIn("2.000 mA", page)
        self.assertIn("-2.000 V", page)
        self.assertIn("9.000 V", page)
        self.assertIn("STATUS: VALID", page)
        self.assertIn("banner-active", page)
        self.assertIn(state["plot_data_uri"], page)

    def test_j5_warning_banner(self):
        state = analyze_values(dict(DEFAULT_VALUES, vdd="6"), "ma")
        self.assertEqual(state["errors"], [])
        result = state["result"]
        self.assertEqual(result["status"], "WARNING")
        self.assertAlmostEqual(result["vdsq"], 0.0, places=6)

        page = render_page(state)
        self.assertIn("STATUS: WARNING", page)
        self.assertIn("banner-warning", page)
        self.assertIn("outside saturation", page)

    def test_invalid_vp_shows_error_banner_and_keeps_values(self):
        state = analyze_values(dict(DEFAULT_VALUES, vp="4"), "ma")
        self.assertIsNone(state["result"])
        self.assertEqual(state["plot_data_uri"], "")
        self.assertTrue(any("VP must be < 0" in e for e in state["errors"]))

        page = render_page(state)
        self.assertIn("Invalid input", page)
        self.assertIn("banner-error", page)
        self.assertIn("VP must be &lt; 0", page)
        self.assertIn('value="4"', page)
        self.assertIn("No plot", page)
        self.assertIn("STATUS", page.replace("STATUS: VALID", ""))

    def test_non_numeric_and_missing_fields_reported(self):
        state = analyze_values(dict(DEFAULT_VALUES, idss="abc", rd=""), "ma")
        self.assertIsNone(state["result"])
        joined = " | ".join(state["errors"])
        self.assertIn("IDSS must be a number", joined)
        self.assertIn("RD is required", joined)

    def test_si_units_display_and_label(self):
        state = analyze_values(SI_VALUES, "si")
        self.assertEqual(state["errors"], [])
        result = state["result"]
        self.assertAlmostEqual(result["idq_display"], 0.002, places=9)
        self.assertAlmostEqual(result["vgsq"], -2.0, places=6)
        self.assertAlmostEqual(result["vdsq"], 9.0, places=6)
        self.assertEqual(result["current_label"], "ID (A)")
        self.assertEqual(result["status"], "VALID")

        page = render_page(state)
        self.assertIn("0.002000 A", page)
        self.assertIn("ID (A)", page)
        self.assertIn("A / Ω / V", page)
        self.assertNotIn("ID (mA)", page)

    def test_blank_vgs_min_starts_at_vp_and_clamps(self):
        state = analyze_values(dict(DEFAULT_VALUES, vgs_min="", vgs_max="1"), "ma")
        self.assertEqual(state["errors"], [])
        result = state["result"]
        self.assertAlmostEqual(result["lo"], -4.0)
        self.assertAlmostEqual(result["hi"], 0.0)
        self.assertTrue(result["clamped"])
        page = render_page(state)
        self.assertIn("note-inline", page)
        self.assertIn("clamped", page)

    def test_range_without_overlap_rejected(self):
        state = analyze_values(dict(DEFAULT_VALUES, vgs_min="1", vgs_max="2"), "ma")
        self.assertIsNone(state["result"])
        self.assertTrue(any("no overlap" in e for e in state["errors"]))

    def test_negative_steps_rejected(self):
        state = analyze_values(dict(DEFAULT_VALUES, steps="0"), "ma")
        self.assertIsNone(state["result"])
        self.assertTrue(any("Steps must be >= 1" in e for e in state["errors"]))

    def test_nan_rejected(self):
        state = analyze_values(dict(DEFAULT_VALUES, idss="nan"), "ma")
        self.assertIsNone(state["result"])
        self.assertTrue(any("finite" in e for e in state["errors"]))

    def test_unit_tabs_are_submit_buttons(self):
        page = render_page(analyze_values(DEFAULT_VALUES, "ma"))
        self.assertIn('form="analyze-form"', page)
        self.assertIn('id="analyze-form"', page)
        self.assertIn('name="switch_units" value="si"', page)
        self.assertIn('name="switch_units" value="ma"', page)
        self.assertIn('class="mode-tab is-active" name="switch_units" value="ma"', page)
        self.assertIn("VGS min = left end, VGS max = right end (V). Units convert automatically.", page)

    def test_handle_post_switches_ma_to_si_and_converts_values(self):
        form = dict(DEFAULT_VALUES, units="ma", switch_units="si")
        state = handle_post(form)
        self.assertEqual(state["units"], "si")
        self.assertEqual(state["errors"], [])
        self.assertEqual(state["values"]["idss"], "0.008")
        self.assertEqual(state["values"]["rd"], "2000")
        self.assertEqual(state["values"]["rs"], "1000")
        self.assertEqual(state["values"]["vdd"], "15")
        self.assertEqual(state["values"]["vgs_min"], "-4")
        result = state["result"]
        self.assertAlmostEqual(result["idq_display"], 0.002, places=9)
        self.assertAlmostEqual(result["vdsq"], 9.0, places=6)
        self.assertEqual(result["status"], "VALID")
        self.assertEqual(result["current_label"], "ID (A)")

        page = render_page(state)
        self.assertIn('value="0.008"', page)
        self.assertIn('value="2000"', page)
        self.assertIn("0.002000 A", page)
        self.assertIn("ID (A)", page)

    def test_handle_post_switches_si_to_ma(self):
        form = dict(SI_VALUES, units="si", switch_units="ma")
        state = handle_post(form)
        self.assertEqual(state["units"], "ma")
        self.assertEqual(state["values"]["idss"], "8")
        self.assertEqual(state["values"]["rd"], "2")
        self.assertEqual(state["values"]["rs"], "1")
        self.assertAlmostEqual(state["result"]["idq_display"], 2.0, places=6)
        self.assertEqual(state["result"]["current_label"], "ID (mA)")

    def test_handle_post_switch_with_invalid_values_keeps_errors(self):
        form = dict(DEFAULT_VALUES, vp="4", units="ma", switch_units="si")
        state = handle_post(form)
        self.assertEqual(state["units"], "si")
        self.assertIsNone(state["result"])
        self.assertTrue(any("VP must be < 0" in e for e in state["errors"]))
        # valid numeric fields are still converted
        self.assertEqual(state["values"]["idss"], "0.008")
        self.assertEqual(state["values"]["rd"], "2000")


class TestWebServer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = make_server("127.0.0.1", 0)
        cls.port = cls.server.server_address[1]
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=5)

    def _request(self, method, path, body=None, headers=None):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=20)
        try:
            conn.request(method, path, body=body, headers=headers or {})
            response = conn.getresponse()
            return response.status, response.getheader("Content-Type"), response.read()
        finally:
            conn.close()

    def test_get_home_auto_runs_defaults(self):
        status, content_type, body = self._request("GET", "/")
        text = body.decode("utf-8")
        self.assertEqual(status, 200)
        self.assertEqual(content_type, "text/html; charset=utf-8")
        self.assertIn("Lab 05 · JFET Analyzer", text)
        self.assertIn("2.000 mA", text)
        self.assertIn("STATUS: VALID", text)
        self.assertIn("data:image/png;base64,", text)

    def test_get_si_units(self):
        status, _, body = self._request("GET", "/?units=si")
        text = body.decode("utf-8")
        self.assertEqual(status, 200)
        self.assertIn("0.002000 A", text)
        self.assertIn("ID (A)", text)

    def test_static_css(self):
        status, content_type, body = self._request("GET", "/static/style.css")
        self.assertEqual(status, 200)
        self.assertIn("text/css", content_type)
        self.assertIn(b"--teal", body)

    def test_post_analyze_valid(self):
        payload = urlencode(dict(DEFAULT_VALUES, units="ma"))
        status, _, body = self._request(
            "POST",
            "/analyze",
            body=payload,
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )
        text = body.decode("utf-8")
        self.assertEqual(status, 200)
        self.assertIn("STATUS: VALID", text)
        self.assertIn("2.000 mA", text)

    def test_post_analyze_warning(self):
        payload = urlencode(dict(DEFAULT_VALUES, vdd="6", units="ma"))
        status, _, body = self._request(
            "POST",
            "/analyze",
            body=payload,
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )
        text = body.decode("utf-8")
        self.assertEqual(status, 200)
        self.assertIn("STATUS: WARNING", text)
        self.assertIn("0.000 V", text)

    def test_post_analyze_invalid(self):
        payload = urlencode(dict(DEFAULT_VALUES, vp="4", units="ma"))
        status, _, body = self._request(
            "POST",
            "/analyze",
            body=payload,
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )
        text = body.decode("utf-8")
        self.assertEqual(status, 200)
        self.assertIn("Invalid input", text)
        self.assertIn("VP must be &lt; 0", text)

    def test_post_analyze_si_units(self):
        payload = urlencode(dict(SI_VALUES, units="si"))
        status, _, body = self._request(
            "POST",
            "/analyze",
            body=payload,
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )
        text = body.decode("utf-8")
        self.assertEqual(status, 200)
        self.assertIn("0.002000 A", text)
        self.assertIn("ID (A)", text)

    def test_post_switch_units_button(self):
        # Simulates clicking the "A / Ω / V" tab while defaults are in mA/kΩ/V.
        payload = urlencode(dict(DEFAULT_VALUES, units="ma", switch_units="si"))
        status, _, body = self._request(
            "POST",
            "/analyze",
            body=payload,
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )
        text = body.decode("utf-8")
        self.assertEqual(status, 200)
        self.assertIn("0.002000 A", text)
        self.assertIn("ID (A)", text)
        self.assertIn('value="0.008"', text)
        self.assertIn('value="2000"', text)
        self.assertIn('value="1000"', text)
        self.assertIn("STATUS: VALID", text)

    def test_post_switch_back_to_ma(self):
        payload = urlencode(dict(SI_VALUES, units="si", switch_units="ma"))
        status, _, body = self._request(
            "POST",
            "/analyze",
            body=payload,
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )
        text = body.decode("utf-8")
        self.assertEqual(status, 200)
        self.assertIn("2.000 mA", text)
        self.assertIn("ID (mA)", text)
        self.assertIn('value="8"', text)
        self.assertIn('value="2"', text)

    def test_unknown_path_404(self):
        status, _, _ = self._request("GET", "/nope")
        self.assertEqual(status, 404)


if __name__ == "__main__":
    unittest.main()
