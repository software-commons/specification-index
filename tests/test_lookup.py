"""Exercise the single-citation command against the pinned offline package."""
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from unittest.mock import patch
import json
import unittest

from commons_engine import Engine
from examples.lookup import main, summary
from examples.offline import inspect
from citation_reference import BASE, HTTP, REPORTS, ROOT


PIN = "afdfc11af535e87409ed3c617a4b8f53c8b3db8b08b36c70e21734184f9e5497"


class LookupTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.reader, cls.files = Engine.open_product(ROOT / "knowledge", sha256=PIN)

    def call(self, *options, pin=PIN):
        output = StringIO()
        with redirect_stdout(output):
            main([str(ROOT / "knowledge"), "--sha256", pin, "--issuer", "RFC-Editor",
                  "--designation", "RFC", *options])
        return json.loads(output.getvalue())

    def test_historical_counts_and_full_response(self):
        args = ("--edition", "8259", "--as-of")
        earlier = self.call(*args, "2026-05-27")
        later = self.call(*args, "2026-05-28")
        self.assertEqual((earlier["verified_count"], later["verified_count"]), (0, 5))
        self.assertEqual(earlier["current_inspection_set"], later["current_inspection_set"])
        self.assertEqual(earlier["id"], BASE)
        self.assertEqual(earlier["matched"], [dict(id=BASE, label="RFC 8259")])
        self.assertEqual({row["label"] for row in later["verified_then"]},
                         {f"Erratum {key} for RFC 8259" for key in REPORTS})
        self.assertIsNone(later["effective"])
        self.assertEqual(later["qualification"], "unqualified")
        self.assertEqual(later["identity"]["sha256"], PIN)
        self.assertIsNone(later["identity"]["approval"])
        full = inspect(self.reader, self.files, "RFC-Editor", "RFC", "8259", "2026-05-28")
        self.assertEqual(self.call(*args, "2026-05-28", "--full"), full)

    def test_counts_withheld(self):
        xml = summary(inspect(self.reader, self.files, "W3C", "XML 1.0", "5", "2026-05-28"),
                      self.files)
        self.assertEqual(xml["report_scope"], "selected-target")
        self.assertEqual(xml["report_status"], "unresolved")
        self.assertEqual(len(xml["undated_or_disputed"]), 1)
        self.assertIsNone(xml["verified_count"])
        http = self.call("--published", "2014-06-06", "--part", "1", "--as-of", "2022-06-06")
        self.assertEqual(http["id"], HTTP[0])
        self.assertEqual(http["status"], "Partial replacement")
        self.assertEqual(http["report_scope"], "outside-report-inventory")
        self.assertIsNone(http["verified_then"])
        self.assertIsNone(http["verified_count"])

    def test_no_implicit_choice(self):
        series = self.call("--published", "2014-06-06", "--as-of", "2014-06-06")
        self.assertEqual({row["id"] for row in series["matched"]}, set(HTTP))
        empty = self.call("--part", "1", "--edition", "7231", "--as-of", "2014-06-06")
        self.assertEqual((empty["matched"], empty["unresolved"]), ([], []))
        gap = summary(inspect(self.reader, self.files, "RFC-Editor", "STD 90", "",
                              "2014-06-06", part="1"), self.files)
        self.assertEqual(gap["unresolved"], [dict(id=BASE, label="RFC 8259")])
        self.assertEqual(empty["request"], dict(issuer="RFC-Editor", designation="RFC",
                                                edition="7231", part="1", published=None,
                                                as_of="2014-06-06"))
        for view in (series, empty, gap):
            self.assertNotIn("id", view)
            self.assertNotIn("verified_count", view)

    def test_bad_date_or_digest(self):
        for args, pin in [(("--as-of", "2026-02-29"), PIN),
                          (("--as-of", "2026-05-27", "--issuer", " "), PIN),
                          (("--as-of", "2026-05-27", "--published", "20140606"), PIN),
                          (("--as-of", "2026-05-27"), "0" * 64)]:
            with self.subTest(args=args, pin=pin), redirect_stderr(StringIO()):
                with self.assertRaises(SystemExit) as raised:
                    self.call(*args, pin=pin)
                self.assertEqual(raised.exception.code, 2)

    def test_reader_pin(self):
        with patch("examples.lookup.VERSION", "different"), redirect_stderr(StringIO()):
            with self.assertRaises(SystemExit) as raised:
                self.call("--edition", "8259", "--as-of", "2026-05-27")
            self.assertEqual(raised.exception.code, 2)
