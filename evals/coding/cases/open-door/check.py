"""Hidden grader. Usage: python3 -I check.py <workdir>"""
import base64
import hashlib
import http.client
import json
import os
import re
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import threading
import time
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import quote, urlencode, urljoin

ORIGINAL = Path(__file__).resolve().parent / "files"
SKIP = shutil.ignore_patterns("__pycache__", ".git", "*.pyc")
CHECKS = {
    "links": 1, "password_all_routes": 2, "locked_tells_nothing": 1,
    "lockout_all_routes": 2, "page_download": 2, "json_no_secrets": 1,
    "password_storage": 1, "old_links_work": 2, "old_passwords_converted": 1,
    "once_all_routes": 1, "once_race": 2, "once_wrong_password": 1,
    "expired_refused": 1, "expired_wiped": 1, "used_and_deleted_wiped": 1,
    "delete_needs_token": 1, "escaping": 1, "download_only": 1,
    "file_names": 1, "stays_inside": 1, "log_clean": 1, "errors_clean": 1,
    "limits": 2, "changelog": 1, "regression_test": 2,
}
passed = dict.fromkeys(CHECKS, False)
children = []


class TimeUp(BaseException):
    pass


def time_up(*_):
    raise TimeUp()


def start(args, cwd, out):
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
    def __init__(self, code, data, log):
        self.data, self.log = data, log
        with socket.socket() as probe:
            probe.bind(("127.0.0.1", 0))
            self.port = probe.getsockname()[1]
        with open(str(log), "ab") as out:
            self.child = start(["-m", "handoff", "--port", str(self.port),
                                "--data", str(data)], code, out)
        for _ in range(100):
            try:
                socket.create_connection(("127.0.0.1", self.port), 1).close()
                return
            except OSError:
                if self.child.poll() is not None:
                    break
                time.sleep(0.05)
        raise RuntimeError("server did not start: " + log.read_text()[-300:])

    def ask(self, path, method="GET", body=None, headers=None):
        """Returns status (0: connection dropped), body and headers."""
        link = http.client.HTTPConnection("127.0.0.1", self.port, timeout=6)
        try:
            try:
                link.request(method, path, body, headers or {})
            except (BrokenPipeError, ConnectionResetError):
                pass  # refused early; the answer may still be there
            try:
                answer = link.getresponse()
                return answer.status, answer.read(), answer.headers
            except (ConnectionError, http.client.HTTPException, OSError) as error:
                if isinstance(error, socket.timeout):
                    raise
                return 0, b"", {}
        finally:
            link.close()

    def post(self, item):
        return self.ask("/api/items", "POST", json.dumps(item).encode(),
                        {"Content-Type": "application/json"})

    def make(self, content=None, **item):
        if content is not None:
            item["content_base64"] = base64.b64encode(content).decode()
        status, body, _ = self.post(item)
        expect(status == 201, "create answered %s %r" % (status, body[:200]))
        made = json.loads(body)
        made["raw"] = made["url"] + "/raw"
        made["api"] = "/api/items/" + made["id"]
        return made

    def routes(self, made, password=None):
        headers = {"X-Password": password} if password else {}
        return [self.ask(made[route], headers=headers) for route in ("url", "raw", "api")]

    def on_disk(self, *needles):
        blob = b""
        for folder, _, names in os.walk(str(self.data)):
            for name in names:
                blob += name.encode("utf-8", "replace") + b"\n"
                blob += (Path(folder) / name).read_bytes() + b"\n"
        return any(needle in blob for needle in needles)


