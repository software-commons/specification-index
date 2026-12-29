import copy
from datetime import date
from pathlib import Path
import tempfile
import unittest

from commons_engine import Engine, DataError, UnsupportedOperation, encode, parse
from jsonschema import ValidationError

from tools.fixture import ROOT, compile_fixture, load, write_package


class TestFixture(unittest.TestCase):
    def setUp(self):
        self.rows = load(ROOT / "tests/fixtures/entities")
        self.doc = compile_fixture(self.rows)
        self.engine = Engine(self.doc)
        self.old, self.current, self.correction, self.integrated, self.other, self.disputed = (
            row["id"] for row in self.rows
        )

    def test_cases(self):
        cases = parse((ROOT / "tests/cases.json").read_bytes())
        for case in cases:
            with self.subTest(operation=case["operation"], category=case["case"]):
                answer = self.engine.run(case["operation"], **case["inputs"])
                self.assertEqual(case["expect"], {k: answer[k] for k in ("status", "value")})
                self.assertTrue(answer["trace"][0]["evidence"])
                self.assertTrue(answer["explanation"])

    def test_time(self):
        for key, day, expected in [
            (self.old, "2019-12-31", "unpublished"),
            (self.old, "2020-01-01", "published"),
            (self.old, "2021-12-31", "effective"),
            (self.old, "2022-01-01", "withdrawn"),
            (self.old, "2022-01-02", "withdrawn"),
            (self.integrated, "2021-05-01", "indeterminate"),
            (self.integrated, "2022-01-01", "effective"),
            (self.other, "2022-01-01", None),
        ]:
            result = self.engine.run("status", id=key, day=date.fromisoformat(day).toordinal())
            self.assertEqual(expected, result["value"])
            if expected is None:
                self.assertEqual("unresolved", result["status"])

    def test_replay_and_extension(self):
        before = encode(self.rows[1])
        self.rows[0].update(label="Retired", aliases=["Old"], withdrawn="2023-01-01")
        self.rows.append(dict(self.rows[1], id="a" * 32, issuer="C", label="New", relations={}))
        changed = compile_fixture(self.rows)
        ops = changed["rules"]["operations"]
        ops["successors-test"] = dict(ops["updates"], relation="incorporates",
                                      explanation="Inspect incorporations.")
        latest = Engine(changed)
        self.assertEqual(before, encode(self.rows[1]))
        self.assertEqual("effective", latest.run("status", id="Old", day=738156)["value"])
        self.assertEqual("withdrawn", self.engine.run("status", id=self.old, day=738156)["value"])
        self.assertEqual(self.correction, latest.run("successors-test", id=self.integrated)["value"][0]["link"]["id"])
        args = dict(designation="X", edition="1", part="1", published="2020-01-01")
        for reader in (self.engine, latest):
            self.assertEqual([self.old], reader.run("resolve", issuer="A", **args)["value"]["matched"])
        self.assertEqual(["a" * 32], latest.run("resolve", issuer="C", **dict(args, edition="2"))["value"]["matched"])

    def test_invalid_records(self):
        for patch in (dict(id=self.current), dict(published="2021-02-29"),
                      dict(relations={"replaces": ["0" * 32]}),
                      dict(relations={"partially-replaces": [self.current]}),
                      dict(relations={"incorporates": [self.current]}), dict(kind="erratum")):
            with self.subTest(patch=patch), self.assertRaises((ValueError, ValidationError)):
                compile_fixture([dict(self.rows[0], **patch), *self.rows[1:]])
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / "bad.json").write_bytes(encode(self.rows[0]))
            with self.assertRaisesRegex(ValueError, "shard"):
                load(Path(folder))

    def test_bad_input(self):
        for day in (0, date.max.toordinal() + 1):
            self.assertEqual("invalid-date", self.engine.run("status", id=self.current, day=day)["value"])
        with self.assertRaises(DataError):
            self.engine.run("status", id=self.old, day=True)
        with self.assertRaises(DataError):
            self.engine.run("resolve", issuer="A")
        with self.assertRaises(UnsupportedOperation):
            self.engine.run("certify", id=self.current)
        bad = copy.deepcopy(self.doc)
        bad["records"][0]["facts"]["issuer"]["evidence"] = ["absent"]
        with self.assertRaises(DataError):
            Engine(bad)

    def test_reproducible_read_only(self):
        with tempfile.TemporaryDirectory() as folder:
            a, b = Path(folder) / "a", Path(folder) / "b"
            write_package(a, self.rows)
            write_package(b, self.rows[::-1])
            def contents(path):
                return {p.name: p.read_bytes() for p in path.iterdir()}
            initial = contents(a)
            self.assertEqual(initial, contents(b))
            Engine.open(a).run("assemble", id=self.current)
            self.assertEqual(initial, contents(a))
            with self.assertRaises(DataError):
                Engine.open(a, sha256="0" * 64)
            (a / "records.json").write_bytes(b"[]")
            with self.assertRaises(DataError):
                Engine.open(a)
