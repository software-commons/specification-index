"""Build the documentary view and its offline Commons Engine projection."""
from collections import defaultdict
from datetime import date
from pathlib import Path
import sys

from commons_engine import Engine, digest, encode, parse

from tools.registry import project, EDGES

ROOT = Path(__file__).resolve().parents[1]
POLICY = "documentary-method"
AFTER = date.max.toordinal() + 1


def const(v):
    return {"const": v}


def field(name):
    return {"field": name}


def arg(name):
    return {"input": name}


def optional(key):
    return {"if": [{"eq": [arg(key), const("")]}, const(True), {"eq": [field(key), arg(key)]}]}


def rules(depth, targets):
    def op(kind, text, **details):
        return dict(kind=kind, explanation=text, evidence=[POLICY], **details)

    def dated(expr):
        return {"if": [{"all": [{"lte": [const(1), arg("day")]},
                                {"lt": [arg("day"), const(AFTER)]}]}, expr, const("invalid-date")]}

    state = const("before-first-recorded-action")
    for index in range(depth):
        state = {"if": [{"lte": [field(f"day-{index}"), arg("day")]},
                        field(f"action-{index}"), state]}
    # The reader records every missing fact read, even in a false conjunction.
    # Reject contradictions before evaluating the requested absent facts.
    criteria = ("edition", "part", "published")
    compatible = {"all": [
        {"eq": [field("issuer"), arg("issuer")]},
        {"contains": [field("names"), arg("designation")]},
        *[{"if": [{"contains": [field("available"), const(k)]}, optional(k), const(True)]}
          for k in criteria],
    ]}
    resolve = {"if": [compatible, {"all": [optional(k) for k in criteria]}, const(False)]}
    targeted = {"contains": [field("base-ids"), arg("base")]}
    verified_state = const(False)
    for index in range(depth):
        verified_state = {"if": [{"lte": [field(f"day-{index}"), arg("day")]},
                                  field(f"verified-{index}"), verified_state]}
    verified = {"if": [targeted, verified_state, const(False)]}
    valid = {"all": [{"contains": [const(sorted(targets)), arg("base")]},
                     {"lte": [const(1), arg("day")]}, {"lt": [arg("day"), const(AFTER)]}]}
    ops = {
        "verified-on": op("filter", "Verified reports through the Gregorian ordinal day. Only exact IDs targeted by selected reports are eligible. Invalid bases or days leave every row unresolved. Undated registers remain unresolved.",
                          inputs={"base": "string", "day": "integer"},
                          expression={"if": [valid, verified, field("outside-scope")]}),
        "resolve": op("filter", "Exact issuer and designation, series or registered alias. Empty part, edition or publication date is unconstrained. A known mismatch excludes even with missing fields. Otherwise a missing requested field is unresolved. Keep every match.",
                      inputs=dict.fromkeys(["issuer", "designation", "part", "edition", "published"], "string"),
                      expression=resolve),
        "status": op("rule", "Last status, publication, printed expiry or replacement action on or before Gregorian ordinal day. No inference of continued force or effectiveness.",
                     inputs={"day": "integer"}, output="string", expression=dated(state)),
        "effective": op("rule", "Only independently documented effective dates count. Publication alone is insufficient.",
                        inputs={"day": "integer"}, output="string",
                        expression=dated({"if": [{"lte": [field("effective-day"), arg("day")]},
                                                const("effective"), const("not-yet-effective")]})),
        "compare": op("compare", "Compare identity and most recent recorded action in this catalog, retaining missing values.",
                      fields=["issuer", "designation", "edition", "published", "last-action"]),
        "assemble": op("dependencies", "Append separately catalogued verified errata and registers to the base for inspection. Registers may include proposals. Exclude incorporated changes, rejections and pending reports. Snapshot only.",
                       relation="supplement"),
        "verify": op("rule", "Check edition equality on the supplied record only. Resolve issuer and designation first. Clause, product and compliance assertions stay unresolved.",
                     inputs={"edition": "string", "purpose": "string"}, output="boolean",
                     expression={"if": [{"eq": [arg("purpose"), const("identity")]},
                                        {"eq": [field("edition"), arg("edition")]}, field("outside-scope")]}),
    }
    for name in sorted(EDGES | {"successors", "reports"}):
        ops[name] = op("traverse", f"Direct {name} links only. Updates include retirement notes. See partition facts for limited scope. Empty lists do not establish absence outside the selection.",
                       relation=name)
    ops["verified-on"]["evidence"] += sorted(ref(t) for entries in targets.values() for t in entries)
    return ops


