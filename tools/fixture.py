"""Compile isolated synthetic edition records to a Commons Engine fixture."""
import calendar
from datetime import date
from graphlib import TopologicalSorter
from hashlib import sha256
from pathlib import Path
import sys

from commons_engine import Engine, encode, parse
from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = Draft202012Validator(parse((ROOT / "schemas/domain/fixture.json").read_bytes()))
FIELDS = dict.fromkeys(("issuer", "designation", "part", "edition", "kind"), "string")
DATES = ("published", "effective", "withdrawn")
SUPPLEMENTS = {"amendment", "corrigendum", "erratum", "clarification", "addendum"}


def interval(value):
    if value is None:
        return None, None
    parts = list(map(int, value.split("-")))
    year = parts[0]
    month = parts[1] if len(parts) >= 2 else 1
    last = 12 if len(parts) == 1 else month
    day = parts[2] if len(parts) == 3 else None
    return (date(year, month, 1 if day is None else day).toordinal(),
            date(year, last, calendar.monthrange(year, last)[1] if day is None else day).toordinal())


def operations():
    def op(kind, explanation, **details):
        return dict(kind=kind, explanation=explanation, evidence=["method"], **details)

    fields = ["issuer", "designation", "part", "edition"]
    terms = [{"eq": [{"input": key}, {"field": key}]} for key in fields]
    terms[-1] = {"if": [{"eq": [{"input": "edition"}, {"const": ""}]},
                         {"const": True}, terms[-1]]}
    terms.append({"if": [{"eq": [{"input": "published"}, {"const": ""}]},
                         {"const": True}, {"eq": [{"input": "published"}, {"field": "published"}]}]})
    at = {"input": "day"}
    status = {"const": "effective"}
    for key, earlier in (("effective", "published"), ("withdrawn", None),
                         ("published", "unpublished")):
        before = status if earlier is None else {"const": earlier}
        after = {"const": "withdrawn"} if earlier is None else status
        status = {"if": [{"lt": [at, {"field": key + "-first"}]}, before,
                         {"if": [{"lte": [{"field": key + "-last"}, at]}, after,
                                 {"const": "indeterminate"}]}]}
        if key == "withdrawn":
            status = {"if": [{"field": "has-withdrawal"}, status, before]}
    status = {"if": [{"all": [{"lte": [{"const": 1}, at]},
                              {"lte": [at, {"const": date.max.toordinal()}]}]},
                     status, {"const": "invalid-date"}]}
    result = {
        "resolve": op("filter", "Exact namespace and part. Empty edition or publication date leaves that constraint open.",
                      inputs=dict.fromkeys(fields + ["published"], "string"),
                      expression={"if": [{"all": terms[:3]}, {"all": terms[3:]}, {"const": False}]}),
        "status": op("rule", "Gregorian ordinal day. Partial transition intervals are indeterminate.",
                     inputs={"day": "integer"}, expression=status, output="string"),
        "compare": op("compare", "Compare cited identities and recorded dates only.", fields=fields + list(DATES)),
        "assemble": op("dependencies", "Append these non-incorporated supplements to the cited base within the snapshot.",
                       relation="supplement"),
    }
    for relation in ("updates", "replaces", "partially-replaces"):
        result[relation] = op("traverse", "Direct " + relation + " targets only.", relation=relation)
    return result


def compile_fixture(rows):
    records = {}
    for row in rows:
        SCHEMA.validate(row)
        key = row["id"]
        if key in records:
            raise ValueError("duplicate identity")
        records[key] = row
    ledger = {"method": dict(status="supported", revision="1", locator="fixture/method")}
    graph = {}
    links = {key: [] for key in records}
    for key, row in sorted(records.items()):
        ref = "fixture-" + key
        ledger[ref] = dict(status="supported", revision=sha256(encode(row)).hexdigest(),
                           locator="fixture/" + key)
        rel = row["relations"]
        graph[key] = rel.get("replaces", []) + rel.get("partially-replaces", [])
        if bool(rel.get("targets")) != (row["kind"] in SUPPLEMENTS):
            raise ValueError("supplement needs exact targets")
        for name, targets in sorted(rel.items()):
            for target in sorted(targets):
                if target not in records or target == key:
                    raise ValueError("invalid target")
                other = records[target]
                if name == "targets":
                    if other["kind"] in SUPPLEMENTS:
                        raise ValueError("invalid base")
                    if key not in other["relations"].get("incorporates", []):
                        links[target].append(dict(relation="supplement", id=key, evidence=[ref]))
                if name == "incorporates" and other["kind"] not in SUPPLEMENTS:
                    raise ValueError("invalid incorporation")
                links[key].append(dict(relation=name, id=target, evidence=[ref]))
    TopologicalSorter(graph).prepare()
    fields = {**FIELDS, **dict.fromkeys(DATES, "string"), "has-withdrawal": "boolean"}
    for name in DATES:
        fields.update({name + "-first": "integer", name + "-last": "integer"})
    output = []
    for key, row in sorted(records.items()):
        ref = "fixture-" + key
        values = {k: row[k] for k in (*FIELDS, *DATES)}
        values["has-withdrawal"] = row["withdrawn"] is not None
        for name in DATES:
            values[name + "-first"], values[name + "-last"] = interval(row[name])
        facts = {k: dict(value=v, evidence=[ref]) for k, v in values.items()}
        if row.get("disputed"):
            ledger["conflict"] = dict(status="conflicting", revision="1", locator="fixture/disagreement")
            for field in ("edition", "effective-first", "effective-last"):
                facts[field]["evidence"].append("conflict")
            for link in links[key]:
                link["evidence"].append("conflict")
        output.append(dict(id=key, label=row["label"], aliases=row["aliases"], links=links[key],
                           facts=facts, evidence=[ref]))
    ops = operations()
    doc = dict(contract="software-commons/1.0", dataset="specification-fixture", edition="0.1.0",
               source=sha256(encode([records[k] for k in sorted(records)])).hexdigest()[:40],
               requires=sorted({op["kind"] for op in ops.values()}),
               coverage=dict(scope="Synthetic closed catalog", limitations=["No real issuer evidence"],
                             exclusions={"conformance": "Document identity cannot establish implementation support"}),
               schema=dict(id="fixture/specification", edition="0.1.0", fields=fields),
               rules=dict(edition="0.1.0", operations=ops), evidence=ledger, records=output)
    Engine(doc)
    return doc


def load(directory):
    rows = []
    for path in sorted(directory.rglob("*.json")):
        row = parse(path.read_bytes())
        if path != directory / row["id"][:2] / (row["id"] + ".json"):
            raise ValueError("invalid shard")
        rows.append(row)
    return rows


def write_package(target, rows):
    target.mkdir(parents=True, exist_ok=True)
    doc = compile_fixture(rows)
    files = {"records.json": encode(sorted(rows, key=lambda row: row["id"])),
             "schema.json": encode(SCHEMA.schema),
             "cases.json": encode(parse((ROOT / "tests/cases.json").read_bytes()))}
    doc["attachments"] = {name: sha256(data).hexdigest() for name, data in files.items()}
    for name, data in files.items():
        (target / name).write_bytes(data)
    (target / "knowledge.json").write_bytes(encode(doc))
    Engine.open(target)


if __name__ == "__main__":
    write_package(Path(sys.argv[1]), load(ROOT / "tests/fixtures/entities"))
