import argparse
import csv
import os
import sys

from .store import Refused, Store


def quantity(text):
    number = int(text)
    if number <= 0:
        raise ValueError(text)
    return number


def read_delivery(path):
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            try:
                yield row["sku"], quantity(row["qty"]), row["place"]
            except (KeyError, TypeError, ValueError):
                raise Refused("%s: cannot read %r" % (path, dict(row)))


def main(argv=None):
    parser = argparse.ArgumentParser(prog="stockroom")
    parser.add_argument("--data", default=os.environ.get("STOCKROOM_DATA", "data"))
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("receive", "ship"):
        command = commands.add_parser(name)
        command.add_argument("sku")
        command.add_argument("qty", type=quantity)
        command.add_argument("place")
    move = commands.add_parser("move")
    move.add_argument("sku")
    move.add_argument("qty", type=quantity)
    move.add_argument("source")
    move.add_argument("target")
    delivery = commands.add_parser("delivery")
    delivery.add_argument("note")
    delivery.add_argument("file")
    commands.add_parser("show")
    commands.add_parser("history")
    args = parser.parse_args(argv)

    try:
        store = Store(args.data)
        if args.command == "receive":
            store.receive(args.sku, args.qty, args.place)
        elif args.command == "ship":
            store.ship(args.sku, args.qty, args.place)
        elif args.command == "move":
            store.move(args.sku, args.qty, args.source, args.target)
        elif args.command == "delivery":
            if store.delivery(args.note, read_delivery(args.file)):
                print("booked %s" % args.note)
            else:
                print("%s was already booked" % args.note)
        elif args.command == "show":
            for sku, place, qty in store.totals():
                print("%s\t%s\t%d" % (sku, place, qty))
        elif args.command == "history":
            for line in store.history():
                print("%(when)s  %(kind)-8s  %(qty)+5d  %(sku)s  %(place)s" % line)
    except (Refused, OSError) as problem:
        print("stockroom: %s" % problem, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
