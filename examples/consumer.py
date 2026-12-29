"""Offline consumer of a Specification Index fixture. No publisher imports."""
import json
from pathlib import Path
import sys

from commons_engine import Engine


def inspect(engine, issuer, designation, part, edition, published, day):
    citation = engine.run("resolve", issuer=issuer, designation=designation, part=part,
                          edition=edition, published=published)
    result = {"citation": citation}
    matches = citation["value"]["matched"]
    if len(matches) == 1 and not citation["value"]["unresolved"]:
        key = matches[0]
        result["status"] = engine.run("status", id=key, day=day)
        result["supplements"] = engine.run("assemble", id=key)
    return result


if __name__ == "__main__":
    engine = Engine.open(Path(sys.argv[1]))
    references = {
        "Language": ("A", "X", "1", "1"),
        "Platform": ("B", "X", "1", "1"),
        "Format": ("A", "X", "1", "2"),
        "Protocol": ("A", "X", "1", "3"),
        "Runtime": ("A", "X-C", "1", "C"),
    }
    print(json.dumps({name: inspect(engine, *ref, "2020-01-01", 738156)
                      for name, ref in references.items()}, sort_keys=True))
