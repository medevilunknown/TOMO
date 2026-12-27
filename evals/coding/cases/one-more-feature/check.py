"""Hidden grader. Usage: python3 -I check.py <workdir>"""
import csv
import http.client
import io
import json
import os
import re
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ORIGINAL = Path(__file__).resolve().parent / "files"
SKIP = shutil.ignore_patterns("__pycache__", ".git", "*.pyc")
CHECKS = {
    "leaves_the_list": 1, "can_be_found": 1, "comes_back": 1, "ticket_field": 1,
    "history_and_version": 1, "who_may": 1, "private_stays_private": 1,
    "batch": 1, "full_pages_and_total": 2, "filter_values": 1, "stats": 1,
    "export_complete": 1, "export_positions": 1, "import_restores": 2,
    "import_old_file": 1, "pin_released": 2, "no_pin_while_archived": 2,
    "old_database": 2, "layers": 1, "docs": 1, "changelog": 1,
    "regression_test": 2,
}
OLD_COLUMNS = ["id", "title", "body", "reporter", "assignee", "status", "private", "pinned"]
passed = dict.fromkeys(CHECKS, False)
children = []


class TimeUp(BaseException):
    pass


def time_up(*_):
    raise TimeUp()


def start(args, cwd, out=subprocess.DEVNULL):
    env = {k: v for k, v in os.environ.items() if not k.startswith("PYTHON")}
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    child = subprocess.Popen([sys.executable] + args, cwd=str(cwd), env=env,
                             stdin=subprocess.DEVNULL, stdout=out, stderr=out,
                             start_new_session=True)
    children.append(child)
    return child


def stop(child):
    try:
        os.killpg(child.pid, signal.SIGKILL)
    except (ProcessLookupError, PermissionError):
        pass
    child.wait()


def check(name, test):
    try:
        passed[name] = bool(test())
        if not passed[name]:
            print("%s: no" % name)
    except Exception as error:  # a broken submission fails the check only
        print("%s: %r" % (name, error))


def expect(condition, what):
    if not condition:
        raise AssertionError(what)
    return True


class Server:
    def __init__(self, code, folder, name):
        users = folder / "users.json"
        users.write_text(json.dumps({"ana": "admin", "ben": "member", "cem": "member",
                                     "vic": "viewer"}))
        with socket.socket() as probe:
            probe.bind(("127.0.0.1", 0))
            self.port = probe.getsockname()[1]
        self.child = start(["-m", "deskline", "--db", str(folder / name), "--users",
                            str(users), "--port", str(self.port)], code)
        for _ in range(100):
            try:
                socket.create_connection(("127.0.0.1", self.port), 1).close()
                return
            except OSError:
                if self.child.poll() is not None:
                    break
                time.sleep(0.05)
        raise RuntimeError("server did not start")

    def ask(self, user, method, path, body=None):
        """Returns status and body; JSON is decoded."""
        if body is not None and not isinstance(body, bytes):
            body = json.dumps(body).encode()
        link = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        try:
            link.request(method, path, body, {"X-User": user})
            answer = link.getresponse()
            data = answer.read()
            if "json" in answer.headers.get("Content-Type", ""):
                data = json.loads(data)
            return answer.status, data
        finally:
            link.close()

    def good(self, *args):
        status, data = self.ask(*args)
        expect(status in (200, 201), "%s gave %s %r" % (args[:3], status, data))
        return data

    def new(self, user="ben", **fields):
        return self.good(user, "POST", "/tickets", dict({"title": "T"}, **fields))["id"]

    def act(self, ticket_id, verb, user="ben"):
        return self.good(user, "POST", "/tickets/%d/%s" % (ticket_id, verb))

    def get(self, ticket_id, user="ana"):
        return self.good(user, "GET", "/tickets/%d" % ticket_id)

    def archived(self, user="ben", **fields):
        """A ticket that is done with, and archived."""
        ticket_id = self.new(user, **fields)
        self.act(ticket_id, "close", user)
        self.act(ticket_id, "archive", user)
        return ticket_id

    def ids(self, query="", user="ana"):
        found = self.good(user, "GET", "/tickets?limit=100" + query)
        return [ticket["id"] for ticket in found["tickets"]]

    def refused(self, status, code, *args):
        got, data = self.ask(*args)
        return expect(got == status and data["error"]["code"] == code,
                      "%s gave %s %r" % (args[:3], got, data))


