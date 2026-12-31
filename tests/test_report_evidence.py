"""Trace all report targets without turning unrelated or unresolved rows into counts."""

from contextlib import redirect_stderr, redirect_stdout
from copy import deepcopy
from io import StringIO
import json
import unittest

from commons_engine import Engine, parse

from citation_reference import ROOT
from examples.lookup import DOCUMENT, main, summary
from examples.report_evidence import Inspection, report_evidence


class ReportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.reader, cls.files = Engine.open_product(ROOT / "knowledge", sha256=DOCUMENT)

    def read(self, edition, day, reader=None):
        return Inspection(reader or self.reader, self.files, "RFC-Editor", "RFC", edition, day)

    def test_report_inventory_and_date_boundary(self):
        for day, count in [("2026-05-27", 0), ("2026-05-28", 5)]:
            output = StringIO()
            with redirect_stdout(output):
                main([str(ROOT / "knowledge"), "--sha256", DOCUMENT, "--issuer", "RFC-Editor",
                      "--designation", "RFC", "--edition", "8259", "--as-of", day, "--report-evidence"])
            result = json.loads(output.getvalue())
            evidence = result["report_evidence"]
            self.assertEqual((evidence["base"], evidence["as_of"]), (result["id"], day))
            rows = {r["label"]["value"].split()[1]: r for r in evidence["reports"]}
            self.assertEqual(len(rows), 14)
            self.assertEqual(result["verified_count"], count)
            self.assertEqual(sum(r["group"] == "matched" for r in rows.values()), count)
            self.assertEqual(rows["5210"]["group"], "matched" if count else "excluded")
            self.assertEqual(rows["5853"]["group"], "excluded")
            for key, status in [("5210", "Verified"), ("5853", "Rejected"), ("7650", "Held for Document Update")]:
                row = rows[key]
                self.assertEqual(row["target"]["value"], result["id"])
                last = row["actions"][-1]
                self.assertEqual((last["value"], last["day"], last["through_cutoff"]),
                                 (status, "2026-05-28", count == 5))
                for entry in [row["label"], row["target"], *row["actions"]]:
                    self.assertTrue(entry["citations"])
                    self.assertEqual(entry["binding"]["revision"], 1)
                    for citation in entry["citations"]:
                        self.assertIn(key, citation["location"])
                        self.assertRegex(citation["sha256"], "^[0-9a-f]{64}$")

    def test_same_day_and_prior_to_report(self):
        for day, matched in [("2015-04-13", False), ("2015-04-14", True)]:
            rows = report_evidence(self.read("7159", day), self.files)["reports"]
            self.assertEqual(len(rows), 5)
            row, = [r for r in rows if "4336" in r["label"]["value"]]
            self.assertEqual(row["group"] == "matched", matched)
            self.assertCountEqual([a["value"] for a in row["actions"]], ["Reported", "Verified"])
            self.assertEqual([a["through_cutoff"] for a in row["actions"]], [matched] * 2)

    def test_undated_outside_and_ambiguous(self):
        run = Inspection(self.reader, self.files, "W3C", "XML 1.0", "5", "2026-05-28")
        row, = report_evidence(run, self.files)["reports"]
        self.assertEqual((row["group"], row["actions"]), ("unresolved", []))
        self.assertIsNone(summary(run.result, self.files)["verified_count"])
        for edition in ["", "7230"]:
            self.assertIsNone(report_evidence(self.read(edition, "2026-05-28"), self.files))

    def test_withdrawn_action_and_target(self):
        for key in ("c-eid5210-10", "c-eid5210-12"):
            doc = parse((ROOT / "knowledge/knowledge.json").read_bytes())
            doc["evidence"][key]["status"] = "withdrawn"
            reader = Engine(doc)
            if key.endswith("-12"):
                with self.assertRaisesRegex(ValueError, "verified-on has no usable value"):
                    self.read("8259", "2026-05-28", reader)
                continue
            run = self.read("8259", "2026-05-28", reader)
            self.assertEqual(run.calls["assemble"]["status"], "unresolved")
            view = summary(run.result, self.files, assembly_status=run.calls["assemble"]["status"])
            self.assertIsNone(view["verified_count"])
            self.assertIsNone(view["current_inspection_set"])
            self.assertEqual(len(view["undated_or_disputed"]), 1)

    def test_conflicting_or_unknown_filter_cannot_supply_count(self):
        run = self.read("8259", "2026-05-28")
        for status in ("conflicting", "unresolved", "unexpected"):
            self.assertIsNone(summary(dict(run.result, report_status=status), self.files)["verified_count"])

    def test_malformed_membership_and_different_claim(self):
        run = self.read("4627", "2026-05-28")
        trace = report_evidence(run, self.files)
        self.assertEqual(len(trace["reports"]), 2)
        uid = trace["reports"][0]["id"]
        saved = deepcopy(run.calls["verified-on"]["value"])
        run.calls["verified-on"]["value"]["excluded"].append(uid)
        with self.assertRaisesRegex(ValueError, "inconsistent dated filter"):
            report_evidence(run, self.files)
        run.calls["verified-on"]["value"] = saved
        catalog = parse(self.files["catalog.json"])
        catalog["entities"][uid]["label"][0]["binding"]["revision"] += 1
        with self.assertRaisesRegex(ValueError, "catalog and claim disagree"):
            report_evidence(run, dict(self.files, **{"catalog.json": json.dumps(catalog).encode()}))

    def test_cannot_combine_views(self):
        with redirect_stderr(StringIO()), self.assertRaises(SystemExit) as error:
            main(["knowledge", "--sha256", DOCUMENT, "--issuer", "RFC-Editor", "--designation", "RFC",
                  "--edition", "8259", "--as-of", "2026-05-28", "--full", "--report-evidence"])
        self.assertEqual(error.exception.code, 2)
