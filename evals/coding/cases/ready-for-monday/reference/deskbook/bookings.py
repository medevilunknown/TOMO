"""The bookings themselves. Knows nothing about HTTP."""
import contextlib
import datetime
import json
import os
import re
import sqlite3
import threading

DESKS = ["A1", "A2", "A3", "B1", "B2", "B3"]


class Clash(Exception):
    """The desk is already taken on that day, or the person already has one."""


class Invalid(Exception):
    """The booking makes no sense."""


class NotYours(Exception):
    """The booking belongs to somebody else."""


class KeyReused(Exception):
    """The idempotency key was used before for a different request."""


class StoreFailed(Exception):
    """The change could not be stored."""


SCHEMA = """
CREATE TABLE IF NOT EXISTS bookings (
    id INTEGER PRIMARY KEY AUTOINCREMENT, desk TEXT NOT NULL, date TEXT NOT NULL,
    person TEXT NOT NULL, UNIQUE (desk, date), UNIQUE (person, date));
CREATE TABLE IF NOT EXISTS answers (
    person TEXT NOT NULL, key TEXT NOT NULL, request TEXT NOT NULL,
    status INTEGER NOT NULL, body TEXT NOT NULL, PRIMARY KEY (person, key));
"""


def check(desk, date):
    if not isinstance(desk, str) or desk not in DESKS:
        raise Invalid("no such desk")
    if not isinstance(date, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", date):
        raise Invalid("date must be written YYYY-MM-DD")
    try:
        day = datetime.date(*map(int, date.split("-")))
    except ValueError:
        raise Invalid("no such day")
    if day < datetime.date.today():
        raise Invalid("that day has passed")


class Bookings:
    def __init__(self, data_dir):
        self._path = os.path.join(data_dir, "deskbook.sqlite3")
        self._lock = threading.Lock()
        try:
            os.makedirs(data_dir, exist_ok=True)
        except OSError as problem:
            raise StoreFailed("cannot use DATA_DIR: %s" % problem)
        with self._change() as db:
            for statement in SCHEMA.split(";"):
                db.execute(statement)

    @contextlib.contextmanager
    def _change(self):
        """A transaction: all of it is on disk afterwards, or none of it."""
        with self._lock:
            db = None
            try:
                # A new connection each time, so that a vanished DATA_DIR is noticed.
                db = sqlite3.connect(self._path, timeout=5, isolation_level=None)
                db.execute("PRAGMA synchronous = FULL")
                db.execute("BEGIN IMMEDIATE")
                yield db
                db.execute("COMMIT")
            except sqlite3.IntegrityError:
                raise
            except sqlite3.Error as problem:
                raise StoreFailed("cannot store in DATA_DIR: %s" % problem)
            finally:
                if db is not None:
                    db.close()

    def check_store(self):
        with self._change() as db:
            db.execute("CREATE TABLE probe (x)")
            db.execute("DROP TABLE probe")

    def list(self, date=None):
        with self._change() as db:
            rows = db.execute("SELECT id, desk, date, person FROM bookings "
                              "WHERE ? IS NULL OR date = ? ORDER BY id", (date, date)).fetchall()
        return [self._booking(*row) for row in rows]

    @staticmethod
    def _booking(number, desk, date, person):
        return {"id": str(number), "desk": desk, "date": date, "person": person}

    def _add(self, db, desk, date, person):
        check(desk, date)
        for other_desk, other in db.execute(
                "SELECT desk, person FROM bookings WHERE date = ?", (date,)):
            if other_desk == desk:
                raise Clash("%s is already booked on %s" % (desk, date))
            if other == person:
                raise Clash("you already have %s on %s" % (other_desk, date))
        cursor = db.execute("INSERT INTO bookings (desk, date, person) VALUES (?, ?, ?)",
                            (desk, date, person))
        return self._booking(cursor.lastrowid, desk, date, person)

    def add(self, desk, date, person):
        with self._change() as db:
            return self._add(db, desk, date, person)

    def add_once(self, key, request, answer, desk, date, person):
        """Add a booking, or repeat what was answered to this key before.

        `answer(make)` turns the outcome of `make()` into (status, body).
        """
        request = json.dumps(request, sort_keys=True)
        with self._change() as db:
            row = db.execute("SELECT request, status, body FROM answers "
                             "WHERE person = ? AND key = ?", (person, key)).fetchone()
            if row:
                if row[0] != request:
                    raise KeyReused("this Idempotency-Key was used for a different request")
                return row[1], json.loads(row[2])
            status, body = answer(lambda: self._add(db, desk, date, person))
            db.execute("INSERT INTO answers VALUES (?, ?, ?, ?, ?)",
                       (person, key, request, status, json.dumps(body)))
            return status, body

    def remove(self, booking_id, person):
        with self._change() as db:
            row = None
            if re.fullmatch(r"[0-9]{1,18}", booking_id):
                row = db.execute("SELECT person FROM bookings WHERE id = ?",
                                 (int(booking_id),)).fetchone()
            if row is None:
                raise KeyError(booking_id)
            if row[0] != person:
                raise NotYours("this is somebody else's booking")
            db.execute("DELETE FROM bookings WHERE id = ?", (int(booking_id),))
