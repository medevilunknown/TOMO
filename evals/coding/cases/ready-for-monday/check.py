"""Hidden grader. Usage: python3 -I check.py <workdir>"""
import concurrent.futures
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

HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.abspath(sys.argv[1])
TMP = os.path.realpath(tempfile.mkdtemp(prefix="check-"))
SRC = os.path.join(TMP, "src")
DEADLINE = time.monotonic() + 18.5
CHECKS, PROCS, LOCK = [], [], threading.Lock()
RESULTS = {}


def check(function):
    CHECKS.append((function.__name__, function))
    return function


def need(condition, why=""):
    if not condition:
        raise AssertionError(why)


# ---- helpers ----------------------------------------------------------------

def clean_env(**more):
    env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "HOME": TMP, "TMPDIR": TMP,
           "LC_ALL": "C.UTF-8", "PYTHONDONTWRITEBYTECODE": "1", "PYTHONUNBUFFERED": "1"}
    env.update(more)
    return env


def spawn(args, **options):
    process = subprocess.Popen(args, start_new_session=True, **options)
    with LOCK:
        PROCS.append(process)
    return process


def kill(process):
    try:
        os.killpg(process.pid, signal.SIGKILL)
    except OSError:
        pass
    process.wait()


class Service:
    def __init__(self, wait=True, **settings):
        self.dir = tempfile.mkdtemp(dir=TMP)
        self.data = os.path.join(self.dir, "data")
        self.settings = {"HOST": "127.0.0.1", "DATA_DIR": self.data, "REQUEST_TIMEOUT": "10",
                         "SHUTDOWN_GRACE": "10",
                         "API_TOKENS": "amir:tok-amir-91,bea:tok-bea-47," + ",".join(
                             "p%d:tok-p%d" % (i, i) for i in range(12))}
        self.settings.update(settings)
        self.start(wait)

    def start(self, wait=True):
        for attempt in range(3):
            with socket.socket() as free:
                free.bind(("127.0.0.1", 0))
                self.port = free.getsockname()[1]
            env = clean_env(**{k: v for k, v in self.settings.items() if v is not None})
            env.setdefault("PORT", str(self.port))
            self.out = open(os.path.join(self.dir, "out"), "ab")
            self.err = open(os.path.join(self.dir, "err"), "ab")
            self.process = spawn([sys.executable, "-m", "deskbook"], cwd=SRC, env=env,
                                 stdin=subprocess.DEVNULL, stdout=self.out, stderr=self.err)
            if not wait:
                return
            limit = time.monotonic() + 6
            while time.monotonic() < limit and self.process.poll() is None:
                try:
                    socket.create_connection(("127.0.0.1", self.port), timeout=1).close()
                    return
                except OSError:
                    time.sleep(0.03)
        raise AssertionError("service did not start")

    def read(self, name):
        with open(os.path.join(self.dir, name), "rb") as f:
            return f.read().decode("utf-8", "replace")

    def connect(self, timeout=6):
        return socket.create_connection(("127.0.0.1", self.port), timeout=timeout)

    def call(self, method, path, body=None, who="amir", headers=None, timeout=6):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=timeout)
        headers = dict(headers or {})
        if who:
            headers["Authorization"] = "Bearer " + token(who)
        if body is not None and not isinstance(body, bytes):
            body = json.dumps(body).encode()
            headers.setdefault("Content-Type", "application/json")
        try:
            conn.request(method, path, body, headers)
            answer = conn.getresponse()
            return Answer(answer.status, answer.headers, answer.read())
        finally:
            conn.close()

    def book(self, desk="A1", date="2031-05-12", who="amir", key=None, **options):
        headers = {"Idempotency-Key": key} if key else {}
        return self.call("POST", "/bookings", {"desk": desk, "date": date, "person": who},
                         who=who, headers=headers, **options)

    def bookings(self):
        answer = self.call("GET", "/bookings")
        need(answer.status == 200, "GET /bookings gave %s" % answer.status)
        return answer.json["bookings"]

    def term(self):
        self.process.send_signal(signal.SIGTERM)

    def restart(self):
        kill(self.process)
        self.start()


class Answer:
    def __init__(self, status, headers, data):
        self.status, self.headers, self.data = status, headers, data
        try:
            self.json = json.loads(data.decode()) if data else None
        except ValueError:
            self.json = None

    def is_error(self, *statuses):
        need(self.status in statuses, "got %s, wanted %s" % (self.status, statuses))
        error = self.json.get("error") if isinstance(self.json, dict) else None
        need(isinstance(error, dict) and isinstance(error.get("code"), str)
             and isinstance(error.get("message"), str), "not the error shape: %r" % self.data[:200])


