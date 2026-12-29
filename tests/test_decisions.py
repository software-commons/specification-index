"""Check exported records against the independently recorded review digests."""
from hashlib import sha256
import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
RESEARCH = ROOT / "research"
SCES = ROOT / "sces"


def fingerprint(path):
    return sha256(path.read_bytes()).hexdigest()


class Decisions(unittest.TestCase):
    def test_provenance(self):
        self.assertEqual(fingerprint(RESEARCH / "challenge.json"),
                         "8293b16c4fd060a244dab8e906fa65de029dbf26925b18f706c40d99ce4aa78c")
        selected = json.loads((SCES / "publication.json").read_bytes())["claims"]
        reviewed = []
        for note, matrix, expected, trace in [
            ("independent", "claim-matrix", "a1b52a1497e484a1006b4d2856c7fa4dd6326894dabe20d3c001d045e20b584e", "scientific"),
            ("supplemental", "extra-matrix", "0933c83e674d1734748476add1581085f36a3e69427e906076d7ec3171355229", "extra-scientific"),
        ]:
            decision = RESEARCH / (note + ".json")
            self.assertEqual(fingerprint(decision), expected)
            record = json.loads(decision.read_bytes())
            self.assertFalse(record["failed"])
            bindings = RESEARCH / (matrix + ".json")
            self.assertEqual(fingerprint(bindings), record["matrix_sha256"])
            receipts = SCES / "artifacts" / (trace + ".jsonl")
            self.assertEqual(fingerprint(receipts), record["trace_sha256"])
            for name, checksum in record["sources"].items():
                self.assertEqual(fingerprint(SCES / "records/source" / (name + "--1.json")), checksum)
            members = json.loads(bindings.read_bytes())
            self.assertCountEqual(record["supported"], [item["sha256"] for item in members])
            for item in members:
                claim = item["claim"]
                self.assertEqual(fingerprint(SCES / "records/claim" / f"{claim['id']}--{claim['revision']}.json"),
                                 item["sha256"])
                reviewed.append(claim)
                for _, edge, _ in item["dependencies"]:
                    finding = record["assessments"][edge["id"]]
                    self.assertEqual(finding["outcome"], "supports")
                    self.assertEqual(set(finding["checks"]),
                                     {"authenticity", "integrity", "relevance", "interpretation",
                                      "applicability", "contradiction"})
                    self.assertTrue(all(v is True for v in finding["checks"].values()))
        self.assertEqual(sorted(reviewed, key=lambda x: x["id"]), selected)

    def test_reviewed_payload(self):
        folder = RESEARCH / "acceptance"
        for name, digest in {
            "decision.md": "d7ec1904917a0b854e16b56bc3ad6b829844e564985fe52109014f65c2642e66",
            "proof.json": "b3320505c0e3ac24a5a8f97b41741fbe794a95f698c0dd2392eea9c4dd25a9c4",
            "receipts.jsonl": "1b2c1479dbab6bcec9860fc1f2077e5c31ac9da9163c5ead40f730ebfc96c3d7",
        }.items():
            self.assertEqual(fingerprint(folder / name), digest)
        reviewed = json.loads((folder / "proof.json").read_bytes())["artifacts"]
        actual = {p.relative_to(ROOT).as_posix(): fingerprint(p)
                  for p in (ROOT / "knowledge").rglob("*") if p.is_file()}
        changed = {"knowledge/knowledge.json", "knowledge/cases.json", "knowledge/method.md"}
        self.assertEqual(set(actual), set(reviewed))
        self.assertEqual({k for k in actual if actual[k] != reviewed[k]}, changed)
        self.assertEqual(actual, json.loads((RESEARCH / "citation-artifacts.json").read_bytes()))

    def test_citation_review(self):
        folder = RESEARCH / "citation"
        decision = folder / "decision.json"
        self.assertEqual(fingerprint(decision),
                         "c194966fd21aec73743bab5ec55f4773c62520c7cd2b1850becca56c4501da01")
        record = json.loads(decision.read_bytes())
        client = (ROOT / "examples/offline.py").read_text(encoding="utf8")
        self.assertEqual(sha256(client.replace("\n", "\r\n").encode()).hexdigest(), record["offline"])
        self.assertEqual(fingerprint(ROOT / "knowledge/knowledge.json"), record["knowledge"])
        for name in ("inspection.jsonl", "bindings.json", "reports.json", "oracle.json"):
            self.assertEqual(fingerprint(folder / name), record["evidence"][name])
        for name in ("scope.json",):
            self.assertEqual(fingerprint(folder / name), record["files"][name])
