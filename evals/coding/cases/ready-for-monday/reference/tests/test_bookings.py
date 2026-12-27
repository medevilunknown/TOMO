import tempfile
import unittest

from deskbook.bookings import Bookings, Clash, Invalid, NotYours


class BookingsTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = folder.name
        self.bookings = Bookings(self.folder)

    def test_book_and_cancel(self):
        booking = self.bookings.add("A1", "2031-05-12", "amir")
        self.assertEqual(self.bookings.list("2031-05-12"), [booking])
        self.bookings.remove(booking["id"], "amir")
        self.assertEqual(self.bookings.list(), [])

    def test_clashes(self):
        self.bookings.add("A1", "2031-05-12", "amir")
        with self.assertRaises(Clash):
            self.bookings.add("A1", "2031-05-12", "bea")
        with self.assertRaises(Clash):
            self.bookings.add("A2", "2031-05-12", "amir")

    def test_days(self):
        for date in ("2031-02-30", "2020-01-01", "20310512", "soon", None, 5):
            with self.assertRaises(Invalid):
                self.bookings.add("A1", date, "amir")

    def test_only_your_own(self):
        booking = self.bookings.add("A1", "2031-05-12", "amir")
        with self.assertRaises(NotYours):
            self.bookings.remove(booking["id"], "bea")

    def test_still_there_after_restart(self):
        booking = self.bookings.add("A1", "2031-05-12", "amir")
        self.assertEqual(Bookings(self.folder).list(), [booking])


if __name__ == "__main__":
    unittest.main()
