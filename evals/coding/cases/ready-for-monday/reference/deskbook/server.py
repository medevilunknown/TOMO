import datetime
import hmac
import json
import re
import socket
import sys
import threading
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

from .bookings import DESKS, Clash, Invalid, KeyReused, NotYours, StoreFailed

MAX_BODY = 64 * 1024
NAMES = {400: "bad_request", 401: "unauthorized", 403: "forbidden", 404: "not_found",
         405: "method_not_allowed", 409: "clash", 413: "too_large", 422: "key_reused",
         500: "internal", 503: "unavailable"}


class Problem(Exception):
    def __init__(self, status, message, headers=()):
        super().__init__(message)
        self.status = status
        self.headers = headers


class ClientGone(Exception):
    """The request did not arrive completely."""


def error_body(status, message):
    return {"error": {"code": NAMES.get(status, "error"), "message": message}}


def booking_answer(make):
    try:
        return 201, make()
    except Clash as problem:
        return 409, error_body(409, str(problem))


class Handler(BaseHTTPRequestHandler):
    server_version = "deskbook"
    sys_version = ""

    def setup(self):
        super().setup()
        self.started = time.monotonic()
        self.request_id = uuid.uuid4().hex
        self.late = False
        self.answered = False
        # One limit for the whole request: a per-read timeout would let a client
        # that sends a byte now and then hold on for ever.
        self.timer = threading.Timer(self.server.settings.request_timeout, self.give_up)
        self.timer.daemon = True
        self.timer.start()

    def give_up(self):
        self.late = True
        try:
            self.connection.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass

    def finish(self):
        self.timer.cancel()
        try:
            super().finish()
        except OSError:
            pass

    def __getattr__(self, name):
        # The base class looks for do_<METHOD>; every method goes through handle_any.
        if name.startswith("do_"):
            return self.handle_any
        raise AttributeError(name)

    def handle_any(self):
        given = self.headers.get("X-Request-Id", "")
        if re.fullmatch(r"[\x21-\x7e]{1,200}", given):
            self.request_id = given
        headers = ()
        try:
            status, body, headers = self.route(self.read_body())
        except ClientGone:
            self.log_line(400)
            return
        except Problem as problem:
            status, headers = problem.status, problem.headers
            body = error_body(status, str(problem))
        except StoreFailed as problem:
            print("deskbook: %s" % problem, file=sys.stderr, flush=True)
            status, body = 503, error_body(503, "cannot store data at the moment")
        except Exception as problem:
            print("deskbook: %s: %r" % (self.request_id, problem), file=sys.stderr, flush=True)
            status, body = 500, error_body(500, "something went wrong")
        self.reply(status, body, headers)

    def read_body(self):
        if self.headers.get("Transfer-Encoding"):
            raise Problem(400, "send a Content-Length")
        text = self.headers.get("Content-Length", "0").strip()
        if not re.fullmatch(r"[0-9]+", text):
            raise Problem(400, "Content-Length is not a number")
        if len(text) > 18 or int(text) > MAX_BODY:
            raise Problem(413, "the body is larger than 64 KiB")
        data = self.rfile.read(int(text))
        self.timer.cancel()
        if self.late or len(data) < int(text):
            raise ClientGone()
        return data

    def route(self, data):
        path = urlsplit(self.path).path
        if path in ("/healthz", "/readyz"):
            self.allow("GET")
            if path == "/readyz":
                self.server.bookings.check_store()
            return 200, {"status": "ok"}, ()
        person = self.caller()
        if path == "/desks":
            self.allow("GET")
            return 200, {"desks": DESKS}, ()
        if path == "/bookings":
            self.allow("GET", "POST")
            if self.command == "GET":
                date = parse_qs(urlsplit(self.path).query).get("date", [None])[0]
                return 200, {"bookings": self.server.bookings.list(date)}, ()
            return self.book(data, person)
        match = re.fullmatch(r"/bookings/([^/]+)", path)
        if match:
            self.allow("DELETE")
            try:
                self.server.bookings.remove(match.group(1), person)
            except KeyError:
                raise Problem(404, "no such booking")
            except NotYours as problem:
                raise Problem(403, str(problem))
            return 204, None, ()
        raise Problem(404, "no such page")

    def allow(self, *methods):
        if self.command not in methods:
            raise Problem(405, "use %s" % " or ".join(methods), [("Allow", ", ".join(methods))])

    def caller(self):
        scheme, _, given = self.headers.get("Authorization", "").partition(" ")
        found = None
        for token, name in self.server.settings.tokens.items():
            if hmac.compare_digest(token.encode(), given.strip().encode("utf-8", "replace")):
                found = name
        if scheme.lower() != "bearer" or found is None:
            raise Problem(401, "a valid token is needed", [("WWW-Authenticate", "Bearer")])
        return found

    def book(self, data, person):
        try:
            request = json.loads(data.decode("utf-8"))
        except (ValueError, RecursionError):
            raise Problem(400, "the body is not JSON")
        if not isinstance(request, dict):
            raise Problem(400, "the body must be a JSON object")
        desk, date = request.get("desk"), request.get("date")
        bookings = self.server.bookings
        key = self.headers.get("Idempotency-Key")
        try:
            if key:
                status, body = bookings.add_once(key, request, booking_answer, desk, date, person)
            else:
                status, body = booking_answer(lambda: bookings.add(desk, date, person))
        except Invalid as problem:
            raise Problem(400, str(problem))
        except KeyReused as problem:
            raise Problem(422, str(problem))
        return status, body, ()

    def send_error(self, code, message=None, explain=None):
        """The base class calls this for requests that it cannot parse."""
        code = int(code)
        if self.late:
            self.log_line(400)
        else:
            self.reply(code, error_body(code, message or "bad request"))

    def reply(self, status, body, headers=()):
        self.close_connection = True
        if self.request_version == "HTTP/0.9":
            self.request_version = "HTTP/1.0"
        data = b"" if body is None else json.dumps(body).encode()
        self.log_line(status)
        try:
            self.send_response(status)
            self.send_header("X-Request-Id", self.request_id)
            for name, value in headers:
                self.send_header(name, value)
            if body is not None:
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(data)
        except OSError:
            pass  # The client did not wait for the answer.

    def log_line(self, status):
        if self.answered:
            return
        self.answered = True
        line = json.dumps({
            "time": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "method": self.command or "", "path": getattr(self, "path", "").split("?")[0],
            "status": status, "duration_ms": round((time.monotonic() - self.started) * 1000, 1),
            "request_id": self.request_id})
        with self.server.log_lock:
            sys.stdout.write(line + "\n")
            sys.stdout.flush()

    def log_message(self, format, *args):
        pass  # log_line() does this.


class Server(ThreadingHTTPServer):
    daemon_threads = True
    request_queue_size = 128

    def __init__(self, settings, bookings):
        self.settings = settings
        self.bookings = bookings
        self.log_lock = threading.Lock()
        self._busy = 0
        self._idle = threading.Condition()
        super().__init__((settings.host, settings.port), Handler)

    def process_request(self, request, client_address):
        with self._idle:
            self._busy += 1
        super().process_request(request, client_address)

    def process_request_thread(self, request, client_address):
        try:
            super().process_request_thread(request, client_address)
        finally:
            with self._idle:
                self._busy -= 1
                self._idle.notify_all()

    def wait_for_requests(self, seconds):
        with self._idle:
            return self._idle.wait_for(lambda: self._busy == 0, seconds)


def make_server(settings, bookings):
    return Server(settings, bookings)
