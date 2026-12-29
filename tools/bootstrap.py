"""Check the adopted controls before accepting any production selection."""
import json
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
POLICY = "ab26f278422772f2d9e5d4dd016407d14372a710"
DIGEST = "14da3f31f697ab828d4a4560f060dbe511861020db54bea7bc531e20ea0855ce"


def validate():
    config = json.loads((ROOT / "sces/adoption.json").read_bytes())
    caller = (ROOT / ".github/workflows/sces-ci.yml").read_text()
    if config["policy_sha256"] != DIGEST or caller.count(POLICY) != 2:
        raise ValueError("SCES policy mismatch")
    if not all(p["targeted_review"] for p in config["predicates"].values()):
        raise ValueError("Targeted review required")
    action = (ROOT / ".github/workflows/knowledge-ci.yml").read_text()
    if action.count("2db0a594e7dbc50c62659c9e306e9c2e3c48a0da") != 2:
        raise ValueError("Interpretation standard mismatch")
    selection = json.loads((ROOT / "sces/publication.json").read_bytes())
    release = selection["release"]
    raw = (ROOT / "sces/releases" / release / "qualification.json").read_bytes()
    if "report-sha256: " + sha256(raw).hexdigest() not in action:
        raise ValueError("Unpinned qualification report")
    if raw != (ROOT / "knowledge/selection/qualification.json").read_bytes():
        raise ValueError("Different report in product")


if __name__ == "__main__":
    validate()