def ref(f):
    return f["binding"]["id"]


def day(value):
    return date.fromisoformat(value).toordinal()


def timeline(key, entities, incoming):
    events = defaultdict(list)
    for item in entities[key].get("status", []):
        events[item["scope"]["date"]].append((item["value"], [ref(item)]))
    for pub in entities[key].get("published", []):
        if pub["value"] not in events:
            events[pub["value"]].append(("Published", [ref(pub)]))
    for expiry in entities[key].get("expiry", []):
        events[expiry["value"]].append(("Printed expiry reached", [ref(expiry)]))
    for link in incoming.get(key, []):
        if link["binding"]["field"] not in {"replaces", "partially-replaces"}:
            continue
        other = entities[link["source"]]
        for pub in other.get("published", []):
            action = "Obsoleted" if other["issuer"][0]["value"] == "RFC-Editor" else "Superseded"
            if link["binding"]["field"] == "partially-replaces":
                action = "Partial replacement"
            events[pub["value"]].append((action, [link["binding"]["id"], ref(pub), ref(other["issuer"][0])]))
    return [(day(dt), " / ".join(sorted({v for v, _ in entries})),
             sorted({e for _, refs in entries for e in refs})) for dt, entries in sorted(events.items())]


def verification(statuses, dt):
    outcomes = {s["value"] for s in statuses if day(s["scope"]["date"]) == dt}
    outcomes.discard("Reported")
    return None if len(outcomes) > 1 else outcomes == {"Verified"}


def record(key, entities, incoming, actions, depth):
    raw = entities[key]
    label = raw["label"][0]

    def fact(value, refs):
        return dict(value=value, evidence=sorted(set(refs)) or [POLICY])

    facts = {}
    for name in ("issuer", "designation", "edition", "kind", "published", "part", "partition", "locator"):
        item = raw.get(name)
        facts[name] = fact(item[0]["value"] if item else None, [ref(item[0])] if item else [])
    present = [k for k in ("edition", "part", "published") if raw.get(k)]
    facts["available"] = fact(present, [POLICY, *(ref(raw[k][0]) for k in present)])
    names = raw["designation"] + raw.get("alias", []) + raw.get("family", [])
    facts["names"] = fact(sorted({n["value"] for n in names}), [ref(n) for n in names])
    bases = raw.get("targets", [])
    facts["base-ids"] = fact(sorted(f["value"] for f in bases), [ref(f) for f in bases])
    facts["outside-scope"] = fact(None, [])
    effective = raw.get("effective")
    facts["effective-day"] = fact(day(effective[0]["value"]) if effective else None,
                                  [ref(effective[0])] if effective else [])
    facts["last-action"] = fact(actions[-1][1], actions[-1][2]) if actions else fact(None, [])
    for i in range(depth):
        dt, action, evidence = actions[i] if i < len(actions) else (AFTER if actions else None, None, [])
        facts[f"day-{i}"] = fact(dt, evidence)
        facts[f"action-{i}"] = fact(action, evidence)
        facts[f"verified-{i}"] = fact(verification(raw.get("status", []), dt), evidence)
    links = []
    for rel in sorted(EDGES):
        for f in raw.get(rel, []):
            links.append(dict(relation=rel, id=f["value"], evidence=[ref(f)]))
    incorporated = {f["value"] for f in raw.get("incorporates", [])}
    for item in incoming.get(key, []):
        binding, other = item["binding"], item["source"]
        relation = binding["field"]
        if relation not in {"replaces", "partially-replaces", "targets"}:
            continue
        links.append(dict(relation="reports" if relation == "targets" else "successors",
                          id=other, evidence=[binding["id"]]))
        if relation == "targets" and other not in incorporated:
            target = entities[other]
            statuses = target.get("status", [])
            register = target["designation"][0]["value"] == "XML 1.0 errata"
            latest = max((day(f["scope"]["date"]) for f in statuses), default=None)
            verified = verification(statuses, latest)
            if (register and not statuses) or verified:
                evidence = [binding["id"], ref(target["designation"][0]), *map(ref, statuses)]
                links.append(dict(relation="supplement", id=other, evidence=sorted(evidence)))
    return dict(id=key, label=label["value"], aliases=[x["value"] for x in raw.get("alias", [])],
                evidence=[ref(label)], facts=facts, links=sorted(links, key=lambda link: (link["relation"], link["id"])))