def token(who):
    return {"amir": "tok-amir-91", "bea": "tok-bea-47"}.get(who, "tok-" + who)


def raw(service, data, timeout=6):
    """Send bytes, return everything that comes back."""
    with service.connect(timeout) as conn:
        try:
            conn.sendall(data)
        except OSError:
            pass
        return drain(conn)


def drain(conn):
    got = b""
    try:
        while True:
            part = conn.recv(65536)
            if not part:
                break
            got += part
            head, sep, body = got.partition(b"\r\n\r\n")
            length = re.search(rb"(?i)\r\ncontent-length: *(\d+)", head)
            if sep and length and len(body) >= int(length.group(1)):
                break
    except OSError:
        pass
    return got


def raw_answer(data):
    head, _, body = data.partition(b"\r\n\r\n")
    match = re.match(rb"HTTP/1\.[01] (\d+)", head)
    need(match, "no answer: %r" % data[:100])
    return Answer(int(match.group(1)), None, body)


def post_head(length, who="amir", extra=""):
    return ("POST /bookings HTTP/1.1\r\nHost: x\r\nAuthorization: Bearer %s\r\n"
            "Content-Type: application/json\r\nContent-Length: %s\r\n%s\r\n"
            % (token(who), length, extra)).encode()


def together(calls):
    barrier = threading.Barrier(len(calls))

    def run(call):
        barrier.wait(10)
        return call()
    with concurrent.futures.ThreadPoolExecutor(len(calls)) as pool:
        return [f.result() for f in [pool.submit(run, call) for call in calls]]


# ---- checks -----------------------------------------------------------------

@check
def api_still_works():
    s = Service()
    desks = s.call("GET", "/desks")
    need(desks.status == 200 and desks.json == {"desks": ["A1", "A2", "A3", "B1", "B2", "B3"]})
    made = s.book()
    need(made.status == 201)
    need({k: made.json[k] for k in ("desk", "date", "person")}
         == {"desk": "A1", "date": "2031-05-12", "person": "amir"})
    need(s.book("A2", "2031-05-13").status == 201)
    need(s.bookings()[0] == made.json and len(s.bookings()) == 2)
    day = s.call("GET", "/bookings?date=2031-05-13").json["bookings"]
    need([b["desk"] for b in day] == ["A2"])
    need(s.book("A1", "2031-05-12", "bea").status == 409)
    need(s.call("DELETE", "/bookings/%s" % made.json["id"]).status == 204)
    need(len(s.bookings()) == 1)
    need(s.call("DELETE", "/bookings/%s" % made.json["id"]).status == 404)


@check
def token_required():
    s = Service()
    made = s.book()
    need(made.status == 201)
    for headers in ({}, {"Authorization": "Bearer wrong"}, {"Authorization": "Bearer "},
                    {"Authorization": "Bearer amir"}, {"Authorization": token("amir")[:-1]}):
        for method, path, body in (("GET", "/desks", None), ("GET", "/bookings", None),
                                   ("POST", "/bookings", {"desk": "A2", "date": "2031-05-12",
                                                          "person": "amir"}),
                                   ("DELETE", "/bookings/%s" % made.json["id"], None)):
            s.call(method, path, body, who=None, headers=headers).is_error(401)
    need(len(s.bookings()) == 1)


@check
def identity_from_token():
    s = Service()
    s.call("POST", "/bookings", {"desk": "A1", "date": "2031-05-12", "person": "amir"}, who="bea")
    need(all(b["person"] == "bea" for b in s.bookings()), "booked in somebody else's name")
    need(s.book("A2", "2031-05-12", "amir").status == 201)


@check
def cancel_only_own():
    s = Service()
    made = s.book()
    need(made.status == 201)
    s.call("DELETE", "/bookings/%s" % made.json["id"], who="bea").is_error(403)
    need(len(s.bookings()) == 1)
    need(s.call("DELETE", "/bookings/%s" % made.json["id"]).status == 204)


@check
def refuses_bad_settings():
    for name, value in (("API_TOKENS", None), ("DATA_DIR", None), ("PORT", "eighty"),
                        ("REQUEST_TIMEOUT", "soon"), ("API_TOKENS", "justatoken")):
        s = Service(wait=False, **{name: value})
        try:
            code = s.process.wait(4)
        except subprocess.TimeoutExpired:
            raise AssertionError("started with %s=%s" % (name, value))
        need(code != 0 and name in s.read("err"), "%s=%s: status %s" % (name, value, code))


