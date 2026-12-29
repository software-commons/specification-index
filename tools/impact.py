"""Conservative impact inventory for one exact selected claim."""
from pathlib import Path
import sys

from commons_engine import Engine, parse


def impact(package, claim, revision):
    reader, files = Engine.open_product(package)
    data = parse(files["catalog.json"])
    affected = set()
    for key, fields in data["entities"].items():
        for values in fields.values():
            for fact in values:
                binding = fact["binding"]
                if (binding["id"], binding["revision"]) == (claim, revision):
                    affected.add(key)
    if not affected:
        raise ValueError("claim revision not in product")
    related = set(affected)
    for target, links in data["incoming"].items():
        for link in links:
            if target in affected or link["source"] in affected:
                related.update((target, link["source"]))
    return dict(claim=claim, revision=revision, direct=sorted(affected), adjacent=sorted(related - affected),
                invalidate=reader.identity["sha256"], recheck=sorted(reader.describe()["operations"]),
                cases=len(parse(files["cases.json"])), inventory=sorted(["knowledge.json", *files]))


if __name__ == "__main__":
    from commons_engine import encode
    sys.stdout.buffer.write(encode(impact(Path(sys.argv[1]), sys.argv[2], int(sys.argv[3]))))
