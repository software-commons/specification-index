"""Inspect one citation through a chosen day in a pinned Specification Index package."""
import argparse
from datetime import date
import json

from commons_engine import DataError, Engine, VERSION, parse
from examples.report_evidence import AVAILABLE, Inspection, report_evidence


DOCUMENT = "afdfc11af535e87409ed3c617a4b8f53c8b3db8b08b36c70e21734184f9e5497"
XML_FIRST = "1d964bfd18ee46eb877b6a56d13ecfe4"


def calendar_day(text):
    try:
        if date.fromisoformat(text).isoformat() == text:
            return text
    except ValueError:
        pass
    raise argparse.ArgumentTypeError("expected a valid date in YYYY-MM-DD form")


def summary(result, files, *, assembly_status=None):
    """Label returned IDs without selecting among candidates or counting unknowns."""
    catalog = parse(files["catalog.json"])["entities"]

    def describe(ids):
        if ids is None:
            return None
        return [dict(id=key, label=catalog[key]["label"][0]["value"]) for key in ids]

    resolution = result["resolution"]
    view = dict(resolution_status=resolution["status"],
                matched=describe(resolution["value"]["matched"]),
                unresolved=describe(resolution["value"]["unresolved"]),
                identity=resolution["identity"])
    if "id" not in result:
        return view

    for name in ("id", "as_of", "status", "qualification", "effective",
                 "report_scope", "report_status"):
        view[name] = result[name]
    if (view["id"] == XML_FIRST and view["identity"]["sha256"] == DOCUMENT
            and result["identity"] == view["identity"]):
        view["status_note"] = (
            "The last recorded action and an empty successor list cannot establish "
            "the current standing of XML 1.0 edition 1. Check the issuer's edition history."
        )
    for name in ("verified_then", "undated_or_disputed", "current_inspection_set"):
        view[name] = describe(result[name])
    view["assembly_status"] = assembly_status
    if assembly_status not in AVAILABLE:
        view["current_inspection_set"] = None
    countable = (resolution["status"] in AVAILABLE
                 and result["report_scope"] == "selected-target"
                 and result["report_status"] in AVAILABLE
                 and result["undated_or_disputed"] == [])
    view["verified_count"] = len(result["verified_then"]) if countable else None
    return view


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("package")
    parser.add_argument("--sha256", required=True, help="expected knowledge document digest")
    parser.add_argument("--issuer", required=True)
    parser.add_argument("--designation", required=True)
    parser.add_argument("--edition", default="")
    parser.add_argument("--part", default="")
    parser.add_argument("--published", type=calendar_day, metavar="YYYY-MM-DD")
    parser.add_argument("--as-of", type=calendar_day, required=True, metavar="YYYY-MM-DD")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--report-evidence", action="store_true",
                      help="include report target, label and action citations in the summary")
    mode.add_argument("--full", action="store_true", help="print the original inspect result")
    args = parser.parse_args(argv)
    if VERSION != "1.1.1" or args.sha256 != DOCUMENT:
        parser.error("expected the reviewed Specification Index document and Commons Engine 1.1.1")
    if not args.issuer.strip() or not args.designation.strip():
        parser.error("issuer and designation must both be nonempty")
    try:
        reader, files = Engine.open_product(args.package, sha256=args.sha256)
        run = Inspection(reader, files, args.issuer, args.designation, args.edition,
                         args.as_of, part=args.part, published=args.published or "")
        result = run.result
        if args.full:
            output = result
        else:
            output = summary(result, files, assembly_status=run.calls.get("assemble", {}).get("status"))
            if args.report_evidence:
                output["report_evidence"] = report_evidence(run, files)
            output["request"] = dict(issuer=args.issuer, designation=args.designation,
                                     edition=args.edition, part=args.part,
                                     published=args.published, as_of=args.as_of)
        print(json.dumps(output, indent=2, sort_keys=True))
    except (DataError, OSError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
