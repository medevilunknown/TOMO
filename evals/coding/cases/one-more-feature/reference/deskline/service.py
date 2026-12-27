"""The rules of docs/rules.md. Knows nothing about HTTP or SQL."""

import csv
import io

MAX_PINNED = 3
MAX_BATCH = 100
NORMAL_LIST = {"archived": False}  # unless somebody asks for something else
EXPORT_COLUMNS = ["id", "title", "body", "reporter", "assignee", "status",
                  "private", "pinned", "archived"]


class DeskError(Exception):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


class Desk:
    def __init__(self, store, user, role):
        self.store, self.user, self.role = store, user, role
        self.seen_by = None if role == "admin" else user

    def get(self, ticket_id):
        ticket = self.store.get(ticket_id)
        if ticket is None or (ticket["private"] and self.role != "admin"
                              and self.user not in (ticket["reporter"], ticket["assignee"])):
            raise DeskError("not_found", "there is no ticket %s" % ticket_id)
        return ticket

    def history(self, ticket_id):
        self.get(ticket_id)
        return self.store.history(ticket_id)

    def list(self, filters, after, limit):
        filters = dict(NORMAL_LIST, **filters)
        tickets = self.store.find(self.seen_by, filters, after, limit + 1)
        more = len(tickets) > limit
        tickets = tickets[:limit]
        return {"tickets": tickets, "total": self.store.count(self.seen_by, filters),
                "next": tickets[-1]["id"] if more else None}

    def stats(self):
        return {status: self.store.count(self.seen_by, dict(NORMAL_LIST, status=status))
                for status in ("open", "closed")}

    def create(self, fields):
        if self.role == "viewer":
            raise DeskError("forbidden", "viewers cannot create tickets")
        with self.store.transaction():
            ticket_id = self.store.put(dict(fields, reporter=self.user))
            self.store.add_history(ticket_id, self.user, "create")
        return self.get(ticket_id)

    def edit(self, ticket_id, fields):
        with self.store.transaction():
            return self._change(ticket_id, "edit", fields)

    def act(self, ticket_id, action, version=None):
        with self.store.transaction():
            return self._act(ticket_id, action, version)

    def batch(self, action, ids):
        if len(ids) > MAX_BATCH:
            raise DeskError("bad_request", "at most %d tickets at once" % MAX_BATCH)
        with self.store.transaction():
            return [self._act(ticket_id, action) for ticket_id in ids]

    def _act(self, ticket_id, action, version=None):
        if action == "close":
            return self._change(ticket_id, action, {"status": "closed", "pinned": False}, version)
        if action == "reopen":
            return self._change(ticket_id, action, {"status": "open"}, version)
        if action == "pin":
            return self._change(ticket_id, action, {"pinned": True}, version)
        if action == "unpin":
            return self._change(ticket_id, action, {"pinned": False}, version)
        if action == "archive":
            return self._change(ticket_id, action, {"archived": True, "pinned": False}, version)
        if action == "unarchive":
            return self._change(ticket_id, action, {"archived": False}, version)
        raise DeskError("bad_request", "unknown action %s" % action)

    def _change(self, ticket_id, action, fields, version=None):
        ticket = self.get(ticket_id)
        if self.role == "viewer" or (self.role != "admin" and self.user not in (
                ticket["reporter"], ticket["assignee"])):
            raise DeskError("forbidden", "you cannot change ticket %s" % ticket_id)
        if version is not None and version != ticket["version"]:
            raise DeskError("conflict", "ticket %s has changed" % ticket_id)
        changed = dict(ticket, **fields)
        if changed == ticket:
            return ticket
        if changed["pinned"] and not ticket["pinned"]:
            if ticket["status"] == "closed" or ticket["archived"]:
                raise DeskError("conflict", "a closed or archived ticket cannot be pinned")
            if self.store.count(None, {"pinned": True}) >= MAX_PINNED:
                raise DeskError("conflict", "only %d tickets can be pinned" % MAX_PINNED)
        changed["version"] += 1
        self.store.put(changed)
        self.store.add_history(ticket_id, self.user, action)
        return changed

    def export(self):
        out = io.StringIO()
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(EXPORT_COLUMNS)
        for ticket in self.store.find(self.seen_by):
            writer.writerow([str(ticket[name]).lower() if isinstance(ticket[name], bool)
                             else ticket[name] for name in EXPORT_COLUMNS])
        return out.getvalue()

    def import_csv(self, text):
        if self.role != "admin":
            raise DeskError("forbidden", "only admins can import")
        tickets = []
        for number, row in enumerate(csv.DictReader(io.StringIO(text)), 2):
            try:
                tickets.append({
                    "id": int(row["id"]), "title": row["title"], "body": row["body"],
                    "reporter": row["reporter"], "assignee": row["assignee"] or None,
                    "status": {"open": "open", "closed": "closed"}[row["status"]],
                    "private": row["private"] == "true",
                    # files from before 2.2 have no pins, and before 2.4 no archive
                    "pinned": row.get("pinned") == "true",
                    "archived": row.get("archived") == "true"})
            except (KeyError, TypeError, ValueError):
                raise DeskError("bad_request", "line %d is not a ticket" % number) from None
        with self.store.transaction():
            for ticket in tickets:
                old = self.store.get(ticket["id"])
                ticket["version"] = old["version"] + 1 if old else 1
                self.store.put(ticket)
                self.store.add_history(ticket["id"], self.user, "import")
        return {"imported": len(tickets)}
