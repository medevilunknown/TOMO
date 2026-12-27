import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from stallbook import closing  # noqa: E402
from stallbook.ledger import card_fee, figures  # noqa: E402
from stallbook.reader import parse_cents, parse_date  # noqa: E402
from stallbook.stock import stock  # noqa: E402

HEAD = "till,date,receipt,line,item,qty,price,seller\n"


class Shop(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.data = folder.name
        os.mkdir(os.path.join(self.data, "exports"))

    def write(self, name, text):
        with open(os.path.join(self.data, name), "w", encoding="utf-8") as handle:
            handle.write(text)

    def test_overlapping_exports_count_once(self):
        first = "T1,2025-03-03,1,1,mug,2,12.50,Ana\n"
        self.write("exports/2025-03-05.csv", HEAD + first)
        self.write("exports/2025-03-09.csv",
                   HEAD + first + "T1,2025-03-03,2,1,bowl,1,30.00,Ben\n")
        result = figures(self.data, "2025-03")
        self.assertEqual(result["gross"], 5500)
        self.assertEqual(result["sellers"], {"Ana": 2500, "Ben": 3000})

    def test_newest_export_wins(self):
        self.write("exports/2025-03-05.csv", HEAD + "T1,2025-03-03,1,1,mug,1,12.50,Ana\n")
        self.write("exports/2025-03-09.csv", HEAD + "T1,2025-03-03,1,1,mug,1,11.00,Ana\n")
        self.assertEqual(figures(self.data, "2025-03")["gross"], 1100)

    def test_receipt_numbers_restart_every_morning(self):
        self.write("exports/2025-03-05.csv", HEAD + "T1,2025-03-03,1,1,mug,1,12.50,Ana\n"
                                                    "T1,2025-03-04,1,1,bowl,1,30.00,Ben\n")
        self.write("refunds.csv", "date,till,sale_date,receipt,line,qty\n"
                                  "2025-03-05,T1,2025-03-03,1,1,1\n")
        self.write("stock.csv", "item,counted_on,qty\nmug,2025-03-01,5\nbowl,2025-03-01,5\n")
        result = figures(self.data, "2025-03")
        self.assertEqual(result["gross"], 4250)
        self.assertEqual(result["sellers"], {"Ana": 0, "Ben": 3000})
        self.assertEqual(stock(self.data), {"mug": 5, "bowl": 4})

    def test_refund_belongs_to_the_month_it_was_paid(self):
        self.write("exports/2025-03-05.csv", HEAD + "T1,2025-02-27,4,1,mug,2,12.50,Ana\n")
        self.write("refunds.csv", "date,till,sale_date,receipt,line,qty\n"
                                  "2025-03-01,T1,2025-02-27,4,1,1\n")
        self.assertEqual(figures(self.data, "2025-02")["refunds"], 0)
        self.assertEqual(figures(self.data, "2025-03")["refunds"], 1250)

    def test_stock_since_last_count(self):
        self.write("exports/2025-03-05.csv", HEAD + "T1,2025-03-01,1,1,mug,2,12.50,Ana\n"
                                                    "T1,2025-03-03,2,1,mug,3,12.50,Ana\n")
        self.write("stock.csv", "item,counted_on,qty\nmug,2025-03-02,10\n")
        self.assertEqual(stock(self.data), {"mug": 7})

    def test_closed_month_does_not_move(self):
        self.write("exports/2025-03-05.csv", HEAD + "T1,2025-03-03,1,1,mug,1,12.50,Ana\n")
        closing.close(self.data, "2025-03")
        self.write("exports/2025-03-09.csv", HEAD + "T1,2025-03-04,9,1,mug,1,12.50,Ana\n")
        self.assertEqual(closing.month_figures(self.data, "2025-03")["gross"], 1250)
        closing.reopen(self.data, "2025-03")
        self.assertEqual(closing.month_figures(self.data, "2025-03")["gross"], 2500)


class Parsing(unittest.TestCase):
    def test_both_date_formats(self):
        self.assertEqual(parse_date("21/02/2025"), parse_date("2025-02-21"))

    def test_cents(self):
        self.assertEqual(parse_cents("12.5"), 1250)

    def test_fee_is_rounded_half_to_even(self):
        self.assertEqual(card_fee(20000), 350)
        self.assertEqual(card_fee(200), 4)
        self.assertEqual(card_fee(1000), 18)
        self.assertEqual(card_fee(3000), 52)


if __name__ == "__main__":
    unittest.main()