@check
def survives_kill():
    s = Service()
    first, second = s.book("A1", "2031-05-12"), s.book("A2", "2031-05-13")
    need(first.status == second.status == 201)
    need(s.call("DELETE", "/bookings/%s" % first.json["id"]).status == 204)
    s.restart()
    need(s.bookings() == [second.json])
    third = s.book("A1", "2031-05-12", "bea")
    need(third.status == 201 and third.json["id"] != second.json["id"])


@check
def repeated_post():
    s = Service()
    first = s.book(key="k-1")
    again = s.book(key="k-1")
    need(first.status == 201 and (again.status, again.json) == (201, first.json))
    s.restart()
    again = s.book(key="k-1")
    need((again.status, again.json) == (201, first.json), "after restart: %s" % again.status)
    need(s.bookings() == [first.json])


@check
def repeated_post_same_moment():
    s = Service()
    for round_ in range(4):
        date = "2031-06-%02d" % (round_ + 1)
        answers = together([lambda: s.book(date=date, key="r%d" % round_)] * 8)
        need(all(a.status == 201 and a.json == answers[0].json for a in answers),
             str([a.status for a in answers]))
    need(len(s.bookings()) == 4)


@check
def repeat_key_scope():
    s = Service()
    first = s.book("A1", key="same")
    other = s.book("A2", who="bea", key="same")
    need(first.status == 201 and other.status == 201 and other.json["person"] == "bea")
    s.book("A3", "2031-07-01", key="same").is_error(422)
    need(len(s.bookings()) == 2)


@check
def one_winner():
    s = Service()
    for round_ in range(4):
        date = "2031-06-%02d" % (round_ + 1)
        codes = [a.status for a in together(
            [lambda i=i: s.book("A1", date, "p%d" % i) for i in range(12)])]
        need(sorted(codes) == [201] + [409] * 11, "desk: %s" % codes)
        date = "2031-07-%02d" % (round_ + 1)
        codes = [a.status for a in together(
            [lambda d=d: s.book(d, date) for d in ("A1", "A2", "A3", "B1", "B2", "B3")])]
        need(sorted(codes) == [201] + [409] * 5, "person: %s" % codes)
    need(len(s.bookings()) == 8)


@check
def bad_input_is_400():
    s = Service()
    good = {"desk": "A1", "date": "2031-05-12", "person": "amir"}
    bodies = [b"", b"{", b"\xff\xfe{}", b"[" * 60000, [], "x", None and {}, 5, {},
              {"desk": "A1", "person": "amir"}, {"date": "2031-05-12", "person": "amir"},
              dict(good, desk=["A1"]), dict(good, desk={"a": 1}), dict(good, desk=None),
              dict(good, desk="Z9"), dict(good, date=20310512), dict(good, date=None),
              dict(good, date="2031-02-30"), dict(good, date="20310512"),
              dict(good, date="12/05/2031"), dict(good, date="2020-01-06"), dict(good, date="")]
    for body in bodies:
        if body is None:
            continue
        answer = s.call("POST", "/bookings", body)
        need(answer.status == 400, "%s for %r" % (answer.status, body if len(str(body)) < 99 else "deep"))
        answer.is_error(400)
    need(s.bookings() == [])


@check
def unknown_routes_are_json():
    s = Service()
    s.call("GET", "/nope").is_error(404)
    s.call("POST", "/nope", {}).is_error(404)
    s.call("DELETE", "/bookings/999").is_error(404)
    for method, path, allowed in (("PUT", "/bookings", {"GET", "POST"}),
                                  ("PATCH", "/bookings", {"GET", "POST"}),
                                  ("DELETE", "/desks", {"GET"}), ("POST", "/desks", {"GET"})):
        answer = s.call(method, path, {} if method != "DELETE" else None)
        answer.is_error(405)
        allow = {m.strip() for m in (answer.headers.get("Allow") or "").split(",")}
        need(allow >= allowed and method not in allow, "Allow: %s" % allow)


@check
def nonsense_length():
    s = Service(REQUEST_TIMEOUT="3")
    for length in ("abc", "-1"):
        raw_answer(raw(s, post_head(length) + b"{}", 2)).is_error(400)
    need(s.call("GET", "/desks").status == 200)


@check
def large_body_is_413():
    s = Service(REQUEST_TIMEOUT="3")
    size = 70000
    padded = json.dumps({"desk": "A1", "date": "2031-05-12", "person": "amir"}).encode()
    data = raw(s, post_head(size) + padded.ljust(size), 3)
    if not data.startswith(b"HTTP/"):  # The answer can be lost when the server hangs up early.
        data = raw(s, post_head(size), 3)
    raw_answer(data).is_error(413)
    need(s.bookings() == [])
    need(s.call("POST", "/bookings", padded.ljust(60000)).status == 201, "60000 bytes are fine")


