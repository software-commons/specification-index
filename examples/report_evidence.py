"""Explain the reader's dated filter using the same pinned product as lookup."""

from datetime import date
from hashlib import sha256

from commons_engine import encode, parse
from examples.offline import inspect


AVAILABLE = ("unqualified", "qualified")


class Inspection:
    """Keep the original response and record the statuses the example does not expose."""

    def __init__(self, reader, files, *args, **kwargs):
        self.reader = reader
        self.calls = {}
        self.result = inspect(self, files, *args, **kwargs)

    def run(self, operation, **inputs):
        answer = self.reader.run(operation, **inputs)
        if operation in ("resolve", "verified-on", "assemble") and answer["value"] is None:
            raise ValueError(f"{operation} has no usable value ({answer['status']})")
        self.calls[operation] = answer
        return answer


def report_evidence(session, files):
    """Trace the selected target's reports, including exclusions, without deciding any status."""
    inspection = session.result
    if inspection.get("report_scope") != "selected-target":
        return None

    base = inspection["id"]
    cutoff = date.fromisoformat(inspection["as_of"])
    incoming = session.run("reports", id=base)
    if incoming["value"] is None or incoming["status"] not in AVAILABLE:
        raise ValueError(f"report inventory unavailable ({incoming['status']})")
    selection = session.calls["verified-on"]
    if incoming["identity"] != inspection["identity"] or selection["identity"] != inspection["identity"]:
        raise ValueError("report reader identity mismatch")
    groups = selection["value"]
    catalog = parse(files["catalog.json"])["entities"]
    claims = {row["claim"]["id"]: row for row in parse(files["claims.json"])}
    sources = parse(files["sources.json"])

    def explain(subject, field, item):
        binding = item["binding"]
        row = claims[binding["id"]]
        claim = row["claim"]
        if (binding["field"] != field or claim["subject"] != "spec-" + subject
                or claim["revision"] != binding["revision"] or claim["value"] != item["value"]
                or claim["scope"] != item["scope"] or claim["scope"]["field"] != field
                or sha256(encode(claim)).hexdigest() != binding["sha256"]):
            raise ValueError("catalog and claim disagree")
        citations = []
        for dep in row["dependencies"]:
            source = dep["basis"]
            record = sources[f'{source["id"]}--{source["revision"]}']
            citations.append(dict(source=source, location=dep["citation"]["locator"],
                                  url=record["locator"], sha256=record["captured_sha256"],
                                  relation=dep["relation"]))
        return dict(value=item["value"], binding=binding, citations=citations)

    # The filter's excluded group also contains unrelated records. Start at
    # the incoming report edges and verify membership against the catalog.
    targets = {uid: row for uid, row in catalog.items()
               if any(t["value"] == base for t in row.get("targets", []))}
    classified = groups["matched"] + groups["unresolved"] + groups["excluded"]
    if len(classified) != len(catalog) or set(classified) != set(catalog):
        raise ValueError("inconsistent dated filter")
    trace = []
    seen = set()
    for entry in incoming["value"]:
        link = entry["link"]
        uid = link["id"]
        if not entry["resolved"] or link["relation"] != "reports" or uid in seen or uid not in targets:
            raise ValueError("unexpected report link")
        seen.add(uid)
        row = targets[uid]
        target, = [t for t in row["targets"] if t["value"] == base]
        if link["evidence"] != [target["binding"]["id"]]:
            raise ValueError("different report target evidence")
        group, = [name for name in ("matched", "excluded", "unresolved") if uid in groups[name]]
        label, = row["label"]
        history = []
        for action in row.get("status", []):
            day = date.fromisoformat(action["scope"]["date"])
            history.append(dict(day=day.isoformat(), through_cutoff=day <= cutoff,
                                **explain(uid, "status", action)))
        trace.append(dict(id=uid, group=group, label=explain(uid, "label", label),
                          target=explain(uid, "targets", target),
                          actions=sorted(history, key=lambda item: item["day"])))
    if not seen or seen != set(targets) or not set(groups["matched"] + groups["unresolved"]) <= seen:
        raise ValueError("incomplete report inventory")
    return dict(base=base, as_of=cutoff.isoformat(), reports_status=incoming["status"],
                filter_status=selection["status"], reports=trace)
