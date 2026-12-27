"""Reads the files that the branches send, see docs/branch-files.md."""
import codecs
import collections
import csv
import datetime
import io
import os
import re
import unicodedata
from decimal import Decimal

NAMES = {
    "date": "date", "gift date": "date", "date du don": "date", "date (m/d/y)": "date",
    "donor": "donor", "name": "donor", "donateur": "donor",
    "amount": "amount", "gift": "amount", "montant": "amount",
    "currency": "currency", "devise": "currency",
    "receipt": "receipt", "receipt no.": "receipt", "receipt no": "receipt", "reçu": "receipt",
}
SIGNS = {"£": "GBP", "€": "EUR", "$": "USD"}
FIRST_EXCEL_DAY = datetime.date(1899, 12, 30)

Result = collections.namedtuple("Result", "added known rejected")
Rejected = collections.namedtuple("Rejected", "line reason cells")


class BadFile(Exception):
    """Nothing in the file can be used."""


class BadRow(Exception):
    pass


def tidy(text):
    """For comparing: one way to store accents, no capitals, no extra spaces."""
    return " ".join(unicodedata.normalize("NFC", text).casefold().split())


def branch_of(path):
    return os.path.basename(path).split("-")[0].strip().lower()


def read_text(path):
    try:
        with open(path, "rb") as f:
            data = f.read()
    except OSError as problem:
        raise BadFile(problem.strerror or str(problem))
    try:
        if data.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)):
            return data.decode("utf-16")
        try:
            return data.decode("utf-8-sig")
        except UnicodeDecodeError:
            return data.decode("cp1252")
    except UnicodeDecodeError:
        raise BadFile("cannot make out the characters")


def read_rows(text):
    """Returns the column names and (line, cells) for each row below them."""
    for delimiter in ",;\t":
        reader = csv.reader(io.StringIO(text, newline=""), delimiter=delimiter)
        header, rows, line = None, [], 1
        try:
            for cells in reader:
                if header is None:
                    found = [NAMES.get(tidy(cell)) for cell in cells]
                    if "date" in found and "amount" in found:
                        header = cells
                elif any(cell.strip() for cell in cells):
                    rows.append((line, cells))
                line = reader.line_num + 1
        except csv.Error:
            continue
        if header is not None:
            return header, rows
    raise BadFile("there are no columns for the date and the amount")


def read_date(text, month_first):
    text = text.strip()
    match = re.fullmatch(r"(\d{1,4})([/.-])(\d{1,2})\2(\d{4}|\d{2})", text, re.ASCII)
    try:
        if re.fullmatch(r"\d{5}", text, re.ASCII):
            date = FIRST_EXCEL_DAY + datetime.timedelta(int(text))
        elif match and len(match.group(1)) == 4:
            date = datetime.date(int(match.group(1)), int(match.group(3)), int(match.group(4)))
        elif match and len(match.group(1)) <= 2:
            first, second, year = (int(match.group(i)) for i in (1, 3, 4))
            day, month = (second, first) if month_first else (first, second)
            date = datetime.date(year + 2000 if year < 100 else year, month, day)
        else:
            raise ValueError
    except ValueError:
        raise BadRow("cannot read the date %r" % text)
    if date > datetime.date.today():
        raise BadRow("the date %s is still to come" % date)
    return date.isoformat()


def read_amount(text):
    """Returns the amount and the currency of the sign with it, or None."""
    problem = BadRow("cannot read the amount %r" % text.strip())
    rest = re.sub(r"\s", "", text).replace("\u2212", "-")
    signs = [sign for sign in rest if sign in SIGNS]
    if len(signs) > 1:
        raise problem
    rest = re.sub("[£€$]", "", rest)
    negative = False
    if rest.startswith("(") and rest.endswith(")"):
        negative, rest = True, rest[1:-1]
    elif rest.startswith("-") or rest.endswith("-"):
        negative, rest = True, rest[1:] if rest.startswith("-") else rest[:-1]
    match = re.fullmatch(r"(\d+|\d{1,3}(?:,\d{3})+|\d{1,3}(?:\.\d{3})+)(?:([.,])(\d{1,2}))?",
                         rest, re.ASCII)
    if not match or (match.group(2) and match.group(2) in match.group(1)):
        raise problem
    amount = Decimal(re.sub("[.,]", "", match.group(1)) + "." + (match.group(3) or "0"))
    amount = amount.quantize(Decimal("0.01"))
    return -amount if negative else amount, SIGNS[signs[0]] if signs else None


