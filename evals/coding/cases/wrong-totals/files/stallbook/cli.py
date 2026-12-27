import argparse
import json
import logging
import re
import sys

from . import closing
from .stock import stock


def money(cents):
    sign = "-" if cents < 0 else ""
    return "%s%d.%02d" % (sign, abs(cents) // 100, abs(cents) % 100)


def month(text):
    if not re.match(r"^\d{4}-(0[1-9]|1[0-2])$", text):
        raise argparse.ArgumentTypeError("write the month like 2025-03")
    return text


def show(result, as_json):
    if as_json:
        print(json.dumps(result, sort_keys=True))
        return
    for name, value in result.items():
        print("%-18s %10s" % (name, value))


def main(argv=None):
    parser = argparse.ArgumentParser(prog="stallbook")
    parser.add_argument("--data", default="data")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--verbose", action="store_true")
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("report", "sellers", "close", "reopen"):
        commands.add_parser(name).add_argument("month", type=month)
    commands.add_parser("stock")
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO if args.verbose else logging.WARNING)

    try:
        if args.command == "stock":
            show(stock(args.data), args.json)
        elif args.command == "reopen":
            closing.reopen(args.data, args.month)
            print(args.month + " is open again")
        elif args.command == "close":
            closing.close(args.data, args.month)
            print(args.month + " is closed")
        else:
            found = closing.month_figures(args.data, args.month)
            if args.command == "sellers":
                show({name: money(found["sellers"][name])
                      for name in sorted(found["sellers"])}, args.json)
            else:
                result = {"month": args.month,
                          "closed": closing.is_closed(args.data, args.month)}
                for name in ("gross", "refunds", "fee", "net"):
                    result[name] = money(found[name])
                show(result, args.json)
    except (OSError, ValueError) as error:
        print("stallbook: %s" % error, file=sys.stderr)
        return 1
    return 0