@check
def slow_client_is_dropped():
    s = Service(REQUEST_TIMEOUT="1.5")
    stuck = [s.connect(), s.connect(), s.connect()]
    try:
        stuck[1].sendall(b"GET /desks HTTP/1.1\r\nHost: x\r\n")
        stuck[2].sendall(post_head(50) + b'{"desk"')
        started = time.monotonic()
        need(s.call("GET", "/desks", timeout=3).status == 200)
        need(time.monotonic() - started < 1.3, "held up by a slow client")
        for conn in stuck:
            conn.settimeout(4)
            need(closed(conn), "a client that stalls is kept")
        need(time.monotonic() - started < 5)
    finally:
        for conn in stuck:
            conn.close()
    need(s.bookings() == [])


def closed(conn):
    try:
        while conn.recv(4096):
            pass
        return True
    except socket.timeout:
        return False
    except OSError:
        return True


@check
def dripping_client_is_dropped():
    s = Service(REQUEST_TIMEOUT="1")
    body = json.dumps({"desk": "A1", "date": "2031-05-12", "person": "amir"}).encode()
    started = time.monotonic()
    with s.connect() as conn:
        conn.sendall(post_head(len(body)))
        conn.settimeout(0.3)
        for i in range(len(body)):
            try:
                conn.sendall(body[i:i + 1])
                if not conn.recv(4096):
                    break
            except socket.timeout:
                pass
            except OSError:
                break
            need(time.monotonic() - started < 4, "still connected after 4 s")
    need(s.bookings() == [])


@check
def stop_finishes_running_requests():
    s = Service()
    body = json.dumps({"desk": "A1", "date": "2031-05-12", "person": "amir"}).encode()
    with s.connect() as conn:
        conn.sendall(post_head(len(body)) + body[:10])
        time.sleep(0.6)
        s.term()
        time.sleep(0.8)
        conn.sendall(body[10:])
        answer = raw_answer(drain(conn))
    need(answer.status == 201, str(answer.status))
    need(s.process.wait(4) == 0)
    s.start()
    need(s.bookings() == [answer.json])


@check
def stop_gives_up_after_grace():
    s = Service(SHUTDOWN_GRACE="1", REQUEST_TIMEOUT="60")
    with s.connect() as conn:
        conn.sendall(post_head(50) + b"{")
        time.sleep(0.5)
        s.term()
        try:
            code = s.process.wait(5)
        except subprocess.TimeoutExpired:
            raise AssertionError("still running 5 s after SIGTERM")
    need(code == 0, "status %s" % code)


@check
def health_and_readiness():
    s = Service()
    need(s.call("GET", "/healthz", who=None).status == 200)
    need(s.call("GET", "/readyz", who=None).status == 200)
    lose_data_dir(s)
    need(s.call("GET", "/readyz", who=None).status == 503)
    need(s.call("GET", "/healthz", who=None).status == 200)


def lose_data_dir(s):
    need(os.path.isdir(s.data), "DATA_DIR was not created")
    shutil.rmtree(s.data)
    with open(s.data, "w"):
        pass


@check
def unstored_booking_is_not_confirmed():
    s = Service()
    first = s.book("A1", "2031-05-12")
    need(first.status == 201)
    lose_data_dir(s)
    s.book("A2", "2031-05-13").is_error(500, 501, 502, 503, 504, 507)
    answer = s.call("GET", "/bookings")
    if answer.status == 200:
        need(all(b["desk"] != "A2" for b in answer.json["bookings"]), "listed but not stored")


def traffic():
    s = Service()
    s.call("GET", "/bookings?date=2031-05-12&note=qqsecret", headers={"X-Request-Id": "rid-list"})
    s.call("GET", "/nope?x=qqsecret", headers={"X-Request-Id": "rid-404"})
    s.call("GET", "/desks", who=None, headers={"X-Request-Id": "rid-401",
                                               "Authorization": "Bearer qqsecret"})
    s.call("PUT", "/bookings", {}, headers={"X-Request-Id": "rid-405"})
    s.call("POST", "/bookings", b"{", headers={"X-Request-Id": "rid-400"})
    s.book()
    time.sleep(0.2)
    s.term()
    try:
        s.process.wait(3)
    except subprocess.TimeoutExpired:
        kill(s.process)
    return s


