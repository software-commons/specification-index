"""Independent, read-only example. Requires only the pinned reader and a package."""
import argparse
from datetime import date
import json

from commons_engine import Engine, parse


def inspect(reader, files, issuer, designation, edition, as_of, part="", published=""):
    result = reader.run("resolve", issuer=issuer, designation=designation,
                        edition=edition, part=part, published=published)
    found = result["value"]
    if len(found["matched"]) != 1 or found["unresolved"]:
        return {"candidates": found, "status": result["status"]}
    key = found["matched"][0]
    options = dict(id=key, day=date.fromisoformat(as_of).toordinal())
    status = reader.run("status", **options)
    effect = reader.run("effective", **options)
    reports = reader.run("verified-on", base=key, day=options["day"])["value"]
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

    for subject in {key, *current, *reports["matched"], *reports["unresolved"]}:
        for entries in catalog[subject].values():
            for item in entries:
                collect(item["binding"])
    for trace in status["trace"]:
        for name, item in trace["evidence"].items():
            if item["status"] == "supported":
                collect(dict(id=name, revision=int(item["revision"])))
    return dict(id=key, as_of=as_of, status=status["value"], qualification=status["status"],
                effective=effect["value"], current_inspection_set=[key, *current],
                verified_then=reports["matched"], undated_or_disputed=reports["unresolved"],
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
