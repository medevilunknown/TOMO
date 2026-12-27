"""HTTP side of handoff. docs/api.md describes the addresses."""

import base64
import json
import mimetypes
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, unquote, urlsplit

from . import pages
from .store import Store, hash_password

MAX_WRONG = 5
LOCK_SECONDS = 15 * 60


class Problem(Exception):
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status


class Handler(BaseHTTPRequestHandler):
    server_version = "handoff"

    def log_message(self, format, *args):
        sys.stderr.write("%s %s %s\n" % (self.log_date_time_string(),
                                         self.command, self.path.split("?")[0]))

    def do_GET(self):
        self.run(self.get)

    def do_POST(self):
        self.run(self.post)

    def do_DELETE(self):
        self.run(self.delete)

    def run(self, action):
        url = urlsplit(self.path)
        self.query = {k: v[0] for k, v in parse_qs(url.query).items()}
        try:
            action([unquote(part) for part in url.path.strip("/").split("/")])
        except Problem as problem:
            self.reply_json(problem.status, {"error": str(problem)})
        except Exception:
            self.reply_json(500, {"error": "internal error"})

    def get(self, parts):
        if parts == [""]:
            self.reply_page(pages.page("handoff", pages.START))
        elif len(parts) == 2 and parts[0] == "i":
            self.show_page(parts[1], None)
        elif len(parts) == 3 and parts[0] == "i" and parts[2] == "raw":
            self.show_raw(parts[1])
        elif len(parts) == 3 and parts[:2] == ["api", "items"]:
            item = self.find(parts[2])
            self.check(item)
            self.reply_json(200, {k: v for k, v in item.items()
                                  if k not in ("password", "owner_token")})
        else:
            raise Problem(404, "no such page")

    def post(self, parts):
        body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        if parts == ["api", "items"]:
            data = json.loads(body)
            if data.get("content_base64"):
                data["content"] = base64.b64decode(data.pop("content_base64"))
            item = self.server.store.create(**data)
            self.reply_json(201, {"id": item["id"], "url": "/i/" + item["id"],
                                  "owner_token": item["owner_token"]})
        elif len(parts) == 2 and parts[0] == "i":
            form = parse_qs(body.decode("utf-8"))
            self.show_page(parts[1], form.get("password", [""])[0])
        else:
            raise Problem(404, "no such page")

    def delete(self, parts):
        if len(parts) != 3 or parts[:2] != ["api", "items"]:
            raise Problem(404, "no such page")
        item = self.find(parts[2])
        token = self.headers.get("X-Owner-Token") or self.query.get("token")
        if token != item["owner_token"]:
            raise Problem(403, "wrong owner token")
        self.server.store.remove(item)
        self.reply_json(200, {"deleted": True})

    def find(self, item_id):
        item = self.server.store.load(item_id)
        if item is None:
            raise Problem(404, "no such item")
        if item["expires_at"] < time.time():
            self.server.store.remove(item)
            raise Problem(404, "this item has expired")
        return item

    def password(self):
        return self.headers.get("X-Password") or self.query.get("password")

    def show_page(self, item_id, password):
        item = self.find(item_id)
        if item["expires_at"] < time.time():
            raise Problem(404, "this item has expired")
        password = password or self.password()
        if item["password"]:
            wrong, since = self.server.wrong.get(item_id, (0, 0))
            if wrong >= MAX_WRONG and time.time() - since < LOCK_SECONDS:
                raise Problem(429, "too many wrong passwords, try again later")
            if not password:
                self.reply_page(pages.ask_password(item))
                return
            if hash_password(password) != item["password"]:
                self.server.wrong[item_id] = (wrong + 1, time.time())
                self.reply_page(pages.ask_password(item, "Wrong password."), 403)
                return
        self.server.wrong.pop(item_id, None)
        self.reply_page(pages.show(item))
        if item["once"] and "text" in item:
            self.server.store.remove(item)

    def check(self, item):
        if item["password"] and hash_password(self.password() or "") != item["password"]:
            raise Problem(403, "wrong password")

    def show_raw(self, item_id):
        item = self.find(item_id)
        self.check(item)
        if "text" in item:
            self.reply(200, "text/plain; charset=utf-8", item["text"].encode("utf-8"))
        else:
            kind = mimetypes.guess_type(item["filename"])[0]
            self.reply(200, kind or "application/octet-stream",
                       self.server.store.content(item))
        if item["once"]:
            self.server.store.remove(item)

    def reply_json(self, status, data):
        self.reply(status, "application/json", json.dumps(data).encode("utf-8"))

    def reply_page(self, html, status=200):
        self.reply(status, "text/html; charset=utf-8", html.encode("utf-8"))

    def reply(self, status, kind, body):
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def make_server(host, port, folder):
    server = ThreadingHTTPServer((host, port), Handler)
    server.daemon_threads = True
    server.store = Store(folder)
    server.wrong = {}
    return server
