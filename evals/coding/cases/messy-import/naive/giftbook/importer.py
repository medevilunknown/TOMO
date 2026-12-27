"""Reads the files that the branches send."""
import csv
import datetime
import io
import os
import re
from decimal import Decimal, InvalidOperation

NAMES = {
    "gift date": "date", "date du don": "date", "date (m/d/y)": "date",
    "name": "donor", "donateur": "donor", "gift": "amount", "montant": "amount",
    "devise": "currency", "receipt no.": "receipt", "reçu": "receipt"}


class BadFile(Exception):
    pass


def branch_of(path):
    return os.path.basename(path).split("-")[0].lower()


def read_text(path):
    with open(path, "rb") as f:
        data = f.read()
    for encoding in ("utf-16",) if data[:2] in (b"\xff\xfe", b"\xfe\xff") else (
            "utf-8-sig", "cp1252"):
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            pass
    raise BadFile("unknown encoding")


def parse_date(text, month_first):
    text = text.strip()
    if text.isdigit():
        return datetime.date(1899, 12, 30) + datetime.timedelta(int(text))
    a, b, c = map(int, re.split("[/.-]", text))
    if a > 31:
        return datetime.date(a, b, c)
    if c < 100:
        c += 2000
    return datetime.date(c, a, b) if month_first else datetime.date(c, b, a)


def parse_amount(text):
    text = re.sub(r"[\s£€$]", "", text)
    negative = text.startswith("(")
    text = text.strip("()")
    if re.search(r",\d{1,2}$", text):
        text = text.replace(".", "").replace(",", ".")
    amount = Decimal(text.replace(",", ""))
    return -amount if negative else amount


def import_file(ledger, path):
    """Add the gifts in a file. Returns how many were added, known, and the bad rows."""
    branch = branch_of(path)
    lines = read_text(path).splitlines()
    names = []
    for start, line in enumerate(lines):
        delimiter = max(",;\t", key=line.count)
        cells = next(csv.reader([line], delimiter=delimiter), [])
        header = [NAMES.get(c.strip().lower(), c.strip().lower()) for c in cells]
        if "date" in header and "amount" in header:
            names = cells
            break
    else:
        raise BadFile("no header")
    month_first = "m/d/y" in line.lower()
    added = known = 0
    rejected = []
    reader = csv.reader(io.StringIO("\n".join(lines[start + 1:])), delimiter=delimiter)
    for number, cells in enumerate(reader, start + 2):
        row = dict(zip(header, cells))
        if not cells or cells[0].strip().lower() == "total":
            continue
        try:
            date = parse_date(row["date"], month_first)
            amount = parse_amount(row["amount"])
        except (KeyError, ValueError, TypeError, InvalidOperation) as problem:
            rejected.append(cells + [number, str(problem) or "bad row"])
            continue
        currency = row.get("currency", "").strip()
        if not currency:
            currency = "EUR" if "€" in row["amount"] else "USD" if "$" in row["amount"] else "GBP"
        gift = {"date": date.isoformat(), "branch": branch,
                "donor": row.get("donor", "").strip() or "Anonymous", "amount": "%.2f" % amount,
                "currency": currency, "receipt": row.get("receipt", "").strip()}
        if gift in ledger.gifts or gift["receipt"] and ledger.has_receipt(branch, gift["receipt"]):
            known += 1
            continue
        ledger.gifts.append(gift)
        added += 1
    if rejected:
        target = os.path.splitext(path)[0] + ".rejected.csv"
        with open(target, "w", newline="", encoding="utf-8") as f:
            csv.writer(f).writerows([names + ["line", "reason"]] + rejected)
    return added, known, rejected
