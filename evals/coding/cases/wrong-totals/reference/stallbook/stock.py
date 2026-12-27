"""Pieces left on the shelf."""

import os

from .ledger import sales_by_key
from .reader import parse_date, read_refunds, rows


def stock(data):
    counted = {}
    left = {}
    for row in rows(os.path.join(data, "stock.csv")):
        counted[row["item"]] = parse_date(row["counted_on"])
        left[row["item"]] = int(row["qty"])

    sales = sales_by_key(data)
    for sale in sales.values():
        if sale.item in left and sale.date >= counted[sale.item]:
            left[sale.item] -= sale.qty

    for refund in read_refunds(data):
        sale = sales.get(refund.sale)
        if sale and sale.item in left and refund.date >= counted[sale.item]:
            left[sale.item] += refund.qty
    return left
