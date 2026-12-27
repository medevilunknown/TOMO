"""Pieces left on the shelf."""

import os

from .reader import export_files, parse_date, read_refunds, rows


def stock(data):
    counted = {}
    left = {}
    for row in rows(os.path.join(data, "stock.csv")):
        counted[row["item"]] = parse_date(row["counted_on"])
        left[row["item"]] = int(row["qty"])

    items = {}
    for path in export_files(data):
        for row in rows(path):
            key = (row["till"], row["receipt"], row["line"])
            if key in items:
                continue  # already had it from an earlier export
            items[key] = row["item"]
            item = row["item"]
            if item in left and parse_date(row["date"]) >= counted[item]:
                left[item] -= int(row["qty"])

    for refund in read_refunds(data):
        item = items.get((refund.till, str(refund.receipt), str(refund.line)))
        if item in left and refund.date >= counted[item]:
            left[item] += refund.qty
    return left
