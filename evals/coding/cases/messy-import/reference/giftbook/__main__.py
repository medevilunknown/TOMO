import argparse
import sys

from .importer import BadFile, import_file, write_rejected
from .ledger import Ledger


def main(argv=None):
    parser = argparse.ArgumentParser(prog="giftbook")
    parser.add_argument("--ledger", default="ledger.csv")
    commands = parser.add_subparsers(dest="command", required=True)
    command = commands.add_parser("import")
    command.add_argument("--dry-run", action="store_true")
    command.add_argument("files", nargs="+")
    commands.add_parser("report")
    args = parser.parse_args(argv)

    ledger = Ledger(args.ledger)
    if args.command == "report":
        for (branch, currency), total in ledger.totals():
            print("%s\t%s\t%s" % (branch, currency, total))
        return 0
    status = 0
    for path in args.files:
        before = list(ledger.gifts)
        try:
            added, known, (header, rejected) = import_file(ledger, path)
            if not args.dry_run:
                ledger.save()
                write_rejected(path, header, rejected)
        except (BadFile, OSError) as problem:
            ledger.gifts = before
            print("giftbook: %s: nothing taken: %s" % (path, problem), file=sys.stderr)
            status = 1
            continue
        summary = "%s: %d added, %d already known" % (path, added, known)
        if rejected:
            status = 1
            summary += ", %d rejected" % len(rejected)
        print(summary)
        for row in rejected:
            print("  line %d: %s" % (row.line, row.reason))
    return status


if __name__ == "__main__":
    sys.exit(main())
