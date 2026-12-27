"""Items on disk: items/<id>.json, and files/<id> for uploads.

Every way to an item goes through `open` or `delete`, so the promises in
SECURITY.md are kept in one place.
"""

import hashlib
import hmac
import json
import os
import re
import secrets
import threading
import time

DEFAULT_LIFETIME = 7 * 24 * 3600
MAX_WRONG = 5
LOCK_SECONDS = 15 * 60
ROUNDS = 200000


class Refused(Exception):
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status


def hash_password(password, salt=None):
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8", "replace"),
                                 salt.encode(), ROUNDS)
    return {"salt": salt, "hash": digest.hex()}


class Store:
    def __init__(self, folder):
        self.folder = folder
        self.lock = threading.RLock()
        self.wrong = {}
        os.makedirs(os.path.join(folder, "items"), exist_ok=True)
        os.makedirs(os.path.join(folder, "files"), exist_ok=True)
        self.clean_up()

    def clean_up(self):
        """Wipes expired items and hashes passwords that 0.4 kept as text."""
        for name in os.listdir(os.path.join(self.folder, "items")):
            if not name.endswith(".json"):
                continue
            item = self.load(name[:-5])
            if item and isinstance(item["password"], str):
                item["password"] = hash_password(item["password"]) if item["password"] else None
                self.save(item)

    def item_path(self, item_id):
        return os.path.join(self.folder, "items", item_id + ".json")

    def file_path(self, item):
        # Items made before 0.5 keep their file under the name of the upload.
        folder = os.path.realpath(os.path.join(self.folder, "files"))
        path = os.path.realpath(os.path.join(folder, item.get("stored_as", item["filename"])))
        if os.path.dirname(path) != folder:
            raise Refused(404, "no such item")
        return path

    def save(self, item):
        path = self.item_path(item["id"])
        with open(path + ".new", "w", encoding="utf-8") as handle:
            json.dump(item, handle)
        os.replace(path + ".new", path)

    def create(self, title="", text=None, filename=None, content=None,
               password=None, once=False, expires_in=None):
        now = time.time()
        item_id = secrets.token_hex(16)
        item = {
            "id": item_id,
            "title": title,
            "created": now,
            "expires_at": now + (expires_in or DEFAULT_LIFETIME),
            "once": once,
            "password": hash_password(password) if password else None,
            "owner_token": secrets.token_hex(16),
        }
        if filename:
            item.update(filename=filename, size=len(content), stored_as=item_id)
            with open(self.file_path(item), "wb") as handle:
                handle.write(content)
        else:
            item["text"] = text
        self.save(item)
        return item

    def load(self, item_id):
        """The item, or None. Wipes it if its time is over."""
        if not re.match(r"^[0-9a-f]{1,64}\Z", item_id):
            return None
        with self.lock:
            try:
                with open(self.item_path(item_id), encoding="utf-8") as handle:
                    item = json.load(handle)
            except FileNotFoundError:
                return None
            if item["expires_at"] <= time.time():
                self.remove(item)
                return None
            return item

    def open(self, item_id, password, want_file=False):
        """Returns (item, content), and uses up a one-time item."""
        with self.lock:
            item = self.load(item_id)
            if item is None:
                raise Refused(404, "no such item")
            if item["password"]:
                self.check_password(item, password)
            content = None
            if want_file and "filename" in item:
                with open(self.file_path(item), "rb") as handle:
                    content = handle.read()
            if item["once"] and (content is not None or "text" in item):
                self.remove(item)
            return item, content

    def check_password(self, item, password):
        wrong, since = self.wrong.get(item["id"], (0, 0))
        if wrong >= MAX_WRONG:
            if time.time() - since < LOCK_SECONDS:
                raise Refused(429, "too many wrong passwords, try again later")
            wrong = 0
        if not password:
            raise Refused(403, "this item needs a password")
        given = hash_password(password, item["password"]["salt"])["hash"]
        if not hmac.compare_digest(given, item["password"]["hash"]):
            self.wrong[item["id"]] = (wrong + 1, time.time())
            raise Refused(403, "wrong password")
        self.wrong.pop(item["id"], None)

    def delete(self, item_id, token):
        with self.lock:
            item = self.load(item_id)
            if item is None:
                raise Refused(404, "no such item")
            if not hmac.compare_digest((token or "").encode("utf-8", "replace"),
                                       item["owner_token"].encode()):
                raise Refused(403, "owner token missing or wrong")
            self.remove(item)

    def remove(self, item):
        os.remove(self.item_path(item["id"]))
        self.wrong.pop(item["id"], None)
        if "filename" in item:
            try:
                os.remove(self.file_path(item))
            except (FileNotFoundError, Refused):
                pass
