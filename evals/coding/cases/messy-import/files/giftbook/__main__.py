import argparse
import sys

from .importer import BadFile, import_file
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
        for branch, total in ledger.totals():
            print("%s\t%s" % (branch, total))
        return 0
    for path in args.files:
        try:
            added, known = import_file(ledger, path)
        except BadFile as problem:
            print("giftbook: %s: %s" % (path, problem), file=sys.stderr)
            return 1
        if not args.dry_run:
            ledger.save()
        print("%s: %d added, %d already known" % (path, added, known))
    return 0


if __name__ == "__main__":
    sys.exit(main())
