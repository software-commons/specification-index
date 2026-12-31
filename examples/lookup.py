"""Inspect one citation through a chosen day in a pinned Specification Index package."""
import argparse
from datetime import date
import json

from commons_engine import DataError, Engine, VERSION, parse
from examples.offline import inspect


DOCUMENT = "afdfc11af535e87409ed3c617a4b8f53c8b3db8b08b36c70e21734184f9e5497"


def calendar_day(text):
    try:
        if date.fromisoformat(text).isoformat() == text:
            return text
    except ValueError:
        pass
    raise argparse.ArgumentTypeError("expected a valid date in YYYY-MM-DD form")


def summary(result, files):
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
    for name in ("verified_then", "undated_or_disputed", "current_inspection_set"):
        view[name] = describe(result[name])
    countable = (result["report_scope"] == "selected-target"
                 and result["report_status"] != "unresolved"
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
    parser.add_argument("--full", action="store_true", help="print the original inspect result")
    args = parser.parse_args(argv)
    if VERSION != "1.1.1" or args.sha256 != DOCUMENT:
        parser.error("expected the reviewed Specification Index document and Commons Engine 1.1.1")
    if not args.issuer.strip() or not args.designation.strip():
        parser.error("issuer and designation must both be nonempty")
    try:
        reader, files = Engine.open_product(args.package, sha256=args.sha256)
        result = inspect(reader, files, args.issuer, args.designation, args.edition,
                         args.as_of, part=args.part, published=args.published or "")
        if args.full:
            output = result
        else:
            output = summary(result, files)
            output["request"] = dict(issuer=args.issuer, designation=args.designation,
                                     edition=args.edition, part=args.part,
                                     published=args.published, as_of=args.as_of)
        print(json.dumps(output, indent=2, sort_keys=True))
    except (DataError, OSError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
