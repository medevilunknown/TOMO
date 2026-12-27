"""Works out the figures of a month."""

import logging
from decimal import ROUND_HALF_EVEN, Decimal

from .reader import read_lines, read_refunds

FEE_RATE = Decimal("0.0175")
log = logging.getLogger("stallbook")


def card_fee(cents):
    return int((cents * FEE_RATE).quantize(Decimal(1), rounding=ROUND_HALF_EVEN))


def sales_by_key(data):
    """The sales without the repeats. The newest export wins."""
    lines = read_lines(data)
    sales = {}
    for line in lines:
        sales[(line.till, line.date, line.receipt, line.line)] = line
    log.info("read %d lines, kept %d", len(lines), len(sales))
    return sales


def month_of(date):
    return date.strftime("%Y-%m")


def figures(data, month):
    """Everything we freeze when a month is closed, in cents."""
    sales = sales_by_key(data)
    gross = 0
    refunded = 0
    sellers = {}
    for sale in sales.values():
        if month_of(sale.date) == month:
            amount = sale.qty * sale.cents
            gross += amount
            sellers[sale.seller] = sellers.get(sale.seller, 0) + amount
    for refund in read_refunds(data):
        if month_of(refund.date) != month:
            continue
        sale = sales.get((refund.till, refund.sale_date, refund.receipt, refund.line))
        if sale is None:
            log.warning("refund without a sale: %s", refund)
            continue
        amount = refund.qty * sale.cents
        refunded += amount
        sellers[sale.seller] = sellers.get(sale.seller, 0) - amount
    fee = card_fee(gross)
    return {"month": month, "gross": gross, "refunds": refunded, "fee": fee,
            "net": gross - refunded - fee, "sellers": sellers}
