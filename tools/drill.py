"""Exercise correction and withdrawal paths on temporary copies only."""
from argparse import ArgumentParser
from datetime import datetime, timezone
from pathlib import Path
import subprocess
import sys
import tempfile

from commons_engine import Approval, DataError, Engine, digest, encode, parse

from tools.impact import impact
from tools.production import ROOT


def drill(validator):
    product = ROOT / "knowledge"
    doc = parse((product / "knowledge.json").read_bytes())
    report = product / "selection/qualification.json"
    fingerprint = digest(report.read_bytes())
    reference = next(r for r in parse(report.read_bytes())["claims"] if r["id"] == "c-rfc7159-0")
    result = impact(product, reference["id"], reference["revision"])
    with tempfile.TemporaryDirectory() as folder:
        # A deliberately invalid selection tests the official validator's advisory check.
        root = Path(folder)
        sces = root / "sces"
        sces.mkdir()
        for name in ("adoption.json", "publication.json"):
            (sces / name).write_bytes((ROOT / "sces" / name).read_bytes())
        target = sces / "releases/v1-0-0/qualification.json"
        target.parent.mkdir(parents=True)
        target.write_bytes(report.read_bytes())
        advisory = dict(report=dict(path=target.relative_to(root).as_posix(), sha256=fingerprint),
                        affected=[reference], reason="Synthetic withdrawal drill only",
                        recorded=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))
        (sces / "advisories").mkdir()
        marker = sces / "advisories/v1-0-0.json"
        marker.write_bytes(encode(advisory))
        command = [sys.executable, "-I", "-B", str(validator), str(product),
                   str(product / "cases.json"), "--index", str(root), "--report-sha256", fingerprint]
        blocked = subprocess.run(command, capture_output=True, text=True)
        if not blocked.returncode or "inactive or mismatched release" not in blocked.stderr:
            raise ValueError("advisory did not prevent active selection")
        marker.unlink()
        subprocess.run(command, check=True, stdout=subprocess.DEVNULL)
        # This artificial, expired receipt is restricted to a modified synthetic edition.
        doc.pop("attachments")
        doc["edition"] = "0.0.0-drill"
        mock = Engine(doc)
        data = dict(status="approved", dataset=doc["dataset"], edition=doc["edition"],
                    document=mock.identity["sha256"], policy="1" * 64, report="2" * 64,
                    review="3" * 64, engine="1.1.1", evidence=digest(encode(doc["evidence"])),
                    until="2001-01-01T00:00:00Z")
        data["from"] = "2000-01-01T00:00:00Z"
        raw = encode(data)
        try:
            Approval(raw, expected_sha256=digest(raw))
        except DataError as error:
            if "validity" not in str(error):
                raise
        else:
            raise AssertionError("expired decision acquired current trust")
        historical = Approval(raw, expected_sha256=digest(raw), replay_at="2000-06-01T00:00:00Z")
        (root / "knowledge.json").write_bytes(encode(doc))
        past = Engine.open(root, approval=historical)
        if not past.identity["approval"]["replay_at"]:
            raise ValueError("missing replay time")
        try:
            Engine.open(product, approval=historical)
        except DataError:
            pass
        else:
            raise AssertionError("cross-edition trust was accepted")
    result.update(advisory="rejected", expired="rejected", historical="replay-only",
                  changed_edition="rejected", production_approval=Engine.open(product).identity["approval"])
    return result


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("validator", type=Path)
    sys.stdout.buffer.write(encode(drill(parser.parse_args().validator)))
