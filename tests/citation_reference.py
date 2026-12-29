"""Frozen catalog reference. No engine imports or projection code."""
from itertools import product
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CAT = json.loads((ROOT / "knowledge/catalog.json").read_bytes())["entities"]
HTTP = ["cef3bab7e0d14bb39981abe75ed5ef0f", "d33c2a93500747268c47568a5327ee09",
        "76313ac735904c909ac045dda24c764d", "35e06b0ccb054f8ba5f1c256b7f66a55",
        "c241da481faf4bf196b98567a18b59ac", "14570beffa004476840d3fc459c8bec6"]
BASE = "214ca44720224ba08019af77f06ccf4d"
REPORTS = {"5210", "5318", "7383", "7600", "7603"}
INVALID = ["", "RFC 8259", "0" * 32, "1ee5eb5288d44168b68cda7776e71779", HTTP[0]]


def values(row, *keys):
    return {x["value"] for k in keys for x in row.get(k, [])}


def citation(part):
    return dict(issuer="RFC-Editor", designation="RFC", part=str(part),
                edition="", published="2014-06-06")


def combinations():
    queries = set()
    for row in CAT.values():
        issuer, = values(row, "issuer")
        for name in values(row, "designation", "alias", "family"):
            choices = [sorted({"", "incompatible"} | values(row, k))
                       for k in ("edition", "part", "published")]
            for args in product(*choices):
                queries.add((issuer, name, *args))
    for q in sorted(queries):
        yield dict(zip(("issuer", "designation", "edition", "part", "published"), q))


def oracle(query):
    result = dict(matched=[], excluded=[], unresolved=[])
    for key, row in sorted(CAT.items()):
        constraints = {k: values(row, k) for k in ("issuer", "edition", "part", "published")}
        constraints["designation"] = values(row, "designation", "alias", "family")
        missing, conflicts = set(), set()
        for name, accepted in constraints.items():
            if name in ("edition", "part", "published") and not query[name]:
                continue
            if not accepted:
                missing.add(name)
            elif query[name] not in accepted:
                conflicts.add(name)
        outcome = "excluded" if conflicts else "unresolved" if missing else "matched"
        result[outcome].append(key)
    return dict(status="unresolved" if result["unresolved"] else "unqualified", value=result)


if __name__ == "__main__":
    cases = json.loads((ROOT / "tests/production-cases.json").read_bytes())
    assert len(cases) == 62
    for part, key in enumerate(HTTP, 1):
        q = citation(part)
        expected = oracle(q)
        assert expected["value"]["matched"] == [key] and not expected["value"]["unresolved"]
        assert values(CAT[key], "edition") == {str(7229 + part)}
        cases.append(dict(operation="resolve", case="positive", inputs=q, expect=expected))
    for base in INVALID:
        cases.append(dict(operation="verified-on", case="negative", inputs=dict(base=base, day=739764),
                          expect=dict(status="unresolved", value=dict(matched=[], excluded=[], unresolved=sorted(CAT)))))
    (ROOT / "tests/production-cases.json").write_text(
        json.dumps(cases, sort_keys=True, separators=(",", ":"), ensure_ascii=False) + "\n", encoding="utf8")
    print(len(cases), sum(1 for _ in combinations()))
