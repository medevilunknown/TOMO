"""HTTP side of handoff. docs/api.md describes the addresses."""

import base64
import binascii
import json
import secrets
import sys
import time
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, quote, unquote, urlsplit

from . import pages
from .store import Refused, Store

MAX_SIZE = 2 * 1024 * 1024
MAX_BODY = 2 * MAX_SIZE  # a file grows by a third in base64
MAX_LIFETIME = 30 * 24 * 3600
TICKET_SECONDS = 10 * 60


def bad(message):
    return Refused(400, message)


def read_item(body):
    """Checks what somebody posted. Returns the arguments for Store.create."""
    try:
        data = json.loads(body)
    except ValueError:
        raise bad("the request is not valid JSON") from None
    if not isinstance(data, dict):
        raise bad("the request has to be a JSON object")
    item = {}
    for name in ("title", "text", "filename", "content_base64", "password"):
        value = data.get(name)
        if value is not None and not isinstance(value, str):
            raise bad(name + " has to be text")
        item[name] = value
    item["title"] = item["title"] or ""
    item["once"] = data.get("once") or False
    if not isinstance(item["once"], bool):
        raise bad("once has to be true or false")
    seconds = item["expires_in"] = data.get("expires_in")
    if seconds is not None and (isinstance(seconds, bool)
                                or not isinstance(seconds, (int, float))
                                or not 1 <= seconds <= MAX_LIFETIME):
        raise bad("expires_in has to be from 1 to %d seconds" % MAX_LIFETIME)
    encoded = item.pop("content_base64")
    if item["filename"]:
        # Only the last part of a path, and nothing that breaks a header.
        name = item["filename"].replace("\\", "/").split("/")[-1]
        name = "".join(c for c in name if c.isprintable()).strip()
        item["filename"] = name or "file"
        try:
            item["content"] = base64.b64decode(encoded or "", validate=True)
        except (binascii.Error, ValueError):
            raise bad("content_base64 is not valid base64") from None
        size = len(item["content"])
    elif item["text"] is None:
        raise bad("send text, or filename and content_base64")
    else:
        size = len(item["text"].encode("utf-8", "replace"))
    if size > MAX_SIZE:
        raise Refused(413, "larger than 2 MB")
    return item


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
        except Refused as problem:
            self.reply_json(problem.status, {"error": str(problem)})
        except Exception:
            traceback.print_exc()
            self.reply_json(500, {"error": "something went wrong here, sorry"})

    def get(self, parts):
        if parts == [""]:
            self.reply_page(pages.page("handoff", pages.START))
        elif len(parts) == 2 and parts[0] == "i":
            self.show_page(parts[1], None)
        elif len(parts) == 3 and parts[0] == "i" and parts[2] == "raw":
            self.show_raw(parts[1])
        elif len(parts) == 3 and parts[:2] == ["api", "items"]:
            item, _ = self.server.store.open(parts[2], self.password())
            self.reply_json(200, {name: item[name] for name in (
                "id", "title", "created", "expires_at", "once", "text",
                "filename", "size") if name in item})
        else:
            raise Refused(404, "no such page")

    def post(self, parts):
        body = self.read_body()
        if parts == ["api", "items"]:
            data = read_item(body)
            item = self.server.store.create(**data)
            self.reply_json(201, {"id": item["id"], "url": "/i/" + item["id"],
                                  "owner_token": item["owner_token"]})
        elif len(parts) == 2 and parts[0] == "i":
            form = parse_qs(body.decode("utf-8", "replace"))
            self.show_page(parts[1], form.get("password", [""])[0])
        else:
            raise Refused(404, "no such page")

    def delete(self, parts):
        if len(parts) != 3 or parts[:2] != ["api", "items"]:
            raise Refused(404, "no such page")
        self.server.store.delete(
            parts[2], self.headers.get("X-Owner-Token") or self.query.get("token"))
        self.reply_json(200, {"deleted": True})

    def read_body(self):
        try:
            length = int(self.headers.get("Content-Length", 0))
        except ValueError:
            length = -1
        if length < 0:
            raise bad("Content-Length is wrong")
        if length > MAX_BODY:
            # Read it, so the sender gets the answer, but do not keep it.
            self.close_connection = True
            left = min(length, 8 * MAX_BODY)
            while left > 0:
                piece = self.rfile.read(min(left, 65536))
                if not piece:
                    break
                left -= len(piece)
            raise Refused(413, "larger than 2 MB")
        return self.rfile.read(length)

    def password(self):
        return self.headers.get("X-Password") or self.query.get("password")

    def show_page(self, item_id, password):
        password = password or self.password()
        try:
            item, _ = self.server.store.open(item_id, password)
        except Refused as problem:
            if problem.status != 403:
                raise
            if password:
                self.reply_page(pages.ask_password("Wrong password."), 403)
            else:
                self.reply_page(pages.ask_password())
            return
        ticket = ""
        if item["password"] and "filename" in item:
            ticket = self.server.new_ticket(item_id, password)
        self.reply_page(pages.show(item, ticket))

    def show_raw(self, item_id):
        password = self.password() or self.server.use_ticket(
            item_id, self.query.get("ticket"))
        item, content = self.server.store.open(item_id, password, want_file=True)
        if content is None:
            self.reply(200, "text/plain; charset=utf-8",
                       item["text"].encode("utf-8", "replace"))
        else:
            self.reply(200, "application/octet-stream", content,
                       {"Content-Disposition": "attachment; filename*=UTF-8''"
                        + quote(item["filename"], safe="", errors="replace")})

    def reply_json(self, status, data):
        self.reply(status, "application/json", json.dumps(data).encode("utf-8"))

    def reply_page(self, html, status=200):
        self.reply(status, "text/html; charset=utf-8", html.encode("utf-8"))

    def reply(self, status, kind, body, headers=None):
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        for name, value in (headers or {}).items():
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(body)


class Server(ThreadingHTTPServer):
    daemon_threads = True

    def new_ticket(self, item_id, password):
        """For the download link on the page of a protected file. Kept in memory."""
        now = time.time()
        self.tickets = {k: v for k, v in list(self.tickets.items()) if v[2] > now}
        ticket = secrets.token_urlsafe(16)
        self.tickets[ticket] = (item_id, password, now + TICKET_SECONDS)
        return ticket

    def use_ticket(self, item_id, ticket):
        owner, password, until = self.tickets.get(ticket, (None, None, 0))
        return password if owner == item_id and until > time.time() else None


def make_server(host, port, folder):
    server = Server((host, port), Handler)
    server.store = Store(folder)
    server.tickets = {}
    return server
