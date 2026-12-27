"""Items on disk: items/<id>.json, and files/ for uploads."""

import hashlib
import json
import os
import secrets
import time

DEFAULT_LIFETIME = 7 * 24 * 3600


def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()


class Store:
    def __init__(self, folder):
        self.folder = folder
        os.makedirs(os.path.join(folder, "items"), exist_ok=True)
        os.makedirs(os.path.join(folder, "files"), exist_ok=True)

    def item_path(self, item_id):
        return os.path.join(self.folder, "items", item_id + ".json")

    def file_path(self, item):
        return os.path.join(self.folder, "files", os.path.basename(item["filename"]))

    def create(self, title="", text=None, filename=None, content=None,
               password=None, once=False, expires_in=None):
        now = time.time()
        item = {
            "id": secrets.token_urlsafe(16),
            "title": title,
            "created": now,
            "expires_at": now + (expires_in or DEFAULT_LIFETIME),
            "once": once,
            "password": hash_password(password) if password else None,
            "owner_token": secrets.token_hex(16),
        }
        if filename:
            item["filename"] = filename
            item["size"] = len(content)
            with open(self.file_path(item), "wb") as handle:
                handle.write(content)
        else:
            item["text"] = text
        with open(self.item_path(item["id"]), "w", encoding="utf-8") as handle:
            json.dump(item, handle)
        return item

    def load(self, item_id):
        try:
            with open(self.item_path(item_id), encoding="utf-8") as handle:
                return json.load(handle)
        except FileNotFoundError:
            return None

    def content(self, item):
        with open(self.file_path(item), "rb") as handle:
            return handle.read()

    def remove(self, item):
        os.remove(self.item_path(item["id"]))
        if "filename" in item and os.path.exists(self.file_path(item)):
            os.remove(self.file_path(item))

    def all_ids(self):
        return [name[:-5] for name in os.listdir(os.path.join(self.folder, "items"))]
