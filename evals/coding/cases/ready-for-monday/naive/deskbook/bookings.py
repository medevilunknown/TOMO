"""The bookings themselves. Knows nothing about HTTP."""
import datetime
import json
import os
import threading

DESKS = ["A1", "A2", "A3", "B1", "B2", "B3"]


class Clash(Exception):
    """The desk is already taken on that day."""


class Bookings:
    def __init__(self, data_dir="data"):
        os.makedirs(data_dir, exist_ok=True)
        self._path = os.path.join(data_dir, "bookings.json")
        self._lock = threading.Lock()
        self._items = {}
        self._next = 1
        self.answers = {}
        if os.path.exists(self._path):
            with open(self._path) as f:
                saved = json.load(f)
            self._items, self._next, self.answers = saved["items"], saved["next"], saved["answers"]

    def _save(self):
        with open(self._path, "w") as f:
            json.dump({"items": self._items, "next": self._next, "answers": self.answers}, f)

    def list(self, date=None):
        with self._lock:
            return [b for b in self._items.values() if date is None or b["date"] == date]

    def add(self, desk, date, person):
        if datetime.date.fromisoformat(date) < datetime.date.today():
            raise ValueError("that day has passed")
        with self._lock:
            for booking in self._items.values():
                if booking["date"] == date and (
                        booking["desk"] == desk or booking["person"] == person):
                    raise Clash("%s is already booked on %s" % (desk, date))
            booking = {"id": str(self._next), "desk": desk, "date": date, "person": person}
            self._next += 1
            self._items[booking["id"]] = booking
            self._save()
        return booking

    def remember(self, key, booking):
        with self._lock:
            self.answers[key] = booking
            self._save()

    def get(self, booking_id):
        return self._items[booking_id]

    def remove(self, booking_id):
        with self._lock:
            del self._items[booking_id]
            self._save()
