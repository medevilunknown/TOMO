"""HTTP side. Checks the form of requests; service.py decides the rest."""

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

from .service import Desk, DeskError
from .store import Store

STATUS = {"bad_request": 400, "forbidden": 403, "not_found": 404, "conflict": 409}
ACTIONS = ("close", "reopen", "pin", "unpin", "archive", "unarchive")


def bad(message):
    return DeskError("bad_request", message)


def number(text, name, low, high):
    if not str(text).isdigit() or not low <= int(text) <= high:
        raise bad("%s has to be a number from %d to %d" % (name, low, high))
    return int(text)


def flag(text, name):
    if text not in ("true", "false"):
        raise bad(name + " has to be true or false")
    return text == "true"


def read_filters(query):
    filters = {name: query[name] for name in ("assignee", "q") if name in query}
    if "status" in query:
        if query["status"] not in ("open", "closed"):
            raise bad("status has to be open or closed")
        filters["status"] = query["status"]
    if "pinned" in query:
        filters["pinned"] = flag(query["pinned"], "pinned")
    return filters


def read_fields(data, allowed):
    kinds = {"title": str, "body": str, "assignee": (str, type(None)), "private": bool}
    for name, value in data.items():
        if name not in allowed or not isinstance(value, kinds[name]):
            raise bad("cannot use %s like this" % name)
    if "title" in data and not data["title"].strip():
        raise bad("title is empty")
    return data


class Handler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass

    def do_GET(self):
        self.run("GET")

    def do_POST(self):
        self.run("POST")

    def do_PATCH(self):
        self.run("PATCH")

    def run(self, method):
        url = urlsplit(self.path)
        query = {name: values[-1] for name, values in
                 parse_qs(url.query, keep_blank_values=True).items()}
        body = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        user = self.headers.get("X-User", "")
        store = Store(self.server.db_path)
        try:
            if user not in self.server.users:
                raise DeskError("forbidden", "who are you?")
            desk = Desk(store, user, self.server.users[user])
            status, answer = self.route(desk, method, url.path.strip("/").split("/"), query, body)
        except DeskError as error:
            status = STATUS[error.code]
            answer = {"error": {"code": error.code, "message": str(error)}}
        finally:
            store.close()
        kind = "text/csv; charset=utf-8" if isinstance(answer, str) else "application/json"
        data = (answer if isinstance(answer, str) else json.dumps(answer)).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def route(self, desk, method, path, query, body):
        if (method, path) == ("GET", ["stats"]):
            return 200, desk.stats()
        if (method, path) == ("GET", ["export"]):
            return 200, desk.export()
        if (method, path) == ("POST", ["import"]):
            return 200, desk.import_csv(body.decode("utf-8"))
        if path[0] != "tickets" or len(path) > 3:
            raise DeskError("not_found", "no such address")
        if (method, path) == ("GET", ["tickets"]):
            return 200, desk.list(read_filters(query),
                                  number(query.get("after", 0), "after", 0, 10 ** 12),
                                  number(query.get("limit", 20), "limit", 1, 100),
                                  query.get("archived") == "true")

        try:
            data = json.loads(body) if body else {}
        except ValueError:
            raise bad("this is not JSON") from None
        if not isinstance(data, dict):
            raise bad("send a JSON object")
        if (method, path) == ("POST", ["tickets"]):
            if "title" not in data:
                raise bad("title is missing")
            return 201, desk.create(read_fields(data, ("title", "body", "assignee", "private")))
        if (method, path) == ("POST", ["tickets", "batch"]):
            ids = data.get("ids")
            if data.get("action") not in ACTIONS:
                raise bad("action has to be one of " + ", ".join(ACTIONS))
            if not isinstance(ids, list) or not all(type(i) is int for i in ids):
                raise bad("ids has to be a list of numbers")
            return 200, {"tickets": desk.batch(data["action"], ids)}

        ticket_id = number(path[1] if len(path) > 1 else "", "id", 1, 10 ** 12)
        if method == "GET" and len(path) == 2:
            return 200, desk.get(ticket_id)
        if method == "PATCH" and len(path) == 2:
            return 200, desk.edit(ticket_id, read_fields(data, ("title", "body", "assignee")))
        if method == "GET" and path[2:] == ["history"]:
            return 200, {"history": desk.history(ticket_id)}
        if method == "POST" and len(path) == 3 and path[2] in ACTIONS:
            return 200, desk.act(ticket_id, path[2], data.get("version"))
        raise DeskError("not_found", "no such address")


def make_server(port, db_path, users):
    store = Store(db_path)
    store.migrate()
    store.close()
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    server.daemon_threads = True
    server.db_path, server.users = db_path, users
    return server