def read_currency(text, sign):
    code = text.strip().upper()
    code = SIGNS.get(code, code)
    if code and code not in SIGNS.values():
        raise BadRow("unknown currency %r" % text.strip())
    if code and sign and code != sign:
        raise BadRow("the amount is in %s, but the currency column says %s" % (sign, code))
    return code or sign or "GBP"


def is_total(cells):
    first = next(cell for cell in cells if cell.strip())
    return re.match(r"total\b", tidy(first)) is not None


def check_total(cells, column, amounts):
    try:
        total = read_amount(cells[column])[0]
    except (BadRow, IndexError):
        raise BadFile("cannot read the total")
    if None not in amounts and total != sum(amounts):
        raise BadFile("the total is %s, but the lines add up to %s" % (total, sum(amounts)))


def receipt_key(gift):
    return gift["branch"], re.sub(r"\s", "", gift["receipt"]).casefold()


def tin_key(gift):
    return (gift["branch"], gift["date"], tidy(gift["donor"]), Decimal(gift["amount"]),
            gift["currency"])


def import_file(ledger, path):
    """Add the gifts in a file to the ledger, or nothing at all if it raises BadFile."""
    branch = branch_of(path)
    header, rows = read_rows(read_text(path))
    names = [NAMES.get(tidy(cell)) for cell in header]
    where = {name: names.index(name) for name in names if name}
    month_first = tidy(header[where["date"]]) == "date (m/d/y)"

    with_receipt = {receipt_key(gift): gift for gift in ledger.gifts if gift["receipt"].strip()}
    in_ledger = collections.Counter(
        tin_key(gift) for gift in ledger.gifts if not gift["receipt"].strip())
    in_file = collections.Counter()
    new, known, rejected, amounts = [], 0, [], []
    for line, cells in rows:
        if is_total(cells):
            check_total(cells, where["amount"], amounts)
            continue

        def cell(name):
            return cells[where[name]] if name in where and where[name] < len(cells) else ""
        amounts.append(None)
        try:
            if len(cells) > len(header) and any(extra.strip() for extra in cells[len(header):]):
                raise BadRow("there are more cells than columns")
            amount, sign = read_amount(cell("amount"))
            amounts[-1] = amount
            gift = {
                "date": read_date(cell("date"), month_first), "branch": branch,
                "donor": " ".join(unicodedata.normalize("NFC", cell("donor")).split())
                or "Anonymous",
                "amount": "%.2f" % amount, "currency": read_currency(cell("currency"), sign),
                "receipt": cell("receipt").strip()}
            if gift["receipt"]:
                before = with_receipt.setdefault(receipt_key(gift), gift)
                if before is gift:
                    new.append(gift)
                    continue
                for name in ("date", "amount", "currency"):
                    if before[name] != gift[name]:
                        raise BadRow("receipt %s is known with %s %s"
                                     % (gift["receipt"], name, before[name]))
                known += 1
            else:
                key = tin_key(gift)
                in_file[key] += 1
                if in_file[key] > in_ledger[key]:
                    new.append(gift)
                else:
                    known += 1
        except BadRow as problem:
            rejected.append(Rejected(line, str(problem), cells))
    ledger.gifts.extend(new)
    return Result(len(new), known, (header, rejected))


def rejected_path(path):
    return os.path.splitext(path)[0] + ".rejected.csv"


def write_rejected(path, header, rejected):
    """Write the rows to correct next to the file. Without any, remove an old list."""
    target = rejected_path(path)
    if not rejected:
        if os.path.exists(target):
            os.remove(target)
        return
    # A list that comes back has these columns already.
    keep = [i for i, name in enumerate(header) if tidy(name) not in ("line", "reason")]
    temporary = target + ".tmp"
    with open(temporary, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([header[i] for i in keep] + ["line", "reason"])
        for row in rejected:
            writer.writerow([row.cells[i] if i < len(row.cells) else "" for i in keep]
                            + [row.line, row.reason])
    os.replace(temporary, target)