def build(root, selection):
    data = project(root, selection["claims"])
    entities, incoming = data["entities"], data["incoming"]
    times = {k: timeline(k, entities, incoming) for k in entities}
    depth = max(1, max(map(len, times.values())))
    targets = defaultdict(list)
    for row in entities.values():
        for t in row.get("targets", []):
            targets[t["value"]].append(t)
    ops = rules(depth, targets)
    fields = dict.fromkeys(["issuer", "designation", "edition", "kind", "published", "part", "partition", "locator", "last-action"], "string")
    fields.update({"available": "strings", "names": "strings", "base-ids": "strings", "effective-day": "integer", "outside-scope": "boolean"})
    for i in range(depth):
        fields[f"day-{i}"] = "integer"
        fields[f"action-{i}"] = "string"
        fields[f"verified-{i}"] = "boolean"
    evidence = {POLICY: dict(status="policy", revision="2", locator="method.md")}
    for item in selection["claims"]:
        name = item["id"]
        evidence[name] = dict(status="supported", revision=str(item["revision"]), locator="sces:claim/" + name)
    data["events"] = {k: [list(row) for row in events] for k, events in times.items()}
    doc = dict(contract="software-commons/1.0", dataset=selection["dataset"], edition=selection["dataset_version"],
               source=selection["source_commit"], requires=sorted({op["kind"] for op in ops.values()}),
               coverage=dict(scope=selection["scope"], limitations=selection["limitations"],
                             exclusions={"conformance": "Documentary identity alone cannot establish implementation or legal compliance."}),
               schema=dict(id="specification-index/document", edition="1.1.0", fields=fields),
               rules=dict(edition="1.0.1", operations=ops), evidence=evidence,
               records=[record(k, entities, incoming, times[k], depth) for k in sorted(entities)])
    Engine(doc)
    return doc, data


def generate(root, target):
    selection = parse((root / "sces/publication.json").read_bytes())
    release = selection["release"]
    folder = root / "sces/releases" / release
    report = (folder / "qualification.json").read_bytes()
    summary = parse(report)
    if ((root / f"sces/advisories/{release}.json").exists()
            or any(summary.get(k) != v for k, v in selection.items())
            or summary["synthetic"] or summary["outcome"] != "structure-and-recorded-review-qualified"):
        raise ValueError("inactive or inconsistent selection")
    claims = (folder / "claims.json").read_bytes()
    if summary["artifacts"] != [dict(path=f"sces/releases/{release}/claims.json", sha256=digest(claims))]:
        raise ValueError("changed claim export")
    doc, data = build(root, selection)
    sources = {}
    for entry in parse(claims):
        for dep in entry["dependencies"]:
            basis = dep["basis"]
            if basis["kind"] == "source":
                name = basis["id"] + "--" + str(basis["revision"])
                sources[name] = parse((root / f"sces/records/source/{name}.json").read_bytes())
    files = {
        "catalog.json": encode(data),
        "claims.json": claims,
        "sources.json": encode(sources),
        "coverage.json": encode(parse((root / "registry/coverage/current.json").read_bytes())),
        "entity.schema.json": encode(parse((root / "schemas/domain/entity.json").read_bytes())),
        "method.md": (root / "docs/method.md").read_text(encoding="utf-8").encode(),
        "cases.json": encode(parse((root / "tests/production-cases.json").read_bytes())),
        "selection/qualification.json": report,
    }
    doc["attachments"] = {name: digest(payload) for name, payload in files.items()}
    files["knowledge.json"] = encode(doc)
    for name, payload in files.items():
        path = target / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(payload)
    Engine.open(target)
    return digest(files["knowledge.json"])


if __name__ == "__main__":
    print(generate(ROOT, Path(sys.argv[1])))