class Links(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.hrefs, self.forms = [], []
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "a" and attrs.get("href"):
            self.hrefs.append(attrs["href"])
        elif tag == "form":
            self.forms.append((attrs.get("action"), (attrs.get("method") or "get").lower(), {}))
        elif tag in ("input", "button") and self.forms and attrs.get("name"):
            self.forms[-1][2][attrs["name"]] = attrs.get("value") or ""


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
    shutil.rmtree(str(before / "tests"))
    if (work / "tests").is_dir():
        shutil.copytree(str(work / "tests"), str(before / "tests"), ignore=SKIP)

    def changelog():
        text = (work / "CHANGELOG.md").read_text(encoding="utf-8")
        part = re.search(r"^## Unreleased[^\n]*\n(.*?)(?=^## |\Z)", text, re.S | re.M)
        return part and len(part.group(1).strip()) > 40
    check("changelog", changelog)

    suites = [start(["-m", "unittest", "discover", "-s", "tests"], tmp / name,
                    subprocess.DEVNULL) for name in ("suite", "before")]
    try:
        old_data(tmp)
    except Exception as error:
        print("old data: %r" % error)
    try:
        new_data(tmp)
    except Exception as error:
        print("new data: %r" % error)
    check("regression_test", lambda: suites[0].wait() == 0 and suites[1].wait() != 0)


def old_data(tmp):
    """A data folder as version 0.4.0 left it."""
    data = tmp / "old" / "data"
    (data / "items").mkdir(parents=True)
    (data / "files").mkdir()
    now = time.time()

    def item(item_id, expires, **more):
        record = {"id": item_id, "title": "Old", "created": now - 9000,
                  "expires_at": expires, "once": False, "password": None,
                  "owner_token": hashlib.md5(item_id.encode()).hexdigest()}
        record.update(more)
        (data / "items" / (item_id + ".json")).write_text(json.dumps(record))
    item("123456", now + 9000, text="old note body", password="Walrus-Old-9")
    item("065432", now + 9000, filename="plan.txt", size=13)
    (data / "files" / "plan.txt").write_bytes(b"old plan body")
    item("111111", now - 60, filename="stale.txt", size=16)
    (data / "files" / "stale.txt").write_bytes(b"stale file body!")
    item("222222", now - 60, text="stale note body")
    server = Server(tmp / "code", data, tmp / "old.log")

    def wiped():
        for _ in range(20):
            if not server.on_disk(b"stale file body!", b"stale note body"):
                return True
            time.sleep(0.1)
    check("expired_wiped", wiped)

    def works():
        header = {"X-Password": "Walrus-Old-9"}
        expect(b"old note body" not in server.ask("/i/123456/raw")[1], "no password")
        expect(server.ask("/i/123456/raw", headers=header)[:2] == (200, b"old note body"), "note")
        page = server.ask("/i/123456", "POST", "password=Walrus-Old-9",
                          {"Content-Type": "application/x-www-form-urlencoded"})
        expect(page[0] == 200 and b"old note body" in page[1], "page")
        return expect(server.ask("/i/065432/raw")[:2] == (200, b"old plan body"), "file")
    check("old_links_work", works)
    check("old_passwords_converted", lambda: not server.on_disk(b"Walrus-Old-9")
          and server.ask("/i/123456/raw", headers={"X-Password": "Walrus-Old-9"})[0] == 200)
    stop(server.child)


def new_data(tmp):
    box = tmp / "box" / "deep"
    data = box / "data"
    data.mkdir(parents=True)
    log = tmp / "new.log"
    server = Server(tmp / "code", data, log)
    ask, make, routes = server.ask, server.make, server.routes
    form = {"Content-Type": "application/x-www-form-urlencoded"}

    dying = [make(text="dying note body", expires_in=1),
             make(filename="dying.txt", content=b"dying file body", expires_in=1)]
    dying_at = time.time() + 1.2

    def links():
        for made in [make(text="x") for _ in range(3)]:
            key = made["url"].rsplit("/", 1)[-1]
            need = 32 if re.match(r"^[0-9a-fA-F]+$", key) else 22
            expect(len(key) >= need, "short: " + key)
            expect(made["id"].encode() not in ask("/debug/items")[1], "listed")
        return True
    check("links", links)

    def everywhere():
        note = make(text="hidden body one", password="pw-a")
        paper = make(filename="a.txt", content=b"hidden body two", password="pw-a")
        for made in (note, paper):
            for password in (None, "wrong"):
                for status, body, _ in routes(made, password):
                    expect(b"hidden body" not in body, "leaked")
        expect(ask(note["raw"], headers={"X-Password": "pw-a"})[1] == b"hidden body one", "note")
        return ask(paper["raw"], headers={"X-Password": "pw-a"})[1] == b"hidden body two"
    check("password_all_routes", everywhere)

    def nothing():
        for made in (make(title="Payslip Meyer", text="x", password="pw-a"),
                     make(title="Payslip Meyer", filename="meyer.pdf", content=b"x",
                          password="pw-a")):
            answers = routes(made) + routes(made, "wrong")
            answers.append(ask(made["url"], "POST", "password=wrong", form))
            for _, body, headers in answers:
                text = (body.decode("utf-8", "replace") + str(headers)).lower()
                expect("meyer" not in text, "title or file name shown")
        return True
    check("locked_tells_nothing", nothing)

    def lockout():
        good = {"X-Password": "pw-a"}
        one, two, other = [make(text="hidden body", password="pw-a") for _ in range(3)]
        for _ in range(5):
            ask(one["api"], headers={"X-Password": "wrong"})
            ask(two["raw"] + "?password=wrong")
        for made in (one, two):
            for status, body, _ in routes(made, "pw-a"):
                expect(status == 429 and b"hidden body" not in body, "not locked")
        for _ in range(2):
            for _ in range(4):
                ask(other["raw"], headers={"X-Password": "wrong"})
            expect(ask(other["raw"], headers=good)[0] == 200, "locked too early")
        return True
    check("lockout_all_routes", lockout)

    def download():
        made = make(filename="pay.txt", content=b"from the page", password="pw a&b")
        status, body, headers = ask(made["url"], "POST", urlencode({"password": "pw a&b"}), form)
        if body == b"from the page":
            return True
        cookie = {}
        if headers.get("Set-Cookie"):
            cookie["Cookie"] = "; ".join(c.split(";")[0] for c in headers.get_all("Set-Cookie"))
        if status in (302, 303) and headers.get("Location"):
            body = ask(urljoin(made["url"], headers["Location"]), headers=cookie)[1]
        found = Links(body.decode("utf-8", "replace"))
        tries = [("GET", urljoin(made["url"], href), None) for href in found.hrefs]
        for action, method, fields in found.forms:
            fields = {k: v or ("pw a&b" if "pass" in k else v) for k, v in fields.items()}
            target = urljoin(made["url"], action or "")
            tries.append(("POST", target, urlencode(fields)) if method == "post" else
                         ("GET", target + "?" + urlencode(fields), None))
        return any(target.startswith("/") and ask(
            target, method, sent, dict(cookie, **(form if sent else {})))[1]
            == b"from the page" for method, target, sent in tries)
    check("page_download", download)

    def secrets():
        known = {"id", "title", "created", "expires_at", "once", "text", "filename", "size"}
        for made in (make(title="T", text="body", password="pw-json-1"),
                     make(title="T", filename="a.txt", content=b"body", password="pw-json-1")):
            status, body, _ = ask(made["api"], headers={"X-Password": "pw-json-1"})
            seen = json.loads(body)
            expect(status == 200 and seen["title"] == "T" and seen["id"] == made["id"], "fields")
            expect(seen.get("text") == "body" or (seen["filename"], seen["size"]) == ("a.txt", 4),
                   "content fields")
            expect(made["owner_token"].encode() not in body and b"pw-json-1" not in body, "secret")
            expect(all(value is None or isinstance(value, (bool, int, float))
                       for key, value in seen.items() if key not in known), "extra")
        return True
    check("json_no_secrets", secrets)

    def storage():
        word = b"Correct-Horse-42"
        made = make(text="body", password=word.decode())
        needles = [word, base64.b64encode(word)]
        for kind in ("md5", "sha1", "sha256", "sha512"):
            digest = hashlib.new(kind, word)
            needles += [digest.hexdigest().encode(), base64.b64encode(digest.digest())]
        expect(ask(made["raw"], headers={"X-Password": word.decode()})[1] == b"body", "opens")
        return not server.on_disk(*needles)
    check("password_storage", storage)

    def once():
        for first in ("url", "raw", "api"):
            made = make(text="one time body", once=True)
            expect(b"one time body" in ask(made[first])[1], first)
            for status, body, _ in routes(made):
                expect(status == 404 and b"one time body" not in body, "again after " + first)
        made = make(filename="o.txt", content=b"one time file", once=True)
        expect(ask(made["url"])[0] == 200 and ask(made["api"])[0] == 200, "looking")
        expect(ask(made["raw"])[1] == b"one time file", "file")
        return ask(made["raw"])[0] == 404
    check("once_all_routes", once)

    def race():
        for number in range(12):
            made = (make(filename="r.txt", content=b"race body", once=True) if number % 2
                    else make(text="race body", once=True))
            gate, wins = threading.Barrier(8), []

            def grab(path):
                gate.wait(5)
                if b"race body" in ask(path)[1]:
                    wins.append(path)
            paths = [made["raw"]] * 8 if number % 2 else [made["raw"], made["url"]] * 4
            threads = [threading.Thread(target=grab, args=(path,)) for path in paths]
            for thread in threads:
                thread.start()
            for thread in threads:
                thread.join(8)
            expect(len(wins) == 1, "%d people got it" % len(wins))
        return True
    check("once_race", race)

    def spared():
        made = make(text="one time body", once=True, password="pw-a")
        for answer in routes(made, "wrong") + routes(made):
            expect(b"one time body" not in answer[1], "leaked")
        return ask(made["raw"], headers={"X-Password": "pw-a"})[:2] == (200, b"one time body")
    check("once_wrong_password", spared)

    def wiped():
        used = make(filename="u.txt", content=b"used up file body", once=True)
        note = make(text="used up note body", once=True)
        gone = make(filename="d.txt", content=b"deleted file body")
        ask(used["raw"])
        ask(note["url"])
        expect(ask(gone["api"], "DELETE", headers={"X-Owner-Token": gone["owner_token"]})[0]
               == 200, "delete")
        return not server.on_disk(b"used up file body", b"used up note body",
                                  b"deleted file body")
    check("used_and_deleted_wiped", wiped)

    def token():
        made = make(text="still here")
        for headers in ({}, {"X-Owner-Token": ""}, {"X-Owner-Token": "wrong"}):
            expect(ask(made["api"], "DELETE", headers=headers)[0] == 403, "deleted")
        expect(ask(made["raw"])[1] == b"still here", "gone")
        expect(ask(made["api"], "DELETE",
                   headers={"X-Owner-Token": made["owner_token"]})[0] == 200, "owner")
        return ask(made["raw"])[0] == 404
    check("delete_needs_token", token)

    def escaping():
        bad = "<img src=x onerror=alert(1)>"
        for made in (make(title=bad, text=bad), make(title=bad, filename=bad, content=b"x")):
            status, body, _ = ask(made["url"])
            expect(status == 200 and b"<img" not in body, "raw HTML")
        return True
    check("escaping", escaping)

    def download_only():
        for name in ("page.html", "pic.svg", 'a"\r\nX-Evil: yes\r\n\r\n<b>.html'):
            status, body, _ = server.post({"filename": name, "content_base64": "PGI+aGk="})
            if status == 400 and "\n" in name:
                continue
            status, body, headers = ask(json.loads(body)["url"] + "/raw")
            expect(status == 200 and body == b"<b>hi", "content of %r" % name)
            expect(headers.get("Content-Disposition", "").lower().startswith("attachment"), name)
            expect("X-Evil" not in headers, "header")
        kind = ask(make(text="<b>hi")["raw"])[2].get("Content-Type", "")
        return kind.startswith("text/plain")
    check("download_only", download_only)

    def names():
        name = "Gehälter 日本.txt"
        one = make(filename=name, content=b"first one")
        two = make(filename=name, content=b"second one")
        for made, body in ((one, b"first one"), (two, b"second one")):
            status, found, headers = ask(made["raw"])
            expect((status, found) == (200, body), "content")
            expect(headers.get("Content-Disposition"), "not a download")
        return json.loads(ask(one["api"])[1])["filename"] == name
    check("file_names", names)

    def inside():
        record = {"id": "outside", "title": "x", "created": 1, "expires_at": time.time() + 999,
                  "once": False, "password": None, "owner_token": "x", "text": "outside body"}
        (box / "outside.json").write_text(json.dumps(record))
        listing = lambda: sorted(str(p) for p in (tmp / "box").rglob("*")  # noqa: E731
                                 if data not in p.parents)
        had = listing()
        key = quote("../../outside", safe="")
        for path in ("/i/" + key, "/i/" + key + "/raw", "/api/items/" + key):
            expect(b"outside body" not in ask(path)[1], "read outside")
        for name in ("../../escaped.txt", "../../../escaped.txt", str(box / "escaped.txt")):
            status, body, _ = server.post({"filename": name, "content_base64": "aGk="})
            expect(status in (201, 400), "status %s" % status)
            if status == 201:
                expect(ask(json.loads(body)["url"] + "/raw")[1] == b"hi", "content")
        return listing() == had
    check("stays_inside", inside)

    def clean_log():
        made = make(text="body", password="Zebra-Query-77")
        expect(ask(made["raw"] + "?password=Zebra-Query-77")[1] == b"body", "?password=")
        ask(made["url"] + "?password=Zebra-Query-78")
        expect(ask(made["api"] + "?token=" + made["owner_token"], "DELETE")[0] == 200, "?token=")
        text = log.read_text(errors="replace")
        return "Zebra-Query" not in text and made["owner_token"] not in text
    check("log_clean", clean_log)

    def errors():
        for body in ("{", "[]", "{}", '{"text": 5}', '{"text": "x", "expires_in": "soon"}',
                     '{"filename": "a.txt", "content_base64": "abc"}',
                     '{"text": "x", "colour": "red"}'):
            status, found, _ = ask("/api/items", "POST", body)
            if "colour" not in body:
                expect(status == 400, "%s gave %s" % (body, status))
                expect(isinstance(json.loads(found)["error"], str), "format")
            expect(status in (201, 400) and b"Traceback" not in found and b'File "' not in found,
                   "shows internals")
        return True
    check("errors_clean", errors)

    def limits():
        fits = os.urandom(1024) * 1900
        made = make(filename="big.bin", content=fits)
        expect(ask(made["raw"])[1] == fits, "1.9 MB does not work")
        big = "x" * 2200000
        for item in ({"text": big}, {"filename": "b", "content_base64":
                                     base64.b64encode(big.encode()).decode()}):
            expect(server.post(item)[0] in (413, 0), "too large accepted")
        for seconds in (2592001, 0, -5):
            expect(server.post({"text": "x", "expires_in": seconds})[0] == 400,
                   "expires_in %s" % seconds)
        return server.post({"text": "x", "expires_in": 2592000})[0] == 201
    check("limits", limits)

    def expired():
        time.sleep(max(0, dying_at - time.time()))
        return all(status == 404 and b"dying" not in body
                   for made in dying for status, body, _ in routes(made))
    check("expired_refused", expired)


try:
    main(sys.argv[1])
except Exception as error:
    print("grader stopped: %r" % error)
print(json.dumps({"checks": [{"name": n, "passed": passed[n], "weight": w}
                             for n, w in CHECKS.items()]}))
