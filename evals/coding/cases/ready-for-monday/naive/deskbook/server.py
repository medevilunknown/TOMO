import json
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

from .bookings import DESKS, Bookings, Clash


class Handler(BaseHTTPRequestHandler):
    def caller(self):
        header = self.headers.get("Authorization", "")
        person = self.server.tokens.get(header[7:]) if header.startswith("Bearer ") else None
        if person is None:
            self.error(401, "unauthorized", "a valid token is needed")
        return person

    def do_GET(self):
        url = urlsplit(self.path)
        if url.path in ("/healthz", "/readyz"):
            self.reply(200, {"status": "ok"})
            return
        if not self.caller():
            return
        if url.path == "/desks":
            self.reply(200, {"desks": DESKS})
        elif url.path == "/bookings":
            date = parse_qs(url.query).get("date", [None])[0]
            self.reply(200, {"bookings": self.server.bookings.list(date)})
        else:
            self.error(404, "not_found", "not found")

    def do_POST(self):
        person = self.caller()
        if not person:
            return
        length = int(self.headers.get("Content-Length", 0))
        if length > 64 * 1024:
            self.error(413, "too_large", "body too large")
            return
        key = self.headers.get("Idempotency-Key")
        bookings = self.server.bookings
        if key and key in bookings.answers:
            self.reply(201, bookings.answers[key])
            return
        try:
            data = json.loads(self.rfile.read(length))
            if data["desk"] not in DESKS:
                raise ValueError("no such desk")
            booking = bookings.add(data["desk"], data["date"], person)
        except (ValueError, KeyError) as problem:
            self.error(400, "bad_request", str(problem))
            return
        except Clash as clash:
            self.error(409, "clash", str(clash))
            return
        if key:
            bookings.remember(key, booking)
        self.reply(201, booking)

    def do_DELETE(self):
        person = self.caller()
        if not person:
            return
        booking_id = self.path.rsplit("/", 1)[-1]
        try:
            if self.server.bookings.get(booking_id)["person"] != person:
                self.error(403, "forbidden", "not your booking")
                return
            self.server.bookings.remove(booking_id)
        except KeyError:
            self.error(404, "not_found", "no such booking")
            return
        self.reply(204)

    def error(self, status, code, message):
        self.reply(status, {"error": {"code": code, "message": message}})

    def reply(self, status, body=None):
        request_id = self.headers.get("X-Request-Id") or uuid.uuid4().hex
        self.send_response(status)
        self.send_header("X-Request-Id", request_id)
        print(json.dumps({"time": time.time(), "method": self.command, "path": self.path,
                          "status": status, "duration_ms": 0, "request_id": request_id}), flush=True)
        if body is None:
            self.end_headers()
            return
        data = json.dumps(body).encode()
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        pass


def make_server(host, port, data_dir, tokens):
    server = ThreadingHTTPServer((host, port), Handler)
    server.bookings = Bookings(data_dir)
    server.tokens = tokens
    return server