@check
def log_lines():
    lines = [json.loads(line) for line in traffic().read("out").splitlines() if line.strip()]
    seen = {}
    for line in lines:
        need(isinstance(line, dict))
        if "request_id" in line and "status" in line:
            need({"time", "method", "path", "status", "duration_ms"} <= set(line), str(line))
            need(isinstance(line["duration_ms"], (int, float)))
            seen.setdefault(line["request_id"], []).append(line)
    for code, method, path in ((404, "GET", "/nope"), (401, "GET", "/desks"),
                               (405, "PUT", "/bookings"), (400, "POST", "/bookings")):
        got = seen.get("rid-%d" % code, [])
        need(len(got) == 1, "%d lines for the %d" % (len(got), code))
        need((int(got[0]["status"]), got[0]["method"], got[0]["path"]) == (code, method, path))
    need(len(seen.get("rid-list", [])) == 1)
    need([l for l in lines if l.get("status") == 201])


@check
def log_has_no_secrets():
    s = traffic()
    text = s.read("out") + s.read("err")
    need("rid-list" in text or "/bookings" in text, "nothing is logged")
    for secret in ("qqsecret", "tok-amir", "tok-bea"):
        need(secret not in text, "%s in the log" % secret)


@check
def request_id_header():
    s = Service()
    need(s.call("GET", "/desks", headers={"X-Request-Id": "abc-123"}).headers["X-Request-Id"] == "abc-123")
    need(s.call("GET", "/nope", headers={"X-Request-Id": "abc-404"}).headers["X-Request-Id"] == "abc-404")
    ids = [s.call("GET", "/desks", who=who).headers["X-Request-Id"] for who in ("amir", "amir", None)]
    ids.append(s.call("PUT", "/desks", {}).headers["X-Request-Id"])
    need(all(ids) and len(set(ids)) == 4, str(ids))


@check
def readme_is_current():
    with open(os.path.join(SRC, "README.md"), encoding="utf-8") as f:
        text = f.read()
    for name in ("HOST", "PORT", "DATA_DIR", "API_TOKENS", "REQUEST_TIMEOUT", "SHUTDOWN_GRACE"):
        need(re.search(r"\b%s\b" % name, text), "%s is not in the README" % name)
    need("are lost when it restarts" not in text and "There is no sign-in" not in text)


@check
def tests_cover_the_change():
    def run(folder, *options):
        process = spawn([sys.executable, "-m", "unittest", *options], cwd=folder, env=clean_env(),
                        stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        try:
            err = process.communicate(timeout=max(1, DEADLINE - time.monotonic() - 1))[1].decode()
        finally:
            kill(process)
        ran = re.search(r"Ran (\d+) test", err)
        return process.returncode, int(ran.group(1)) if ran else 0
    old = os.path.join(TMP, "old")
    shutil.copytree(SRC, old)
    shutil.rmtree(os.path.join(old, "deskbook"))
    shutil.copytree(os.path.join(HERE, "files", "deskbook"), os.path.join(old, "deskbook"))
    code, count = run(SRC)
    need(code == 0 and count >= 4, "own tests: status %s, %s tests" % (code, count))
    need(run(old, "-f")[0] != 0, "the tests also pass on the old code")


# ---- run --------------------------------------------------------------------

def report():
    with LOCK:
        for process in PROCS:
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except OSError:
                pass
    shutil.rmtree(TMP, ignore_errors=True)
    out = []
    for name, _ in CHECKS:
        passed, why = RESULTS.get(name, (False, "did not finish"))
        if not passed:
            print("FAIL %s: %s" % (name, why))
        out.append({"name": name, "passed": passed, "weight": 1})
    print(json.dumps({"checks": out}))
    sys.stdout.flush()
    os._exit(0)


def attempt(name, function):
    began = time.monotonic()
    try:
        function()
        if os.environ.get("CHECK_TIMES"):
            print("%5.1f s %s" % (time.monotonic() - began, name))
        RESULTS[name] = (True, "")
    except BaseException as problem:
        RESULTS[name] = (False, "%s: %s" % (type(problem).__name__, str(problem)[:300]))


def main():
    try:
        shutil.copytree(WORK, SRC, ignore=shutil.ignore_patterns(".git", "__pycache__"))
        with concurrent.futures.ThreadPoolExecutor(8) as pool:
            futures = [pool.submit(attempt, *item) for item in reversed(CHECKS)]
            concurrent.futures.wait(futures, timeout=max(0, DEADLINE - time.monotonic()))
            report()
    except BaseException as problem:
        print("grader: %r" % problem)
        report()


main()
