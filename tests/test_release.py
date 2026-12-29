from copy import deepcopy
from datetime import date
from pathlib import Path
import tempfile
import unittest

from commons_engine import DataError, Engine, UnsupportedOperation, encode, parse
from tools.production import ROOT, generate, verification


class ReleaseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.path = ROOT / "knowledge"
        cls.doc = parse((cls.path / "knowledge.json").read_bytes())
        cls.reader = Engine.open(cls.path)
        cls.ids = {r["label"]: r["id"] for r in cls.doc["records"]}

    def test_order_and_explanations(self):
        reverse = Engine(dict(self.doc, records=self.doc["records"][::-1]))
        for case in parse((self.path / "cases.json").read_bytes()):
            op = case["operation"]
            answer = reverse.run(op, **case["inputs"])
            self.assertEqual(case["expect"], {k: answer[k] for k in ("status", "value")})
            self.assertTrue(answer["trace"][0]["evidence"])
            self.assertEqual(answer["explanation"], self.doc["rules"]["operations"][op]["explanation"])

    def test_publication_not_effect(self):
        key = self.ids["RFC 7158"]
        self.assertIsNone(self.reader.run("effective", id=key, day=735300)["value"])
        self.assertIsNone(self.reader.run("verify", id=key, edition="7158", purpose="certify")["value"])
        self.assertEqual("invalid-date", self.reader.run("status", id=key, day=-1)["value"])
        with self.assertRaises(DataError):
            self.reader.run("status", id=key)
        with self.assertRaises(UnsupportedOperation):
            self.reader.run("conformance", id=key)

    def test_part_and_ambiguity(self):
        def resolve(name, part):
            return self.reader.run("resolve", issuer="RFC-Editor", designation=name,
                                   part=part, edition="", published="")
        self.assertEqual([self.ids["RFC 7234"]], resolve("HTTP/1.1", "5")["value"]["matched"])
        self.assertEqual(6, len(resolve("HTTP/1.1", "")["value"]["matched"]))
        self.assertEqual([dict(id=self.ids["RFC 8259"], field="part")], resolve("STD 90", "1")["unknown"])

    def test_same_day_and_later_reversal(self):
        day = date.fromisoformat("2015-04-14").toordinal()
        actual = self.reader.run("verified-on", base=self.ids["RFC 7159"], day=day)
        self.assertIn(self.ids["Erratum 4336 for RFC 7159"], actual["value"]["matched"])
        # Synthetic reversals cannot leak into real evidence.
        def action(value, when):
            return dict(value=value, scope=dict(date=when))
        statuses = [action("Verified", "2015-04-14"), action("Rejected", "2015-04-15")]
        self.assertTrue(verification(statuses, day))
        self.assertFalse(verification(statuses, day + 1))
        self.assertIsNone(verification(statuses + [action("Verified", "2015-04-15")], day + 1))

    def test_exact_bytes_and_version(self):
        with tempfile.TemporaryDirectory() as temp:
            other = Path(temp)
            generate(ROOT, other)
            for p in self.path.rglob("*"):
                if p.is_file():
                    self.assertEqual(p.read_bytes(), (other / p.relative_to(self.path)).read_bytes())
            (other / "catalog.json").write_bytes(b"{}")
            with self.assertRaises(DataError):
                Engine.open(other)
        with self.assertRaises(UnsupportedOperation):
            Engine(dict(self.doc, contract="software-commons/999.0"))

    def test_immutable_replay(self):
        revised = deepcopy(self.doc)
        target = next(r for r in revised["records"] if r["label"] == "RFC 7159")
        revised["edition"] = "1.0.1-test"
        target["facts"]["action-1"]["value"] = "Synthetic revision"
        later = Engine(revised)
        query = dict(id=target["id"], day=date(2018, 1, 1).toordinal())
        self.assertEqual("Synthetic revision", later.run("status", **query)["value"])
        self.assertEqual("Obsoleted", self.reader.run("status", **query)["value"])
        self.assertIsNone(later.identity["approval"])
        self.assertNotEqual(later.identity["sha256"], self.reader.identity["sha256"])
