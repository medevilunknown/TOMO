import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

from stockroom.store import Refused, Store

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class StoreTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = os.path.join(folder.name, "data")
        self.store = Store(self.folder)

    def test_receive_ship_move(self):
        self.store.receive("TEA-250", 40, "cellar")
        self.store.move("TEA-250", 10, "cellar", "shop")
        self.store.ship("TEA-250", 2, "shop")
        self.assertEqual(self.store.totals(),
                         [("TEA-250", "cellar", 30), ("TEA-250", "shop", 8)])
        self.assertEqual([line["qty"] for line in self.store.history()], [40, -10, 10, -2])

    def test_not_enough(self):
        self.store.receive("TEA-250", 1, "shop")
        with self.assertRaises(Refused):
            self.store.ship("TEA-250", 2, "shop")
        self.assertEqual(self.store.totals(), [("TEA-250", "shop", 1)])

    def test_delivery_is_booked_once(self):
        items = [("TEA-250", 5, "cellar"), ("SOAP-3", 2, "shop")]
        self.assertTrue(self.store.delivery("DN-1", items))
        self.assertFalse(self.store.delivery("DN-1", items))
        self.assertEqual(self.store.totals(), [("SOAP-3", "shop", 2), ("TEA-250", "cellar", 5)])

    def test_command_line(self):
        def run(*args):
            return subprocess.run([sys.executable, "-m", "stockroom", "--data", self.folder, *args],
                                  cwd=ROOT, stdout=subprocess.PIPE, universal_newlines=True)
        self.assertEqual(run("receive", "SOAP-3", "4", "shop").returncode, 0)
        self.assertEqual(run("ship", "SOAP-3", "9", "shop").returncode, 1)
        self.assertEqual(run("show").stdout, "SOAP-3\tshop\t4\n")

    def test_everybody_at_once(self):
        commands = [subprocess.Popen(
            [sys.executable, "-m", "stockroom", "--data", self.folder, "receive", "TEA-250", "1",
             "shop"], cwd=ROOT) for _ in range(12)]
        self.assertEqual([command.wait() for command in commands], [0] * 12)
        self.assertEqual(self.store.totals(), [("TEA-250", "shop", 12)])

    def test_sample_folder(self):
        shutil.copytree(os.path.join(ROOT, "sample"), self.folder, dirs_exist_ok=True)
        self.assertIn(("HONEY-500", "shop", 6), self.store.totals())
        self.assertNotIn("RICE-2000", [sku for sku, _, _ in self.store.totals()])
        self.store.receive("RICE-2000", 1, "shop")
        self.assertIn(("RICE-2000", "shop", 1), self.store.totals())
        with open(self.store.stock_path) as f:
            self.assertEqual(json.load(f)["notes"], ["DN-1042", "DN-1043"])
        self.assertFalse(self.store.delivery("DN-1043", [("OAT-1000", 18, "cellar")]))

    def test_edited_history(self):
        self.store.receive("TEA-250", 1, "shop")
        with open(self.store.history_path) as f:
            line = f.read()
        with open(self.store.history_path, "w") as f:
            f.write(line + "oops\n" + line)
        with self.assertRaisesRegex(Refused, "line 2"):
            self.store.receive("TEA-250", 1, "shop")


if __name__ == "__main__":
    unittest.main()
