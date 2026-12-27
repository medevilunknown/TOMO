"""Closed months: figures that no longer move."""

import json
import os

from .ledger import figures


def path_for(data, month):
    return os.path.join(data, "closed", month + ".json")


def is_closed(data, month):
    return os.path.exists(path_for(data, month))


def month_figures(data, month):
    if is_closed(data, month):
        with open(path_for(data, month), encoding="utf-8") as handle:
            return json.load(handle)
    return figures(data, month)


def close(data, month):
    if is_closed(data, month):
        raise ValueError(month + " is already closed")
    result = figures(data, month)
    os.makedirs(os.path.join(data, "closed"), exist_ok=True)
    with open(path_for(data, month), "w", encoding="utf-8") as handle:
        json.dump(result, handle, indent=2, sort_keys=True)
        handle.write("\n")
    return result


def reopen(data, month):
    if not is_closed(data, month):
        raise ValueError(month + " is not closed")
    os.remove(path_for(data, month))
