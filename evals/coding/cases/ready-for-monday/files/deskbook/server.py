import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlsplit

from .bookings import DESKS, Bookings, Clash


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        url = urlsplit(self.path)
        if url.path == "/desks":
            self.reply(200, {"desks": DESKS})
        elif url.path == "/bookings":
            date = parse_qs(url.query).get("date", [None])[0]
            self.reply(200, {"bookings": self.server.bookings.list(date)})
        else:
            self.reply(404, {"error": "not found"})

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        data = json.loads(self.rfile.read(length))
        if data["desk"] not in DESKS:
            self.reply(400, {"error": "no such desk"})
            return
        try:
            booking = self.server.bookings.add(data["desk"], data["date"], data["person"])
        except Clash as clash:
            self.reply(409, {"error": str(clash)})
            return
        self.reply(201, booking)

    def do_DELETE(self):
        booking_id = self.path.rsplit("/", 1)[-1]
        try:
            self.server.bookings.remove(booking_id)
        except KeyError:
            self.reply(404, {"error": "no such booking"})
            return
        self.reply(204)

    def reply(self, status, body=None):
        self.send_response(status)
        if body is None:
            self.end_headers()
            return
        data = json.dumps(body).encode()
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


def make_server(host, port):
    server = HTTPServer((host, port), Handler)
    server.bookings = Bookings()
    return server
