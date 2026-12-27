import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from deskline.api import read_filters  # noqa: E402
from deskline.service import Desk, DeskError  # noqa: E402
from deskline.store import Store  # noqa: E402


class DeskTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.store = Store(os.path.join(folder.name, "desk.db"))
        self.addCleanup(self.store.close)
        self.store.migrate()
        self.ana = Desk(self.store, "ana", "admin")
        self.ben = Desk(self.store, "ben", "member")
        self.cem = Desk(self.store, "cem", "member")
        self.vic = Desk(self.store, "vic", "viewer")

    def refused(self, code, call, *args):
        with self.assertRaises(DeskError) as caught:
            call(*args)
        self.assertEqual(caught.exception.code, code)

    def test_create_and_close(self):
        ticket = self.ben.create({"title": "Printer"})
        closed = self.ben.act(ticket["id"], "close")
        self.assertEqual((closed["status"], closed["version"]), ("closed", 2))
        self.assertEqual(self.ben.act(ticket["id"], "close")["version"], 2)
        self.assertEqual([entry["action"] for entry in self.ben.history(ticket["id"])],
                         ["create", "close"])

    def test_who_may_change(self):
        ticket = self.ben.create({"title": "Printer"})
        self.refused("forbidden", self.cem.act, ticket["id"], "close")
        self.refused("forbidden", self.vic.act, ticket["id"], "close")
        self.assertEqual(self.ana.act(ticket["id"], "close")["status"], "closed")

    def test_private(self):
        ticket = self.ben.create({"title": "Salary", "private": True})
        self.refused("not_found", self.cem.get, ticket["id"])
        self.refused("not_found", self.cem.act, ticket["id"], "close")
        self.assertEqual(self.cem.list({}, 0, 20)["total"], 0)

    def test_pages(self):
        for number in range(5):
            self.ben.create({"title": "Ticket %d" % number})
        page = self.vic.list({}, 0, 3)
        self.assertEqual((len(page["tickets"]), page["total"], page["next"]), (3, 5, 3))
        self.assertIsNone(self.vic.list({}, 3, 3)["next"])

    def test_pins(self):
        ids = [self.ben.create({"title": "T"})["id"] for _ in range(4)]
        self.ben.batch("pin", ids[:3])
        self.refused("conflict", self.ben.act, ids[3], "pin")
        self.assertFalse(self.ben.act(ids[0], "close")["pinned"])
        self.refused("conflict", self.ben.act, ids[0], "pin")
        self.assertTrue(self.ben.act(ids[3], "pin")["pinned"])

    def test_batch_is_all_or_nothing(self):
        mine = self.ben.create({"title": "Mine"})
        other = self.cem.create({"title": "Other"})
        self.refused("forbidden", self.ben.batch, "close", [mine["id"], other["id"]])
        self.assertEqual(self.ben.get(mine["id"])["status"], "open")

    def test_export_and_import(self):
        ticket = self.ben.create({"title": "A, \"b\"", "body": "two\nlines"})
        self.ben.act(ticket["id"], "pin")
        text = self.ana.export()
        self.ben.act(ticket["id"], "close")
        self.assertEqual(self.ana.import_csv(text), {"imported": 1})
        back = self.ana.get(ticket["id"])
        self.assertEqual((back["body"], back["status"], back["pinned"]),
                         ("two\nlines", "open", True))

    def test_archive(self):
        ids = [self.ben.create({"title": "T%d" % n})["id"] for n in range(5)]
        self.ben.act(ids[0], "pin")
        gone = self.ben.act(ids[0], "archive")
        self.assertEqual((gone["archived"], gone["pinned"]), (True, False))
        self.refused("conflict", self.ben.act, ids[0], "pin")
        self.refused("forbidden", self.cem.act, ids[1], "archive")
        page = self.vic.list({}, 0, 4)
        self.assertEqual((len(page["tickets"]), page["total"], page["next"]), (4, 4, None))
        self.assertEqual(self.vic.stats(), {"open": 4, "closed": 0})
        found = self.vic.list({"archived": True}, 0, 20)["tickets"]
        self.assertEqual([ticket["id"] for ticket in found], [ids[0]])
        self.assertFalse(self.ben.act(ids[0], "unarchive")["archived"])
        self.assertEqual(self.vic.list({}, 0, 20)["total"], 5)

    def test_archive_survives_export_and_import(self):
        ticket = self.ben.create({"title": "Old"})
        self.ben.act(ticket["id"], "archive")
        text = self.ana.export()
        self.ben.act(ticket["id"], "unarchive")
        self.ana.import_csv(text)
        self.assertTrue(self.ana.get(ticket["id"])["archived"])
        before = "\n".join(line.rsplit(",", 1)[0] for line in text.splitlines())
        self.ana.import_csv(before)
        self.assertFalse(self.ana.get(ticket["id"])["archived"])

    def test_filters(self):
        self.assertEqual(read_filters({"pinned": "true"}), {"pinned": True})
        self.assertRaises(DeskError, read_filters, {"pinned": "yes"})


if __name__ == "__main__":
    unittest.main()
