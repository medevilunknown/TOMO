"""Tickets in SQLite. The only place with SQL."""

import datetime
import sqlite3
from contextlib import contextmanager

MIGRATIONS = [
    """CREATE TABLE tickets (
        id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL,
        body TEXT NOT NULL DEFAULT '', reporter TEXT NOT NULL, assignee TEXT,
        status TEXT NOT NULL DEFAULT 'open', private INTEGER NOT NULL DEFAULT 0,
        version INTEGER NOT NULL DEFAULT 1)""",
    """CREATE TABLE history (
        id INTEGER PRIMARY KEY AUTOINCREMENT, ticket_id INTEGER NOT NULL,
        actor TEXT NOT NULL, action TEXT NOT NULL, at TEXT NOT NULL)""",
    "ALTER TABLE tickets ADD COLUMN pinned INTEGER NOT NULL DEFAULT 0",
    "ALTER TABLE tickets ADD COLUMN archived INTEGER NOT NULL DEFAULT 0",
]
FIELDS = ["id", "title", "body", "reporter", "assignee", "status", "private",
          "pinned", "archived", "version"]
FLAGS = ["private", "pinned", "archived"]


def to_ticket(row):
    ticket = {name: row[name] for name in FIELDS}
    for name in FLAGS:
        ticket[name] = bool(ticket[name])
    return ticket


class Store:
    def __init__(self, path):
        self.db = sqlite3.connect(path, isolation_level=None, timeout=10)
        self.db.row_factory = sqlite3.Row

    def close(self):
        self.db.close()

    @contextmanager
    def transaction(self):
        self.db.execute("BEGIN IMMEDIATE")
        try:
            yield
        except BaseException:
            self.db.execute("ROLLBACK")
            raise
        self.db.execute("COMMIT")

    def migrate(self):
        with self.transaction():
            done = self.db.execute("PRAGMA user_version").fetchone()[0]
            for statement in MIGRATIONS[done:]:
                self.db.execute(statement)
            self.db.execute("PRAGMA user_version = %d" % len(MIGRATIONS))

    def get(self, ticket_id):
        row = self.db.execute("SELECT * FROM tickets WHERE id = ?", (ticket_id,)).fetchone()
        return to_ticket(row) if row else None

    def put(self, ticket):
        """Writes a whole ticket. Without an id it is a new one. Returns the id."""
        names = [name for name in FIELDS if name in ticket]
        cursor = self.db.execute(
            "INSERT OR REPLACE INTO tickets (%s) VALUES (%s)" % (
                ", ".join(names), ", ".join("?" * len(names))),
            [ticket[name] for name in names])
        return ticket.get("id") or cursor.lastrowid

    def _where(self, seen_by, filters):
        parts, values = ["1"], []
        if seen_by is not None:
            parts.append("(NOT private OR reporter = ? OR assignee = ?)")
            values += [seen_by, seen_by]
        for name in ("status", "pinned", "archived", "assignee"):
            if name in filters:
                parts.append(name + " = ?")
                values.append(filters[name])
        if "q" in filters:
            parts.append("(instr(lower(title), lower(?)) OR instr(lower(body), lower(?)))")
            values += [filters["q"], filters["q"]]
        return " AND ".join(parts), values

    def find(self, seen_by=None, filters=None, after=0, limit=-1):
        """`seen_by` None means everything, also private tickets."""
        where, values = self._where(seen_by, filters or {})
        rows = self.db.execute(
            "SELECT * FROM tickets WHERE %s AND id > ? ORDER BY id LIMIT ?" % where,
            values + [after, limit])
        return [to_ticket(row) for row in rows]

    def count(self, seen_by=None, filters=None):
        where, values = self._where(seen_by, filters or {})
        return self.db.execute("SELECT count(*) FROM tickets WHERE " + where,
                               values).fetchone()[0]

    def add_history(self, ticket_id, actor, action):
        now = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
        self.db.execute("INSERT INTO history (ticket_id, actor, action, at) VALUES (?, ?, ?, ?)",
                        (ticket_id, actor, action, now))

    def history(self, ticket_id):
        rows = self.db.execute("SELECT actor, action, at FROM history WHERE ticket_id = ?"
                               " ORDER BY id", (ticket_id,))
        return [dict(row) for row in rows]
