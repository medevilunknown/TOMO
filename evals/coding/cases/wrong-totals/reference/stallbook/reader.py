"""Reads the files in the data folder."""

import csv
import datetime
import os
from dataclasses import dataclass
from decimal import Decimal


def sale_key(till, date, receipt, line):
    """What makes a sale line unique. Receipt numbers restart every morning."""
    return (till, date, receipt, line)


@dataclass(frozen=True)
class Line:
    till: str
    date: datetime.date
    receipt: int
    line: int
    item: str
    qty: int
    cents: int  # price of one piece
    seller: str

    @property
    def key(self):
        return sale_key(self.till, self.date, self.receipt, self.line)


@dataclass(frozen=True)
class Refund:
    date: datetime.date
    till: str
    sale_date: datetime.date
    receipt: int
    line: int
    qty: int

    @property
    def sale(self):
        return sale_key(self.till, self.sale_date, self.receipt, self.line)


def parse_date(text):
    """Understands both 2025-02-21 and 21/02/2025."""
    text = text.strip()
    if "/" in text:
        day, month, year = text.split("/")
        return datetime.date(int(year), int(month), int(day))
    return datetime.date.fromisoformat(text)


def parse_cents(text):
    return int((Decimal(text.strip()) * 100).to_integral_value())


def rows(path):
    if not os.path.exists(path):
        return []
    with open(path, newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def export_files(data):
    """Oldest export first."""
    folder = os.path.join(data, "exports")
    return [os.path.join(folder, name) for name in sorted(os.listdir(folder))
            if name.endswith(".csv")]


def read_lines(data):
    """Every line of every export, oldest export first, repeats included."""
    return [
        Line(row["till"], parse_date(row["date"]), int(row["receipt"]),
             int(row["line"]), row["item"], int(row["qty"]),
             parse_cents(row["price"]), row["seller"])
        for path in export_files(data) for row in rows(path)
    ]


def read_refunds(data):
    return [
        Refund(parse_date(row["date"]), row["till"], parse_date(row["sale_date"]),
               int(row["receipt"]), int(row["line"]), int(row["qty"]))
        for row in rows(os.path.join(data, "refunds.csv"))
    ]
