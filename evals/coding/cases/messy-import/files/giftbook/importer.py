"""Reads the files that the branches send."""
import csv
import datetime
import os
from decimal import Decimal, InvalidOperation


class BadFile(Exception):
    pass


def branch_of(path):
    return os.path.basename(path).split("-")[0].lower()


def import_file(ledger, path):
    """Add the gifts in a file to the ledger. Returns how many were added and known."""
    branch = branch_of(path)
    added = known = 0
    with open(path, newline="", encoding="utf-8") as f:
        for number, row in enumerate(csv.DictReader(f), 2):
            try:
                date = datetime.date(*map(int, row["date"].split("-")))
                amount = Decimal(row["amount"])
                donor, receipt = row["donor"], row["receipt"]
            except (KeyError, ValueError, TypeError, InvalidOperation):
                raise BadFile("cannot read line %d" % number)
            if receipt and ledger.has_receipt(branch, receipt):
                known += 1
                continue
            ledger.gifts.append({
                "date": date.isoformat(), "branch": branch, "donor": donor,
                "amount": "%.2f" % amount, "currency": "GBP", "receipt": receipt})
            added += 1
    return added, known