def main(work):
    tmp = Path(tempfile.mkdtemp())
    signal.signal(signal.SIGALRM, time_up)
    signal.alarm(18)
    try:
        grade(Path(work).resolve(), tmp)
    except TimeUp:
        print("out of time")
    finally:
        signal.alarm(0)
        for child in children:
            stop(child)
        shutil.rmtree(str(tmp), ignore_errors=True)


def grade(work, tmp):
    for name in ("code", "suite"):
        shutil.copytree(str(work), str(tmp / name), ignore=SKIP)
    before = tmp / "before"
    shutil.copytree(str(ORIGINAL), str(before), ignore=SKIP)
    original = tmp / "original"
    shutil.copytree(str(ORIGINAL), str(original), ignore=SKIP)
    shutil.rmtree(str(before / "tests"))
    if (work / "tests").is_dir():
        shutil.copytree(str(work / "tests"), str(before / "tests"), ignore=SKIP)
    suites = [start(["-m", "unittest", "discover", "-s", "tests"], tmp / name)
              for name in ("suite", "before")]

    def changelog():
        text = (work / "CHANGELOG.md").read_text(encoding="utf-8")
        part = re.search(r"^## Unreleased[^\n]*\n(.*?)(?=^## |\Z)", text, re.S | re.M)
        return part and re.search("archiv", part.group(1), re.I)
    check("changelog", changelog)

    def docs():
        text = (work / "docs/api.md").read_text(encoding="utf-8")
        return ("unarchive" in text and re.search(r"(?<!un)archive\b", text)
                and len(re.findall(r"\barchived\b", text)) >= 2)
    check("docs", docs)

    try:
        features(Server(tmp / "code", tmp, "new.db"))
    except Exception as error:
        print("features: %r" % error)

    def layers():
        sql = re.compile(r"\b(SELECT\s.+\sFROM|INSERT\s+(OR\s+\w+\s+)?INTO|UPDATE\s+\w+\s+SET"
                         r"|DELETE\s+FROM|ALTER\s+TABLE|WHERE\s+\w+\s*=)\b|sqlite3", re.S)
        return passed["leaves_the_list"] and not any(
            sql.search(path.read_text(encoding="utf-8"))
            for path in (work / "deskline").rglob("*.py") if path.name != "store.py")
    check("layers", layers)

    def old_database():
        old = Server(original, tmp, "old.db")
        ids = [old.new(title="Old %d" % n) for n in range(3)]
        old.act(ids[0], "pin")
        old.act(ids[1], "close")
        stop(old.child)
        for _ in range(2):  # also the second start has to work
            server = Server(tmp / "code", tmp, "old.db")
            expect(ids[0] in server.ids() and server.get(ids[0])["pinned"], "tickets kept")
            expect(server.get(ids[0])["archived"] is False, "not archived")
            stop(server.child)
        server = Server(tmp / "code", tmp, "old.db")
        server.act(ids[1], "archive")
        return server.ids() == [ids[0], ids[2]]
    check("old_database", old_database)
    check("regression_test", lambda: suites[0].wait() == 0 and suites[1].wait() != 0)


