import unittest

from deskbook.bookings import Bookings, Clash


class BookingsTest(unittest.TestCase):
    def test_book_and_cancel(self):
        bookings = Bookings()
        booking = bookings.add("A1", "2031-05-12", "amir")
        self.assertEqual(bookings.list("2031-05-12"), [booking])
        bookings.remove(booking["id"])
        self.assertEqual(bookings.list(), [])

    def test_desk_is_taken(self):
        bookings = Bookings()
        bookings.add("A1", "2031-05-12", "amir")
        with self.assertRaises(Clash):
            bookings.add("A1", "2031-05-12", "bea")


if __name__ == "__main__":
    unittest.main()
