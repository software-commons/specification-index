"""Resolve exact documentary bindings after SCES validation. No approval is issued."""
from graphlib import TopologicalSorter
from pathlib import Path

from commons_engine import digest, parse
from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = Draft202012Validator(parse((ROOT / "schemas/domain/entity.json").read_bytes()))
GROUPS = {
    "identity": "kind label alias designation part edition family language revision classification partition",
    "authority": "issuer co-publisher endorsing-body committee series",
    "status": "status issued published effective corrected replaced withdrawn expiry committed reported",
    "availability": "locator archive rights access inspected boundary",
    "lineage": "updates replaces partially-replaces",
    "supplement": "targets incorporates",
}
PREDICATE = {name: group for group, names in GROUPS.items() for name in names.split()}
EDGES = set((GROUPS["lineage"] + " " + GROUPS["supplement"]).split())
MULTIPLE = EDGES | {"status", "corrected", "alias", "co-publisher", "committee", "locator", "archive"}
REQUIRED = {"kind", "label", "designation", "issuer", "edition", "locator", "rights", "boundary"}
ADOPTION = parse((ROOT / "sces/adoption.json").read_bytes())


def resolve_binding(root, entity, binding, selected):
    field = binding["field"]
    key = binding["id"], binding["revision"]
    if type(key[1]) is not int or key not in selected:
        raise ValueError(f"unselected claim {key}")
    path = root / "sces" / "records" / "claim" / f"{key[0]}--{key[1]}.json"
    raw = path.read_bytes()
    if digest(raw) != binding["sha256"]:
        raise ValueError(f"stale binding {key}")
    claim = parse(raw)
    if (claim["kind"] != "claim" or (claim["id"], claim["revision"]) != key
            or claim["subject"] != "spec-" + entity["id"]):
        raise ValueError(f"wrong claim identity {key}")
    scope = claim["scope"]
    group = PREDICATE.get(field)
    if not group or group != claim["predicate"] or scope.get("field") != field:
        raise ValueError(f"wrong field {key}")
    rule = ADOPTION["predicates"][group]
    if not set(rule["scope_dimensions"]) <= scope.keys() or claim["category"] not in rule["categories"]:
        raise ValueError(f"invalid predicate scope {key}")
    value = claim["value"]
    if claim["polarity"] != "affirmative" or not isinstance(value, str) or not value.strip():
        raise ValueError(f"unsupported positive value {key}")
    if field in EDGES and scope["target"] != value:
        raise ValueError(f"wrong target {key}")
    return dict(value=value, scope=scope, binding=binding, category=claim["category"],
                conditions=claim["conditions"], limitations=claim["limitations"], modality=claim["modality"])


def project(root, selection):
    """Return a deterministic view of documented facts for a prevalidated selection."""
    selected = {(ref["id"], ref["revision"]) for ref in selection
                if ref["kind"] == "claim" and type(ref["revision"]) is int}
    if len(selected) != len(selection):
        raise ValueError("ambiguous selection")
    directory = root / "registry/entities"
    entities = {}
    graph = {}
    incoming = {}
    for path in sorted(directory.rglob("*.json")):
        row = parse(path.read_bytes())
        SCHEMA.validate(row)
        key = row["id"]
        if key in entities or path != directory / key[:2] / (key + ".json"):
            raise ValueError("duplicate or misplaced identity")
        facts = {}
        graph[key] = []
        for binding in sorted(row["bindings"], key=lambda b: (b["field"], b["id"], b["revision"])):
            field = binding["field"]
            fact = resolve_binding(root, row, binding, selected)
            values = facts.setdefault(field, [])
            if values and field not in MULTIPLE:
                raise ValueError(f"ambiguous scalar {field}")
            values.append(fact)
            if field in EDGES:
                target = fact["value"]
                if target == key:
                    raise ValueError("self reference")
                incoming.setdefault(target, []).append(dict(source=key, binding=binding))
                if field in {"replaces", "partially-replaces"}:
                    graph[key].append(target)
        if not REQUIRED <= facts.keys():
            raise ValueError("incomplete identity")
        for name in ("label", "kind"):
            if row[name] != facts[name][0]["value"]:
                raise ValueError(f"unbound {name}")
        for values in facts.values():
            for fact in values:
                for dimension in ("issuer", "edition"):
                    if dimension in fact["scope"] and fact["scope"][dimension] != facts[dimension][0]["value"]:
                        raise ValueError(f"incompatible {dimension}")
        supplement = row["kind"] in {"amendment", "corrigendum", "erratum", "clarification", "addendum"}
        if supplement != ("targets" in facts):
            raise ValueError("invalid supplement targeting")
        entities[key] = facts
    if not entities or incoming.keys() - entities.keys():
        raise ValueError("empty inventory or missing target")
    TopologicalSorter(graph).prepare()
    return {"entities": entities, "incoming": incoming}
