"""In-memory test doubles for already validated SCES fields. Never research inputs."""
from pathlib import Path
import tempfile
import unittest

from commons_engine import digest, encode, parse

from tools.registry import project


class RegistryTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.claims = self.root / "sces/records/claim"
        self.claims.mkdir(parents=True)
        self.selection = []
        self.first = "1" * 32
        self.second = "2" * 32
        self.old = self.entity(self.first, "one")
        self.new = self.entity(self.second, "two", self.first)

    def entity(self, key, edition, replaces=None):
        fields = {
            "label": ("identity", "Document " + edition),
            "kind": ("identity", "edition"),
            "designation": ("identity", "Example"),
            "edition": ("identity", edition),
            "issuer": ("authority", "A"),
            "locator": ("availability", "https://example.invalid/" + edition),
            "rights": ("availability", "metadata only"),
            "boundary": ("availability", "catalog"),
        }
        if replaces:
            fields["replaces"] = ("lineage", replaces)
        bindings = []
        for field, (group, value) in fields.items():
            ref = dict(kind="claim", id=edition + "-" + field, revision=1)
            self.selection.append(ref)
            scope = dict(issuer="A", edition=edition, field=field, manifestation="web")
            if replaces and field == "replaces":
                scope["target"] = replaces
            data = encode(dict(**ref, subject="spec-" + key, predicate=group, scope=scope,
                               category="documented", polarity="affirmative", value=value,
                               conditions=[], limitations=["synthetic"], modality="descriptive"))
            (self.claims / (ref["id"] + "--1.json")).write_bytes(data)
            bindings.append(dict(field=field, id=ref["id"], revision=1, sha256=digest(data)))
        path = self.root / "registry/entities" / key[:2] / (key + ".json")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(encode(dict(id=key, kind="edition", label="Document " + edition, bindings=bindings)))
        return path

    def test_inverse_and_stability(self):
        before = self.old.read_bytes()
        view = project(self.root, self.selection)
        self.assertEqual(self.second, view["incoming"][self.first][0]["source"])
        self.assertEqual(["synthetic"], view["entities"][self.first]["label"][0]["limitations"])
        self.assertEqual(encode(view), encode(project(self.root, self.selection[::-1])))
        self.assertEqual(before, self.old.read_bytes())

    def test_selection(self):
        with self.assertRaisesRegex(ValueError, "unselected"):
            project(self.root, self.selection[1:])
        self.selection[0]["revision"] += 1
        with self.assertRaisesRegex(ValueError, "unselected"):
            project(self.root, self.selection)

    def test_claim_bytes(self):
        name = self.claims / "one-label--1.json"
        name.write_bytes(name.read_bytes() + b" ")
        with self.assertRaisesRegex(ValueError, "stale binding"):
            project(self.root, self.selection)

    def test_subject_substitution(self):
        new = parse(self.new.read_bytes())
        new["bindings"][0] = parse(self.old.read_bytes())["bindings"][0]
        self.new.write_bytes(encode(new))
        with self.assertRaisesRegex(ValueError, "wrong claim identity"):
            project(self.root, self.selection)

    def test_wrong_scope(self):
        path = self.claims / "two-replaces--1.json"
        claim = parse(path.read_bytes())
        claim["scope"]["edition"] = "one"
        path.write_bytes(encode(claim))
        new = parse(self.new.read_bytes())
        new["bindings"][-1]["sha256"] = digest(path.read_bytes())
        self.new.write_bytes(encode(new))
        with self.assertRaisesRegex(ValueError, "incompatible edition"):
            project(self.root, self.selection)

    def test_label_and_target(self):
        old = parse(self.old.read_bytes())
        old["label"] = "Other"
        self.old.write_bytes(encode(old))
        with self.assertRaisesRegex(ValueError, "unbound label"):
            project(self.root, self.selection)
        self.old.unlink()
        with self.assertRaisesRegex(ValueError, "missing target"):
            project(self.root, self.selection)