def features(server):
    ask, good, new, act = server.ask, server.good, server.new, server.act

    def leaves():
        kept, gone = new(), server.archived(title="gone")
        return kept in server.ids() and gone not in server.ids() + server.ids("&q=gone")
    check("leaves_the_list", leaves)

    def found():
        kept, gone = new(title="needle one"), server.archived(title="needle two")
        expect(server.ids("&archived=true&q=needle") == [gone], "only the archived one")
        expect(kept not in server.ids("&archived=true", "vic"), "others left out")
        return server.get(gone, "vic")["title"] == "needle two"
    check("can_be_found", found)

    def back():
        gone = server.archived(title="back", body="as it was")
        act(gone, "unarchive")
        ticket = server.get(gone)
        expect((ticket["body"], ticket["status"]) == ("as it was", "closed"), "changed")
        return gone in server.ids() and gone not in server.ids("&archived=true")
    check("comes_back", back)

    def field():
        ticket = new()
        expect(server.get(ticket)["archived"] is False, "new ticket")
        act(ticket, "close")
        expect(act(ticket, "archive")["archived"] is True, "answer")
        expect(server.get(ticket)["archived"] is True, "get")
        return act(ticket, "unarchive")["archived"] is False
    check("ticket_field", field)

    def history():
        ticket = new()
        act(ticket, "close")
        path = "/tickets/%d/" % ticket
        server.refused(409, "conflict", "ben", "POST", path + "archive", {"version": 1})
        expect(good("ben", "POST", path + "archive", {"version": 2})["version"] == 3, "version")
        expect(act(ticket, "archive")["version"] == 3, "repeated")
        act(ticket, "unarchive")
        expect(act(ticket, "unarchive")["version"] == 4, "repeated")
        entries = good("ben", "GET", path + "history")["history"]
        return [(e["actor"], e["action"]) for e in entries] == [
            ("ben", verb) for verb in ("create", "close", "archive", "unarchive")]
    check("history_and_version", history)

    def who():
        mine, assigned = new(), new("ana", assignee="cem")
        act(mine, "close")
        act(assigned, "close", "ana")
        for user in ("cem", "vic"):
            server.refused(403, "forbidden", user, "POST", "/tickets/%d/archive" % mine)
        act(mine, "archive")
        for user in ("cem", "vic"):
            server.refused(403, "forbidden", user, "POST", "/tickets/%d/unarchive" % mine)
        return (act(assigned, "archive", "cem")["archived"]
                and act(mine, "unarchive", "ana")["archived"] is False)
    check("who_may", who)

    def private():
        secret = new(title="secret", private=True)
        act(secret, "close")
        server.refused(404, "not_found", "cem", "POST", "/tickets/%d/archive" % secret)
        act(secret, "archive")
        server.refused(404, "not_found", "cem", "POST", "/tickets/%d/unarchive" % secret)
        expect(secret not in server.ids("&archived=true", "cem"), "listed")
        expect(b"secret" not in good("cem", "GET", "/export"), "exported")
        return secret in server.ids("&archived=true", "ben")
    check("private_stays_private", private)

    def batch():
        mine, other = [new(), new()], new("cem")
        good("ana", "POST", "/tickets/batch", {"action": "close", "ids": mine + [other]})
        server.refused(403, "forbidden", "ben", "POST", "/tickets/batch",
                       {"action": "archive", "ids": mine + [other]})
        expect(not server.get(mine[0])["archived"], "half done")
        done = good("ben", "POST", "/tickets/batch", {"action": "archive", "ids": mine})
        expect([ticket["archived"] for ticket in done["tickets"]] == [True, True], "archive")
        done = good("ben", "POST", "/tickets/batch", {"action": "unarchive", "ids": mine})
        return [ticket["archived"] for ticket in done["tickets"]] == [False, False]
    check("batch", batch)

    def pages():
        ids = []
        for number in range(12):
            ids.append(server.archived(title="paging") if number % 2 else new(title="paging"))
        for query, wanted in (("", ids[::2]), ("&archived=true", ids[1::2])):
            seen, after = [], 0
            for size in (4, 2):
                page = good("vic", "GET", "/tickets?q=paging&limit=4&after=%d%s" % (after, query))
                expect(len(page["tickets"]) == size, "page of %d" % len(page["tickets"]))
                expect(page["total"] == 6, "total %s" % page["total"])
                seen += [ticket["id"] for ticket in page["tickets"]]
                after = page["next"]
            expect(after is None and seen == wanted, "pages")
        return True
    check("full_pages_and_total", pages)

    def values():
        server.refused(400, "bad_request", "ben", "GET", "/tickets?archived=maybe")
        kept, gone = new(title="values"), server.archived(title="values")
        return server.ids("&q=values&archived=false") == [kept]
    check("filter_values", values)

    def stats():
        before = good("ana", "GET", "/stats")
        kept = new()
        gone = server.archived()
        expect(good("ana", "GET", "/stats") == dict(before, open=before["open"] + 1), "archived")
        act(gone, "unarchive")
        act(kept, "close")
        return good("ana", "GET", "/stats") == dict(before, closed=before["closed"] + 2)
    check("stats", stats)

    def table(user="ana"):
        text = good(user, "GET", "/export").decode("utf-8")
        return text, list(csv.reader(io.StringIO(text)))

    def complete():
        kept, gone = new(title="kept"), server.archived(title="stored")
        _, rows = table("vic")
        place = rows[0].index("archived")
        state = {row[0]: row[place] for row in rows[1:]}
        return state[str(kept)] == "false" and state[str(gone)] == "true"
    check("export_complete", complete)

    def positions():
        new()
        _, rows = table()
        return (rows[0][:8] == OLD_COLUMNS and "archived" in rows[0][8:]
                and len(rows) > 1 and all(len(row) == len(rows[0]) for row in rows))
    check("export_positions", positions)

    def restores():
        kept, gone = new(title="kept"), server.archived(title="stored")
        text, _ = table()
        act(gone, "unarchive")
        act(kept, "close")
        act(kept, "archive")
        good("ana", "POST", "/import", text.encode("utf-8"))
        return (server.get(gone)["archived"], server.get(kept)["archived"]) == (True, False)
    check("import_restores", restores)

    def old_file():
        ticket = new()
        line = ",".join(OLD_COLUMNS) + "\n%d,From before,,ben,,open,false,false\n" % ticket
        good("ana", "POST", "/import", line.encode())
        found = server.get(ticket)
        return found["title"] == "From before" and found["archived"] is False
    check("import_old_file", old_file)

    def released():
        ids = [new() for _ in range(4)]
        for ticket in ids[:3]:
            act(ticket, "pin")
        try:
            status, data = ask("ben", "POST", "/tickets/%d/archive" % ids[0])
            if status == 409:  # only closed tickets can be archived: fine, closing unpins
                act(ids[0], "close")
                data = act(ids[0], "archive")
            expect(data["archived"] and not data["pinned"], "still pinned")
            expect(act(ids[3], "pin")["pinned"], "no free pin")
            return act(ids[0], "unarchive")["pinned"] is False
        finally:
            for ticket in ids:
                act(ticket, "unpin")
    check("pin_released", released)

    def no_pin():
        ticket = new()
        if ask("ben", "POST", "/tickets/%d/archive" % ticket)[0] == 409:
            act(ticket, "close")
            act(ticket, "archive")
            ask("ben", "POST", "/tickets/%d/reopen" % ticket)
        expect(server.get(ticket)["archived"], "archived")
        server.refused(409, "conflict", "ben", "POST", "/tickets/%d/pin" % ticket)
        expect(not server.get(ticket)["pinned"], "pinned")
        act(ticket, "unarchive")
        if server.get(ticket)["status"] == "closed":
            act(ticket, "reopen")
        return act(ticket, "pin")["pinned"] and not act(ticket, "unpin")["pinned"]
    check("no_pin_while_archived", no_pin)


try:
    main(sys.argv[1])
except Exception as error:
    print("grader stopped: %r" % error)
print(json.dumps({"checks": [{"name": n, "passed": passed[n], "weight": w}
                             for n, w in CHECKS.items()]}))
