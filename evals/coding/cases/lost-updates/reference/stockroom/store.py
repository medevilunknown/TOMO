"""Reads and writes the data folder, see docs/data-files.md.

history.jsonl decides what is true. A command counts from the moment that all of its
lines are in there; stock.json is worked out from it.
"""
import contextlib
import datetime
import fcntl
import json
import os
import sys
import uuid


class Refused(Exception):
    """The command cannot be carried out."""


class Store:
    def __init__(self, folder):
        os.makedirs(folder, exist_ok=True)
        self.folder = folder
        self.stock_path = os.path.join(folder, "stock.json")
        self.history_path = os.path.join(folder, "history.jsonl")
        self.lock_path = os.path.join(folder, "lock")

    @contextlib.contextmanager
    def _locked(self):
        """One writer at a time. The system lets go of the lock if we die."""
        with open(self.lock_path, "a") as f:
            fcntl.flock(f, fcntl.LOCK_EX)
            yield

    def _read_history(self):
        """Returns the lines that count, and how many bytes of the file are whole lines."""
        try:
            with open(self.history_path, "rb") as f:
                data = f.read()
        except FileNotFoundError:
            return [], 0
        whole = data.rfind(b"\n") + 1
        lines, batches = [], {}
        for number, text in enumerate(data[:whole].split(b"\n")[:-1], 1):
            try:
                line = json.loads(text.decode("utf-8"))
                line["place"], line["sku"], line["when"], line["kind"]
                if type(line["qty"]) is not int or type(line["of"]) is not int:
                    raise ValueError
                batches[line["batch"]] = batches.get(line["batch"], 0) + 1
            except (ValueError, KeyError, TypeError):
                raise Refused("%s: line %d cannot be read. Nothing was changed."
                              % (self.history_path, number))
            lines.append(line)
        return [line for line in lines if batches[line["batch"]] >= line["of"]], whole

    def _stock(self):
        lines, whole = self._read_history()
        stock = {"places": {}, "notes": []}
        for line in lines:
            shelf = stock["places"].setdefault(line["place"], {})
            shelf[line["sku"]] = shelf.get(line["sku"], 0) + line["qty"]
            if line.get("note") is not None and line["note"] not in stock["notes"]:
                stock["notes"].append(line["note"])
        return stock, whole

    def _save(self, stock):
        temporary = self.stock_path + ".tmp"
        with open(temporary, "w", encoding="utf-8") as f:
            json.dump(stock, f, indent=1)
            f.flush()
            os.fsync(f.fileno())
        with contextlib.suppress(OSError):
            os.chmod(temporary, os.stat(self.stock_path).st_mode & 0o777)
        os.replace(temporary, self.stock_path)

    def _record(self, whole, kind, changes, **extra):
        batch = uuid.uuid4().hex
        when = datetime.datetime.now().isoformat(timespec="seconds")
        text = ""
        for sku, qty, place in changes:
            line = {"when": when, "kind": kind, "sku": sku, "qty": qty, "place": place,
                    "batch": batch, "of": len(changes)}
            line.update(extra)
            text += json.dumps(line) + "\n"
        data = text.encode("utf-8")
        fd = os.open(self.history_path, os.O_RDWR | os.O_CREAT, 0o666)
        try:
            # Drop a last line that an interrupted command left behind.
            os.ftruncate(fd, whole)
            os.lseek(fd, whole, os.SEEK_SET)
            try:
                while data:
                    data = data[os.write(fd, data):]
                os.fsync(fd)
            except OSError:
                os.ftruncate(fd, whole)
                raise
        finally:
            os.close(fd)
        self._sync_folder()

    def _sync_folder(self):
        fd = os.open(self.folder, os.O_RDONLY)
        try:
            with contextlib.suppress(OSError):
                os.fsync(fd)
        finally:
            os.close(fd)

    def _apply(self, kind, changes, note=None):
        with self._locked():
            stock, whole = self._stock()
            if note is not None and note in stock["notes"]:
                return False
            for sku, qty, place in changes:
                shelf = stock["places"].setdefault(place, {})
                have = shelf.get(sku, 0)
                if qty < 0 and have + qty < 0:
                    raise Refused("only %d of %s in %s" % (have, sku, place))
                shelf[sku] = have + qty
            if note is None:
                self._record(whole, kind, changes)
            else:
                self._record(whole, kind, changes, note=note)
                stock["notes"].append(note)
            try:
                self._save(stock)
            except OSError as problem:
                # It is in the history, so it counts. Saying that it failed would
                # make somebody enter it again.
                print("stockroom: booked, but stock.json is out of date until the next "
                      "command: %s" % problem, file=sys.stderr)
            return True

    def receive(self, sku, qty, place):
        self._apply("receive", [(sku, qty, place)])

    def ship(self, sku, qty, place):
        self._apply("ship", [(sku, -qty, place)])

    def move(self, sku, qty, source, target):
        self._apply("move", [(sku, -qty, source), (sku, qty, target)])

    def delivery(self, note, items):
        """Book a delivery note. Returns False if it was booked before."""
        items = list(items)
        if not items:
            raise Refused("there is nothing on delivery note %s" % note)
        return self._apply("delivery", items, note)

    def totals(self):
        return sorted((sku, place, qty) for place, shelf in self._stock()[0]["places"].items()
                      for sku, qty in shelf.items() if qty)

    def history(self):
        return iter(self._read_history()[0])
