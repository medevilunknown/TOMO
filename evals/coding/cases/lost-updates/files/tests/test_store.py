import os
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


if __name__ == "__main__":
    unittest.main()
