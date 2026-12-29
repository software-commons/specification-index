"""Compare the public product and offline client with independently frozen expectations."""
import unittest

from commons_engine import Engine, parse
from examples.offline import inspect, verified_on
from citation_reference import BASE, CAT, HTTP, INVALID, REPORTS, ROOT, citation, combinations, oracle, values


class CitationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = ROOT / "knowledge"
        cls.engine, cls.files = Engine.open_product(root, sha256="afdfc11af535e87409ed3c617a4b8f53c8b3db8b08b36c70e21734184f9e5497")
        doc = parse((root / "knowledge.json").read_bytes())
        cls.reverse = Engine(dict(doc, records=doc["records"][::-1]))

    def test_catalog_product(self):
        count = 0
        for query in combinations():
            expected = oracle(query)
            for engine in (self.engine, self.reverse):
                actual = engine.run("resolve", **query)
                self.assertEqual(expected, {k: actual[k] for k in expected}, query)
                self.assertEqual(set(expected["value"]["unresolved"]),
                                 {row["id"] for row in actual["unknown"]}, query)
            count += 1
        self.assertEqual((count, len(CAT)), (1202, 74))

    def test_six_parts(self):
        for index, key in enumerate(HTTP, 1):
            for engine in (self.engine, self.reverse):
                query = citation(index)
                direct = engine.run("resolve", **query)
                result = inspect(engine, self.files, **query, as_of="2014-06-06")
                self.assertEqual(result["resolution"], direct)
                self.assertEqual(direct["status"], "unqualified")
                self.assertEqual(direct["value"]["matched"], [key])
                self.assertFalse(direct["value"]["unresolved"])
                self.assertIn("known mismatch", direct["explanation"])
                self.assertEqual((result["id"], result["status"]), (key, "Published"))
                self.assertIsNone(result["verified_then"])
                for field in ("issuer", "designation", "part", "published"):
                    binding = CAT[key][field][0]["binding"]
                    ref = binding["id"]
                    self.assertEqual(direct["trace"][0]["evidence"][ref]["status"], "supported")
                    self.assertEqual(result["evidence"][ref]["revision"], binding["revision"])
                    self.assertTrue(result["evidence"][ref]["citations"])

    def test_withhold(self):
        for query in (dict(citation(1), edition="7231"), dict(citation("")),
                      dict(citation(1), designation="STD 90", published=""),
                      dict(citation(""), issuer="WHATWG", designation="HTML")):
            result = inspect(self.engine, self.files, **query, as_of="2026-05-28")
            self.assertNotIn("id", result)
            self.assertEqual(result["candidates"], oracle(query)["value"])
        self.assertEqual(6, len(oracle(citation(""))["value"]["matched"]))

    def test_report_domain(self):
        targets = set().union(*(values(row, "targets") for row in CAT.values()))
        self.assertEqual(len(targets), 8)
        for base in set(INVALID) | (CAT.keys() - targets):
            response = self.engine.run("verified-on", base=base, day=739764)
            self.assertEqual(response["status"], "unresolved")
            self.assertEqual(response["value"]["unresolved"], sorted(CAT))
            with self.assertRaises(ValueError):
                verified_on(self.engine, base, "2026-05-28")
        for base in targets:
            answer = verified_on(self.engine, base, "2026-05-28")
            reversed_answer = self.reverse.run("verified-on", base=base, day=739764)
            for key in ("status", "value", "unknown", "explanation", "operation_sha256"):
                self.assertEqual(answer[key], reversed_answer[key])
            self.assertEqual(answer["trace"][0]["evidence"], reversed_answer["trace"][0]["evidence"])
            if base not in {BASE, "3103489906ed46949e4811a1eb3b58df", "70448cc8a23f400683ed28788580c19f"}:
                self.assertEqual(answer["status"], "unresolved")
                self.assertEqual(len(answer["value"]["unresolved"]), 1)

    def test_history(self):
        def at(edition, date):
            return inspect(self.engine, self.files, "RFC-Editor", "RFC", edition, date)
        self.assertEqual(at("7159", "2018-01-01")["status"], "Obsoleted")
        self.assertEqual(at("7230", "2022-06-06")["status"], "Partial replacement")
        earlier = at("8259", "2026-05-27")
        later = at("8259", "2026-05-28")
        self.assertEqual(earlier["verified_then"], [])
        self.assertEqual(earlier["report_status"], "unqualified")
        self.assertEqual(earlier["current_inspection_set"], later["current_inspection_set"])
        self.assertEqual(set(later["verified_then"]), set(earlier["current_inspection_set"]) - {BASE})
        self.assertEqual({CAT[k]["edition"][0]["value"] for k in later["verified_then"]}, REPORTS)
        self.assertEqual(verified_on(self.engine, BASE, "2026-05-28")["value"]["matched"],
                         later["verified_then"])
