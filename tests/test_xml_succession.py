"""Keep the SI-1 edition 1 coverage warning distinct from a replacement finding."""
from contextlib import redirect_stdout
from io import StringIO
import json
import unittest

from commons_engine import Engine
from citation_reference import ROOT
from examples.lookup import main, summary
from examples.offline import inspect


PIN = "afdfc11af535e87409ed3c617a4b8f53c8b3db8b08b36c70e21734184f9e5497"
FIRST = "1d964bfd18ee46eb877b6a56d13ecfe4"
SECOND = "737757f0706449d8924670b13dd48f1f"
REGISTER = "6b0292895ef04c24b6533b98fe2716db"


class XmlSuccessionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.reader, cls.files = Engine.open_product(ROOT / "knowledge", sha256=PIN)

    def lookup(self, *options):
        output = StringIO()
        with redirect_stdout(output):
            main([str(ROOT / "knowledge"), "--sha256", PIN, "--issuer", "W3C",
                  "--designation", "XML 1.0", "--as-of", "2000-10-06", *options])
        return json.loads(output.getvalue())

    def test_register_incorporation_is_distinct_from_edition_succession(self):
        for op, uid in [("successors", FIRST), ("replaces", SECOND)]:
            result = self.reader.run(op, id=uid)
            self.assertEqual((result["status"], result["value"]), ("unqualified", []))
        for op, uid, claim in [("reports", FIRST, "c-xmlerrone-8"),
                               ("incorporates", SECOND, "c-xmltwo-10")]:
            link, = self.reader.run(op, id=uid)["value"]
            self.assertTrue(link["resolved"])
            self.assertEqual(link["link"], dict(id=REGISTER, relation=op, evidence=[claim]))
        comparison = self.reader.run("compare", left=FIRST, right=SECOND)["value"]
        self.assertEqual(comparison["last-action"],
                         dict(left="Recommendation", right="Recommendation", equal=True))
        self.assertFalse(comparison["edition"]["equal"])

    def test_last_action_across_second_publication(self):
        # c-xmlone-9/1 is dated 1998-02-10. c-xmltwo-8/1 dates edition 2 only.
        for day in ("2000-10-05", "2000-10-06", "2000-10-07", "2026-12-29"):
            with self.subTest(day=day):
                raw = inspect(self.reader, self.files, "W3C", "XML 1.0", "1", day)
                self.assertEqual(raw["evidence"]["c-xmlone-9"]["revision"], 1)
                view = summary(raw, self.files)
                self.assertEqual((view["id"], view["status"], view["qualification"]),
                                 (FIRST, "Recommendation", "unqualified"))
                self.assertIn("current standing", view["status_note"])
                self.assertIn("empty successor list", view["status_note"])
                self.assertIsNone(view["effective"])
                self.assertEqual(view["report_status"], "unresolved")
                self.assertIsNone(view["verified_count"])

    def test_warning_follows_resolved_identity_only(self):
        by_edition = self.lookup("--edition", "1")
        by_date = self.lookup("--published", "1998-02-10", "--report-evidence")
        self.assertEqual(by_edition["status_note"], by_date["status_note"])
        report, = by_date["report_evidence"]["reports"]
        self.assertEqual((report["id"], report["group"]), (REGISTER, "unresolved"))
        self.assertNotIn("status_note", self.lookup())
        self.assertNotIn("status_note", self.lookup("--edition", "2"))
        raw = inspect(self.reader, self.files, "W3C", "XML 1.0", "1", "2000-10-06")
        self.assertEqual(self.lookup("--edition", "1", "--full"), raw)
        other = dict(raw, identity=dict(raw["identity"], sha256="0" * 64))
        self.assertNotIn("status_note", summary(other, self.files))
        other["resolution"] = dict(raw["resolution"], identity=other["identity"])
        self.assertNotIn("status_note", summary(other, self.files))
