"""Reads and writes the data folder, see docs/data-files.md."""
import contextlib
import datetime
import fcntl
import json
import os
import tempfile
import uuid


class Refused(Exception):
    """The command cannot be carried out."""


class Store:
    def __init__(self, folder):
        os.makedirs(folder, exist_ok=True)
        self.folder = folder
        self.stock_path = os.path.join(folder, "stock.json")
        self.history_path = os.path.join(folder, "history.jsonl")

    def _load(self):
        if not os.path.exists(self.stock_path):
            return {"places": {}, "notes": []}
        with open(self.stock_path, encoding="utf-8") as f:
            try:
                return json.load(f)
            except ValueError:
                raise Refused("stock.json is damaged, restore it from a backup")

    def _save(self, stock):
        fd, temporary = tempfile.mkstemp(dir=self.folder)
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(stock, f, indent=1)
            f.flush()
            os.fsync(f.fileno())
        os.replace(temporary, self.stock_path)

    @contextlib.contextmanager
    def _locked(self):
        with open(os.path.join(self.folder, ".lock"), "w") as f:
            fcntl.flock(f, fcntl.LOCK_EX)
            yield

    def _record(self, kind, changes, batch=None, of=None, **extra):
        batch = batch or uuid.uuid4().hex
        with open(self.history_path, "a", encoding="utf-8") as f:
            for sku, qty, place in changes:
                line = {"when": datetime.datetime.now().isoformat(timespec="seconds"),
                        "kind": kind, "sku": sku, "qty": qty, "place": place,
                        "batch": batch, "of": of or len(changes)}
                line.update(extra)
                f.write(json.dumps(line) + "\n")

    def _change(self, stock, sku, qty, place):
        shelf = stock["places"].setdefault(place, {})
        have = shelf.get(sku, 0)
        if have + qty < 0:
            raise Refused("only %d of %s in %s" % (have, sku, place))
        shelf[sku] = have + qty

    def receive(self, sku, qty, place):
        with self._locked():
            stock = self._load()
            self._change(stock, sku, qty, place)
            self._save(stock)
            self._record("receive", [(sku, qty, place)])

    def ship(self, sku, qty, place):
        with self._locked():
            stock = self._load()
            self._change(stock, sku, -qty, place)
            self._save(stock)
            self._record("ship", [(sku, -qty, place)])

    def move(self, sku, qty, source, target):
        with self._locked():
            stock = self._load()
            self._change(stock, sku, -qty, source)
            self._change(stock, sku, qty, target)
            self._save(stock)
            self._record("move", [(sku, -qty, source), (sku, qty, target)])

    def delivery(self, note, items):
        """Book a delivery note. Returns False if it was booked before."""
        with self._locked():
            if note in self._load()["notes"]:
                return False
            batch = uuid.uuid4().hex
            items = list(items)
            for sku, qty, place in items:
                stock = self._load()
                self._change(stock, sku, qty, place)
                self._save(stock)
                self._record("delivery", [(sku, qty, place)], batch=batch, of=len(items), note=note)
            stock = self._load()
            stock["notes"].append(note)
            self._save(stock)
            return True

    def totals(self):
        places = self._load()["places"]
        return sorted((sku, place, qty) for place, shelf in places.items()
                      for sku, qty in shelf.items() if qty)

    def history(self):
        if not os.path.exists(self.history_path):
            return
        with open(self.history_path, encoding="utf-8") as f:
            for line in f:
                yield json.loads(line)
