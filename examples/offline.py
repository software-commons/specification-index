"""Independent, read-only example. Requires only the pinned reader and a package."""
import argparse
from datetime import date
import json

from commons_engine import Engine, parse


def verified_on(reader, base, as_of):
    """Count only eligible IDs on a valid date. Labels require prior resolution."""
    result = reader.run("verified-on", base=base, day=date.fromisoformat(as_of).toordinal())
    rows = result["value"]
    if not rows["matched"] and not rows["excluded"]:
        raise ValueError("Expected an exact ID targeted by selected reports")
    return result


def inspect(reader, files, issuer, designation, edition, as_of, part="", published=""):
    result = reader.run("resolve", issuer=issuer, designation=designation,
                        edition=edition, part=part, published=published)
    found = result["value"]
    if len(found["matched"]) != 1 or found["unresolved"]:
        return {"candidates": found, "status": result["status"], "resolution": result}
    key = found["matched"][0]
    options = dict(id=key, day=date.fromisoformat(as_of).toordinal())
    status = reader.run("status", **options)
    effect = reader.run("effective", **options)
    report = reader.run("verified-on", base=key, day=options["day"])
    reports = report["value"]
    eligible = bool(reports["matched"] or reports["excluded"])
    current = reader.run("assemble", id=key)["value"]
    catalog = parse(files["catalog.json"])["entities"]
    claims = {row["claim"]["id"]: row for row in parse(files["claims.json"])}
    sources = parse(files["sources.json"])
    evidence = {}

    def collect(binding):
        name = binding["id"]
        row = claims[name]
        if row["claim"]["revision"] != binding["revision"]:
            raise ValueError("different evidence revision")
        citations = []
        for dep in row["dependencies"]:
            basis = dep["basis"]
            source = sources[basis["id"] + "--" + str(basis["revision"])]
            citations.append(dict(url=source["locator"], location=dep["citation"]["locator"],
                                  sha256=source["captured_sha256"], relation=dep["relation"]))
        evidence[name] = dict(revision=binding["revision"], citations=citations)

    related = reports["matched"] + reports["unresolved"] if eligible else []
    for subject in {key, *current, *related}:
        for entries in catalog[subject].values():
            for item in entries:
                collect(item["binding"])
    for trace in status["trace"]:
        for name, item in trace["evidence"].items():
            if item["status"] == "supported":
                collect(dict(id=name, revision=int(item["revision"])))
    return dict(id=key, as_of=as_of, status=status["value"], qualification=status["status"],
                effective=effect["value"], current_inspection_set=[key, *current],
                resolution=result, report_status=report["status"],
                report_scope="selected-target" if eligible else "outside-report-inventory",
                verified_then=reports["matched"] if eligible else None,
                undated_or_disputed=reports["unresolved"] if eligible else None,
                evidence=evidence, identity=status["identity"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package")
    parser.add_argument("--sha256", required=True)
    args = parser.parse_args()
    reader, attachments = Engine.open_product(args.package, sha256=args.sha256)
    references = {
        "Language": ("W3C", "XML 1.0", "5"),
        "Platform": ("WHATWG", "HTML", "2020-01"),
        "Format": ("RFC-Editor", "RFC", "8259"),
        "Protocol": ("RFC-Editor", "RFC", "7230"),
        "Runtime": ("RFC-Editor", "RFC", "7159"),
    }
    print(json.dumps({role: inspect(reader, attachments, *ref, as_of="2025-12-31")
                      for role, ref in references.items()}, sort_keys=True))
