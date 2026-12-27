"""The bookings themselves. Knows nothing about HTTP."""
import itertools

DESKS = ["A1", "A2", "A3", "B1", "B2", "B3"]


class Clash(Exception):
    """The desk is already taken on that day."""


class Bookings:
    def __init__(self):
        self._items = {}
        self._ids = itertools.count(1)

    def list(self, date=None):
        return [b for b in self._items.values() if date is None or b["date"] == date]

    def add(self, desk, date, person):
        for booking in self._items.values():
            if booking["desk"] == desk and booking["date"] == date:
                raise Clash("%s is already booked on %s" % (desk, date))
        booking = {"id": str(next(self._ids)), "desk": desk, "date": date, "person": person}
        self._items[booking["id"]] = booking
        return booking

    def remove(self, booking_id):
        del self._items[booking_id]
