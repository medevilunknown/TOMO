import contextlib
import csv
import io
import os
import tempfile
import unittest

from giftbook.__main__ import main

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


if __name__ == "__main__":
    unittest.main()
