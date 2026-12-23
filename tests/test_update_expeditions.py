#!/usr/bin/env python3
"""Tests for scripts/update_expeditions.py (stdlib unittest, no network).

Run: python3 -m unittest discover -s tests
"""

import json
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import update_expeditions as upd  # noqa: E402

# Synthetic NG3K-like table: active today, starting today, ending today,
# expired, future, prefix-only callsigns, TBA, entity aliases.
FIXTURE_HTML = """
<html><body><table>
<tr><th>Start Date</th><th>End Date</th><th>DXCC Entity</th><th>Call</th>
<th>QSL via</th><th>Reported by</th><th>Info</th></tr>
<tr><td colspan="7"><b>December</b></td></tr>
<tr><td>2026 Nov08</td><td>2026 Dec29</td><td>Uganda</td>
<td>5X7W [spots]</td><td>LoTW</td><td>TDDX</td><td>By SM0HPL; 80-10m</td></tr>
<tr><td>2026 Dec23</td><td>2027 Jan06</td><td>Tanzania</td>
<td>5H1RK [spots]</td><td>LoTW</td><td>DXW.Net</td>
<td>By SP3RK fm Bwejuu, Unguja I (IOTA AF-032) Zanzibar I; QRP</td></tr>
<tr><td>2026 Dec14</td><td>2026 Dec23</td><td>St Helena</td>
<td>ZD7LC [spots]</td><td>LoTW</td><td>TDDX</td><td>By ZR6LC</td></tr>
<tr><td>2026 Dec08</td><td>2026 Dec22</td><td>Sierra Leone</td>
<td>9L1BXU [spots]</td><td>G7BXU</td><td>TDDX</td><td>Expired yesterday</td></tr>
<tr><td>2026 Dec26</td><td>2027 Jan01</td><td>Fiji</td>
<td>3D2GE [spots]</td><td>OE3GEA</td><td>DXW.Net</td><td>Future</td></tr>
<tr><td>2026 Dec22</td><td>2027 Jan03</td><td>Canary Is</td>
<td>EA8</td><td>QSL World</td><td>TDDX</td>
<td>By M9WHU as EA8/M9WHU fm Fuerteventura I; HF</td></tr>
<tr><td>2026 Dec28</td><td>2027 Jan08</td><td>Seychelles</td>
<td>S79</td><td>LoTW</td><td>DXW.Net</td>
<td>By OK2ZA OK6DJ as S79/OL1T; future, prefix only</td></tr>
<tr><td>2026 Dec17</td><td>2026 Dec26</td><td>Sri Lanka</td>
<td>4S6</td><td>OE3GEA</td><td>DXW.Net</td>
<td>By OE3GEA as TBA; HF; CW</td></tr>
<tr><td>2026 Nov26</td><td>2027 Jan06</td><td>Falkland Is</td>
<td>VP8TAB [spots]</td><td>VP8TAB</td><td>425DXN</td><td>By MW0DST</td></tr>
<tr><td>2026 Nov21</td><td>2026 Dec31</td><td>Cambodia</td>
<td>XU7O [spots]</td><td>DL4WK</td><td>TDDX</td><td>By DL7BO</td></tr>
<tr><td>2026 Nov28</td><td>2027 Jan31</td><td>Mozambique</td>
<td>C93PA [spots]</td><td>LoTW</td><td>TDDX</td><td>By PA5X</td></tr>
<tr><td>2026 Dec29</td><td>2027 Jan03</td><td>Marianas</td>
<td>KH0</td><td>LoTW</td><td>OPDX</td>
<td>By AJ6VJ as KH0/AJ6VJ fm Saipan I; future</td></tr>
</table></body></html>
"""

TODAY = date(2026, 12, 23)


class ParserTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.coords = upd.load_coords(ROOT / "index.html")
        cls.operations, cls.warnings = upd.parse_ng3k(FIXTURE_HTML)

    def active(self, overrides=(), today=TODAY):
        active, _ = upd.build_active(self.operations, list(overrides),
                                     self.coords, today)
        return {e["callsign"]: e for e in active}

    def test_only_active_today(self):
        calls = set(self.active())
        # Starts today and ends today both count as active.
        self.assertEqual(calls, {"5X7W", "5H1RK", "ZD7LC", "EA8/M9WHU",
                                 "VP8TAB", "XU7O", "C93PA"})
        self.assertNotIn("9L1BXU", calls)   # ended yesterday
        self.assertNotIn("3D2GE", calls)    # starts in the future
        self.assertNotIn("S79/OL1T", calls)
        self.assertNotIn("KH0/AJ6VJ", calls)

    def test_enters_on_start_and_leaves_after_end(self):
        self.assertNotIn("5H1RK", self.active(today=date(2026, 12, 22)))
        self.assertIn("ZD7LC", self.active(today=date(2026, 12, 23)))
        self.assertNotIn("ZD7LC", self.active(today=date(2026, 12, 24)))

    def test_prefix_only_callsign_from_notes(self):
        entry = self.active()["EA8/M9WHU"]
        self.assertEqual(entry["entity"], "Canary Islands")
        self.assertEqual(entry["endDate"], "2027-01-03")

    def test_tba_skipped_with_warning(self):
        self.assertTrue(any("TBA" in w for w in self.warnings))

    def test_entity_aliases_and_zanzibar(self):
        active = self.active()
        self.assertEqual(active["VP8TAB"]["entity"], "Falkland Islands")
        self.assertEqual(active["ZD7LC"]["entity"], "Saint Helena")
        self.assertEqual(active["5H1RK"]["entity"], "Tanzania (Zanzibar)")
        self.assertAlmostEqual(active["5H1RK"]["lat"], -6.16, places=2)

    def test_override_date_window_and_precedence(self):
        overrides = [
            {"callsign": "6W1RD", "entity": "Senegal",
             "start": date(2027, 1, 4), "end": date(2027, 1, 15),
             "lat": 14.4, "lon": -14.5, "source": "override"},
            {"callsign": "5X7W", "entity": "Uganda (override)",
             "start": date(2026, 11, 8), "end": date(2026, 12, 29),
             "lat": 0.3, "lon": 32.6, "source": "override"},
        ]
        active = self.active(overrides)
        self.assertNotIn("6W1RD", active)  # future override stays out
        self.assertEqual(active["5X7W"]["entity"], "Uganda (override)")
        later = self.active(overrides, today=date(2027, 1, 4))
        self.assertIn("6W1RD", later)

    def test_broken_page_refused(self):
        with self.assertRaises(upd.UpdateError):
            upd.parse_ng3k("<html><body>not a calendar</body></html>")

    def test_validation_refuses_empty_or_suspicious(self):
        with self.assertRaises(upd.UpdateError):
            upd.validate([], TODAY)
        entry = {"callsign": "5X7W", "entity": "Uganda",
                 "endDate": "2026-12-29", "lat": 0.3, "lon": 32.6}
        with self.assertRaises(upd.UpdateError):
            upd.validate([entry, dict(entry), dict(entry)], TODAY)


class CliTests(unittest.TestCase):
    def test_failure_leaves_existing_json_untouched(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            bad_html = tmp / "bad.html"
            bad_html.write_text("<html>oops</html>", encoding="utf-8")
            output = tmp / "expeditions.json"
            original = '{"updated": "keep-me", "expeditions": []}\n'
            output.write_text(original, encoding="utf-8")
            rc = upd.main(["--date", "2026-12-23",
                           "--input-html", str(bad_html),
                           "--output", str(output)])
            self.assertEqual(rc, 1)
            self.assertEqual(output.read_text(encoding="utf-8"), original)

    def test_cli_writes_active_list(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            fixture = tmp / "ng3k.html"
            fixture.write_text(FIXTURE_HTML, encoding="utf-8")
            overrides = tmp / "overrides.json"
            overrides.write_text(json.dumps({"expeditions": []}),
                                 encoding="utf-8")
            output = tmp / "expeditions.json"
            rc = upd.main(["--date", "2026-12-23",
                           "--input-html", str(fixture),
                           "--overrides", str(overrides),
                           "--output", str(output)])
            self.assertEqual(rc, 0)
            payload = json.loads(output.read_text(encoding="utf-8"))
            self.assertEqual(payload["updated"], "2026-12-23")
            calls = [e["callsign"] for e in payload["expeditions"]]
            self.assertIn("5H1RK", calls)
            self.assertNotIn("9L1BXU", calls)


if __name__ == "__main__":
    unittest.main()
