"""Check the adopted controls before accepting any production selection."""
import json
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
    if (ROOT / "sces/publication.json").exists() or (ROOT / "knowledge").exists():
        raise ValueError("Install production interpretation qualification before selection")


if __name__ == "__main__":
    validate()
