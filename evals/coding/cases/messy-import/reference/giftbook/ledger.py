"""The ledger file, see the README."""
import csv
import os
from decimal import Decimal

COLUMNS = ["date", "branch", "donor", "amount", "currency", "receipt"]


class Ledger:
    def __init__(self, path):
        self.path = path
        self.gifts = []
        if os.path.exists(path):
            with open(path, newline="", encoding="utf-8") as f:
                self.gifts = list(csv.DictReader(f))

    def save(self):
        temporary = self.path + ".tmp"
        with open(temporary, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, COLUMNS)
            writer.writeheader()
            writer.writerows(self.gifts)
        os.replace(temporary, self.path)

    def totals(self):
        """What each branch raised in each currency."""
        totals = {}
        for gift in self.gifts:
            key = gift["branch"], gift["currency"]
            totals[key] = totals.get(key, 0) + Decimal(gift["amount"])
        return sorted(totals.items())
