import contextlib
import csv
import io
import os
import shutil
import tempfile
import unittest
from decimal import Decimal

from giftbook.__main__ import main
from giftbook.importer import BadRow, read_amount, read_date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

FEBRUARY = """date,donor,amount,receipt
2025-02-03,Ann Lee,25.00,LDS-0001
2025-02-14,Raj Patel,120.50,LDS-0002
"""


class ImportTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = folder.name
        self.ledger = os.path.join(self.folder, "ledger.csv")

    def write(self, name, text):
        path = os.path.join(self.folder, name)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        return path

    def run_main(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            status = main(["--ledger", self.ledger, *args])
        return status, out.getvalue()

    def gifts(self):
        with open(self.ledger, newline="", encoding="utf-8") as f:
            return list(csv.DictReader(f))

    def test_import_twice(self):
        path = self.write("leeds-2025-02.csv", FEBRUARY)
        status, out = self.run_main("import", path)
        self.assertEqual(status, 0)
        self.assertIn("2 added, 0 already known", out)
        self.assertIn("0 added, 2 already known", self.run_main("import", path)[1])
        self.assertEqual([gift["amount"] for gift in self.gifts()], ["25.00", "120.50"])

    def test_dry_run(self):
        path = self.write("leeds-2025-02.csv", FEBRUARY)
        self.assertEqual(self.run_main("import", "--dry-run", path)[0], 0)
        self.assertFalse(os.path.exists(self.ledger))

    def test_report(self):
        self.run_main("import", self.write("leeds-2025-02.csv", FEBRUARY))
        out = self.run_main("report")[1]
        self.assertIn("leeds", out)
        self.assertIn("145.50", out)

    def sample(self, name):
        return shutil.copy(os.path.join(ROOT, "samples", name), self.folder)

    def test_samples(self):
        paths = [self.sample(name) for name in sorted(os.listdir(os.path.join(ROOT, "samples")))]
        self.assertEqual(self.run_main("import", *paths)[0], 1)
        gifts = self.gifts()
        self.assertEqual(len(gifts), 13)
        self.assertEqual(gifts[1], {
            "date": "2025-03-14", "branch": "boston", "donor": "Harbor Books",
            "amount": "2400.00", "currency": "USD", "receipt": "B-0010"})
        self.run_main("import", *paths)
        self.assertEqual(self.gifts(), gifts)
        self.assertEqual(self.run_main("report")[1].splitlines(), [
            "boston\tUSD\t2495.00", "leeds\tGBP\t1095.00", "lyon\tEUR\t1312.50"])

    def test_corrected_rows_come_back(self):
        self.run_main("import", self.sample("lyon-2025-03.csv"))
        path = os.path.join(self.folder, "lyon-2025-03.rejected.csv")
        with open(path, newline="", encoding="utf-8") as f:
            text = f.read()
        self.assertEqual(next(csv.DictReader(io.StringIO(text)))["line"], "6")
        self.write("lyon-2025-03.rejected.csv", text.replace("31.02.25", "30.03.25"))
        self.assertEqual(self.run_main("import", path)[0], 0)
        self.assertEqual(self.gifts()[-1]["date"], "2025-03-30")

    def test_no_old_list_of_rejects(self):
        path = self.write("leeds-2025-02.csv", FEBRUARY.replace("02-14", "02-31"))
        self.run_main("import", path)
        self.write("leeds-2025-02.csv", FEBRUARY)
        self.assertEqual(self.run_main("import", path)[0], 0)
        self.assertEqual(sorted(os.listdir(self.folder)), ["ledger.csv", "leeds-2025-02.csv"])

    def test_tin(self):
        rows = "date,amount\n" + "2025-03-05,5.00\n" * 2
        path = self.write("leeds-1.csv", rows)
        self.assertIn("2 added", self.run_main("import", path)[1])
        path = self.write("leeds-2.csv", rows + "2025-03-05,5.00\n")
        self.assertIn("1 added, 2 already known", self.run_main("import", path)[1])

    def test_changed_receipt(self):
        self.run_main("import", self.write("leeds-1.csv", FEBRUARY))
        changed = FEBRUARY.replace("25.00", "35.00").replace("LDS-0002", "lds - 0002")
        status, out = self.run_main("import", self.write("leeds-2.csv", changed))
        self.assertEqual(status, 1)
        self.assertIn("0 added, 1 already known, 1 rejected", out)

    def test_wrong_total_does_not_stop_other_files(self):
        bad = self.write("leeds-1.csv", FEBRUARY + "Total,,150.00,\n")
        good = self.write("lyon-1.csv", "date,amount\n2025-03-05,5.00\n")
        self.assertEqual(self.run_main("import", bad, good)[0], 1)
        self.assertEqual([gift["branch"] for gift in self.gifts()], ["lyon"])

    def test_dates(self):
        for text, month_first, date in (
                ("03/04/2025", False, "2025-04-03"), ("03/04/2025", True, "2025-03-04"),
                ("3.4.25", False, "2025-04-03"), ("2025-04-03", True, "2025-04-03"),
                ("45750", False, "2025-04-03")):
            self.assertEqual(read_date(text, month_first), date)
        for text in ("31/02/2025", "01/01/2099", "soon", ""):
            with self.assertRaises(BadRow):
                read_date(text, False)

    def test_amounts(self):
        for text, amount in (
                ("1,234.50", "1234.50"), ("1.234,50", "1234.50"), ("1\u202f234,50", "1234.50"),
                ("1,234", "1234"), ("12,5", "12.50"), ("(20.00)", "-20"), ("-£20", "-20"),
                ("1,234,567.89", "1234567.89")):
            self.assertEqual(read_amount(text)[0], Decimal(amount), text)
        for text in ("", "ten", "1.2345", "1,2,3", "12.34.56"):
            with self.assertRaises(BadRow):
                read_amount(text)


if __name__ == "__main__":
    unittest.main()
