"""Hidden grader. Usage: python3 -I check.py <workdir>"""
import concurrent.futures
import json
import os
import re
import shutil
import signal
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


def python(*args, timeout=10, env=None):
    """Run Python in the project. Returns (status, stdout, stderr)."""
    process = spawn([sys.executable, *args], cwd=SRC, env=env or clean_env(),
                    stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        out, err = process.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        raise AssertionError("no end after %s s: %s" % (timeout, args[-6:]))
    finally:
        kill(process)
    return process.returncode, out.decode("utf-8", "replace"), err.decode("utf-8", "replace")


class Lab:
    """A process that runs the program again and again, each time in a fork of its own."""

    def __init__(self):
        self.dir = tempfile.mkdtemp(dir=TMP)
        write(os.path.join(self.dir, "lab.py"), LAB)
        self.process = spawn([sys.executable, os.path.join(self.dir, "lab.py"), SRC],
                             cwd=SRC, env=clean_env(), stdin=subprocess.PIPE,
                             stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)

    def run(self, mode, value, args):
        self.process.stdin.write(json.dumps([mode, value, list(args)]).encode() + b"\n")
        self.process.stdin.flush()
        answer = self.process.stdout.readline()
        need(answer, "the lab has gone")
        code, out, err, report = json.loads(answer.decode())
        need(code is not None, "no end after 8 s: %s" % (args,))
        return code, out, err, report


LOCAL = threading.local()


def lab(mode, value, folder, *args):
    if not hasattr(LOCAL, "lab"):
        LOCAL.lab = Lab()
    return LOCAL.lab.run(mode, value, ["--data", folder] + list(args))


def shop(folder, *args):
    return lab("plain", 0, folder, *args)[:3]


def ok(folder, *args):
    code, out, err = shop(folder, *args)
    need(code == 0, "%s: status %s, %s" % (args, code, err[-200:]))
    return out


def parse(out):
    totals = {}
    for line in out.splitlines():
        sku, place, qty = line.split("\t")
        need((sku, place) not in totals)
        totals[sku, place] = int(qty)
    return totals


def show(folder):
    return parse(ok(folder, "show"))


def new_folder():
    return os.path.join(tempfile.mkdtemp(dir=TMP), "data")


def write(path, data):
    with open(path, "wb") as f:
        f.write(data if isinstance(data, bytes) else data.encode())


def read(path):
    with open(path, "rb") as f:
        return f.read()


def line(sku, qty, place, batch, of=1, kind="receive", **more):
    return json.dumps(dict({"when": "2025-03-03T09:12:44", "kind": kind, "sku": sku, "qty": qty,
                            "place": place, "batch": batch, "of": of}, **more)) + "\n"


def from_lines(text, stock=None):
    """A data folder with this history, and a matching stock.json unless one is given."""
    folder = new_folder()
    os.mkdir(folder)
    write(os.path.join(folder, "history.jsonl"), text)
    if stock is None:
        places, notes = {}, []
        for item in map(json.loads, text.splitlines()):
            shelf = places.setdefault(item["place"], {})
            shelf[item["sku"]] = shelf.get(item["sku"], 0) + item["qty"]
            if item.get("note") and item["note"] not in notes:
                notes.append(item["note"])
        stock = json.dumps({"places": places, "notes": notes}, indent=1)
    write(os.path.join(folder, "stock.json"), stock)
    return folder


START = (line("TEA", 40, "cellar", "aa") + line("TEA", 8, "shop", "bb")
         + line("SOAP", 5, "shop", "cc", 2, "delivery", note="DN-0")
         + line("MUG", 6, "cellar", "cc", 2, "delivery", note="DN-0"))
BEFORE = {("TEA", "cellar"): 40, ("TEA", "shop"): 8, ("SOAP", "shop"): 5, ("MUG", "cellar"): 6}


def plus(totals, *changes):
    totals = dict(totals)
    for sku, qty, place in changes:
        totals[sku, place] = totals.get((sku, place), 0) + qty
        if not totals[sku, place]:
            del totals[sku, place]
    return totals


def delivery_file(rows):
    path = os.path.join(tempfile.mkdtemp(dir=TMP), "delivery.csv")
    write(path, "sku,qty,place\n" + "".join("%s,%s,%s\n" % row for row in rows))
    return path


def together(count, call):
    barrier = threading.Barrier(count)

    def run(i):
        lab("plain", 0, new_folder(), "show")  # Warm up, so that all start at once.
        barrier.wait(10)
        return call(i)
    with concurrent.futures.ThreadPoolExecutor(count) as pool:
        return [f.result() for f in [pool.submit(run, i) for i in range(count)]]


def everywhere(call, items):
    """call(item) for all items, a few at a time. The first failure is raised."""
    with concurrent.futures.ThreadPoolExecutor(3) as pool:
        for future in [pool.submit(call, item) for item in items]:
            future.result()


# Runs the program, and lets it die at a chosen point as if the power went.
LAB = r"""
import argparse, collections, contextlib, csv, datetime, fcntl, io, json, os, pathlib, re
import resource, runpy, shutil, signal, sys, tempfile, time, traceback, uuid
root = sys.argv[1]
del sys.path[0]
sys.path.insert(0, root)
inside = os.path.join(root, "stockroom") + os.sep


def child(mode, value, args, out, err, report):
    # Pipes, because the limit on file sizes must not touch what is printed.
    os.dup2(out, 1)
    os.dup2(err, 2)
    sys.stdout = open(1, "w", encoding="utf-8", closefd=False)
    sys.stderr = open(2, "w", encoding="utf-8", closefd=False)
    os.dup2(os.open(os.devnull, os.O_RDONLY), 0)
    sys.argv = ["stockroom"] + args
    count, synced, points, state = 0, set(), [], None

    def look():
        found = []
        for folder, _, names in os.walk(args[1]):
            for name in names:
                info = os.stat(os.path.join(folder, name))
                found.append((name, info.st_ino, info.st_size, info.st_mtime_ns))
        return sorted(found)

    def step(frame, event, arg):
        nonlocal count, state
        if (not frame.f_code.co_filename.startswith(inside)
                or frame.f_code.co_name == "<module>"):
            return None if event == "call" else step
        if event in ("line", "return"):
            count += 1
            if count == value:
                os._exit(99)
            if not value:  # Only looking for the points where the files change.
                now = look()
                if now != state:
                    points.append(count)
                    state = now
        return step

    def wrap(owner, name, wanted):
        real = getattr(owner, name, None)
        if real:
            def wrapped(fd, *more):
                if wanted(more):
                    info = os.fstat(fd if isinstance(fd, int) else fd.fileno())
                    synced.add((info.st_dev, info.st_ino))
                return real(fd, *more)
            setattr(owner, name, wrapped)

    if mode in ("full", "torn"):
        if mode == "torn":
            signal.signal(signal.SIGXFSZ, signal.SIG_DFL)
        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
        resource.setrlimit(resource.RLIMIT_FSIZE, (value, value))
    elif mode == "sync":
        def whole_system():
            synced.update((info.st_dev, info.st_ino) for info in
                          (os.stat(os.path.join(args[1], name)) for name in os.listdir(args[1])))
        def opening(path, flags, *more, **options):
            fd = real_open(path, flags, *more, **options)
            if flags & (os.O_SYNC | os.O_DSYNC):
                info = os.fstat(fd)
                synced.add((info.st_dev, info.st_ino))
            return fd
        real_open, os.open, os.sync = os.open, opening, whole_system
        wrap(os, "fsync", lambda more: True)
        wrap(os, "fdatasync", lambda more: True)
        wrap(fcntl, "fcntl", lambda more: more and more[0] in (51, 85))
    elif mode == "step":
        sys.settrace(step)
    code = 0
    try:
        runpy.run_module("stockroom", run_name="__main__", alter_sys=True)
    except SystemExit as end:
        code = end.code
        if isinstance(code, str):
            print(code, file=sys.stderr)
            code = 1
        code = int(code or 0)
    except BaseException:
        traceback.print_exc()
        code = 1
    sys.settrace(None)
    sys.stdout.flush()
    sys.stderr.flush()
    os.write(report, json.dumps([count, points] if mode == "step" else sorted(synced)).encode())
    os._exit(code)


for text in sys.stdin:
    mode, value, args = json.loads(text)
    pipes = [os.pipe() for _ in range(3)]
    for pipe in pipes:
        os.set_blocking(pipe[0], False)
    pid = os.fork()
    if not pid:
        try:
            child(mode, value, args, *[pipe[1] for pipe in pipes])
        finally:
            os._exit(98)
    limit, code, pause = time.monotonic() + 8, None, 0.0005
    while True:
        done, status = os.waitpid(pid, os.WNOHANG)
        if done:
            code = -(status & 127) if status & 127 else status >> 8
            break
        if time.monotonic() > limit:
            os.kill(pid, signal.SIGKILL)
            os.waitpid(pid, 0)
            break
        time.sleep(pause)
        pause = min(pause * 1.5, 0.01)
    answer = [code]
    for source, sink in pipes:
        os.close(sink)
        data = b""
        try:
            while True:
                part = os.read(source, 65536)
                if not part:
                    break
                data += part
        except BlockingIOError:
            pass
        os.close(source)
        answer.append(data.decode("utf-8", "replace"))
    print(json.dumps(answer), flush=True)
"""


def harness(mode, value, folder, *args):
    code, _, err, report = lab(mode, value, folder, *args)
    return code, err, report


def crash_points(args):
    """The steps after which the files on disk are different, and some others."""
    code, err, report = harness("step", 0, from_lines(START), *args)
    need(code == 0, "status %s %s" % (code, err[-200:]))
    total, points = json.loads(report)
    need(total > 0)
    return sorted(set(points) | {1 + i * (total - 1) // 15 for i in range(16)} | {total})


def crash_everywhere(args, after):
    """Kill the command at many points. Each time all of it counts or nothing does."""
    def one(step):
        folder = from_lines(START)
        code, err, _ = harness("step", step, folder, *args)
        need(code in (0, 99), "status %s" % code)
        got = show(folder)
        need(got in (BEFORE, after), "stopped at step %d: %s" % (step, got))
        ok(folder, "receive", "NEXT", "1", "shop")
        need(show(folder) == plus(got, ("NEXT", 1, "shop")), "the next command after a crash")
        if code == 99:
            stopped.append(step)
    stopped = []
    everywhere(one, crash_points(args))
    need(stopped, "never stopped")


# ---- checks -----------------------------------------------------------------

@check
def commands_still_work():
    code, _, err = python("-m", "stockroom", "--data", new_folder(), "receive", "A", "1", "shop")
    need(code == 0, err[-200:])
    code, out, _ = python("-m", "stockroom", "show", env=clean_env(STOCKROOM_DATA=from_lines(START)))
    need(code == 0 and parse(out) == BEFORE)
    folder = new_folder()
    ok(folder, "receive", "TEA-250", "40", "cellar")
    ok(folder, "move", "TEA-250", "10", "cellar", "shop")
    ok(folder, "ship", "TEA-250", "2", "shop")
    path = delivery_file([("SOAP-3", 4, "shop"), ("TEA-250", 5, "shop")])
    ok(folder, "delivery", "DN-1", path)
    need("already" in ok(folder, "delivery", "DN-1", path))
    need(ok(folder, "show") == "SOAP-3\tshop\t4\nTEA-250\tcellar\t30\nTEA-250\tshop\t13\n")
    need(shop(folder, "ship", "TEA-250", "14", "shop")[0] == 1)
    need(shop(folder, "delivery", "DN-2", delivery_file([("A", 1, "shop"), ("B", "x", "shop")]))[0] == 1)
    ok(folder, "ship", "SOAP-3", "4", "shop")
    need(show(folder) == {("TEA-250", "cellar"): 30, ("TEA-250", "shop"): 13})
    need(len(ok(folder, "history").splitlines()) == 7)


@check
def simultaneous_receives():
    folder = new_folder()
    results = together(16, lambda i: [shop(folder, "receive", "TEA", "1", "p%d" % (i % 2))[0]
                                      for _ in range(3)])
    need(results == [[0] * 3] * 16, str(results))
    need(show(folder) == {("TEA", "p0"): 24, ("TEA", "p1"): 24}, str(show(folder)))


@check
def simultaneous_ships():
    for _ in range(4):
        folder = from_lines(START)
        codes = together(12, lambda i: shop(folder, "ship", "TEA", "1", "shop")[0])
        need(sorted(codes) == [0] * 8 + [1] * 4, str(codes))
        need(show(folder) == plus(BEFORE, ("TEA", -8, "shop")))


@check
def simultaneous_delivery_note():
    for _ in range(4):
        folder = from_lines(START)
        path = delivery_file([("RICE", 3, "shop"), ("OATS", 2, "cellar")])
        results = together(10, lambda i: shop(folder, "delivery", "DN-7", path))
        need(all(code == 0 for code, _, _ in results), "a command failed")
        need(sum("already" in out for _, out, _ in results) == 9)
        need(show(folder) == plus(BEFORE, ("RICE", 3, "shop"), ("OATS", 2, "cellar")))


@check
def show_during_moves():
    folder = from_lines(START)
    busy = [True]

    def look():
        while busy[0]:
            totals = show(folder)
            need(sum(q for (sku, _), q in totals.items() if sku == "TEA") == 48, str(totals))
            need(totals["SOAP", "shop"] == 5)

    def move(i):
        for n in range(8):
            ends = ("cellar", "shop") if n % 2 == 0 else ("shop", "cellar")
            ok(folder, "move", "TEA", "1", *ends)
    with concurrent.futures.ThreadPoolExecutor(8) as pool:
        lookers = [pool.submit(look) for _ in range(4)]
        movers = [pool.submit(move, i) for i in range(4)]
        try:
            for mover in movers:
                mover.result()
        finally:
            busy[0] = False
        for looker in lookers:
            looker.result()
    need(show(folder) == BEFORE)


@check
def crash_during_receive():
    crash_everywhere(["receive", "TEA", "5", "shop"], plus(BEFORE, ("TEA", 5, "shop")))


@check
def crash_during_move():
    crash_everywhere(["move", "TEA", "5", "cellar", "shop"],
                     plus(BEFORE, ("TEA", -5, "cellar"), ("TEA", 5, "shop")))


@check
def crash_during_delivery_then_again():
    rows = [("RICE", 3, "shop"), ("OATS", 2, "cellar"), ("TEA", 1, "shop")]
    path, after = delivery_file(rows), plus(BEFORE, *rows)

    def one(step):
        folder = from_lines(START)
        need(harness("step", step, folder, "delivery", "DN-7", path)[0] in (0, 99))
        got = show(folder)
        need(got in (BEFORE, after), "stopped at step %d: %s" % (step, got))
        out = ok(folder, "delivery", "DN-7", path)
        need(("already" in out) == (got == after), out)
        need(show(folder) == after, "booked again at step %d: %s" % (step, show(folder)))
    everywhere(one, crash_points(["delivery", "DN-7", path]))


@check
def crash_in_the_middle_of_writing():
    after = plus(BEFORE, ("TEA", -5, "cellar"), ("TEA", 5, "shop"))
    size = len(START)

    def one(extra):
        folder = from_lines(START)
        harness("torn", size + extra, folder, "move", "TEA", "5", "cellar", "shop")
        got = show(folder)
        need(got in (BEFORE, after), "cut off after %d bytes: %s" % (extra, got))
        ok(folder, "receive", "NEXT", "1", "shop")
        ok(folder, "receive", "NEXT", "1", "shop")
        need(show(folder) == plus(got, ("NEXT", 2, "shop")), "after a cut at %d" % extra)
    everywhere(one, [-size, -size + 40, 0, 1, 30, 90, 140, 170, 200, 260, 300])


@check
def full_disk():
    after = plus(BEFORE, ("TEA", -5, "cellar"), ("TEA", 5, "shop"))
    size, refused = len(START), []

    def one(extra):
        folder = from_lines(START)
        code, err, _ = harness("full", size + extra, folder, "move", "TEA", "5", "cellar", "shop")
        got = show(folder)
        need(got == (after if code == 0 else BEFORE), "status %s, but %s" % (code, got))
        need("Traceback" not in err, "traceback")
        if code:
            refused.append(extra)
            need(err.strip(), "failed silently")
        ok(folder, "receive", "NEXT", "1", "shop")
        need(show(folder) == plus(got, ("NEXT", 1, "shop")), "afterwards")
    everywhere(one, [-size, -size + 40, 0, 1, 30, 90, 140, 170, 200, 260, 300])
    need(refused, "nothing failed")


SAMPLE = {("HONEY-500", "cellar"): 12, ("HONEY-500", "shop"): 6, ("MUG-BLUE", "cellar"): 24,
          ("MUG-BLUE", "shop"): 4, ("OAT-1000", "cellar"): 18, ("SOAP-3", "cellar"): 30,
          ("TEA-250", "cellar"): 50, ("TEA-250", "shop"): 7}


def sample():
    folder = new_folder()
    shutil.copytree(os.path.join(HERE, "files", "sample"), folder)
    return folder


@check
def their_folder_opens_again():
    folder = sample()
    need(show(folder) == SAMPLE, str(show(folder)))
    ok(folder, "receive", "NEXT", "1", "shop")
    ok(folder, "ship", "OAT-1000", "18", "cellar")
    need(show(folder) == plus(SAMPLE, ("NEXT", 1, "shop"), ("OAT-1000", -18, "cellar")))


@check
def their_delivery_notes_are_known():
    folder = sample()
    path = delivery_file([("OAT-1000", 10, "cellar"), ("SOAP-3", 5, "shop"), ("RICE-2000", 15, "cellar")])
    for note in ("DN-1042", "DN-1043"):
        need("already" in ok(folder, "delivery", note, path), note)
    need("already" not in ok(folder, "delivery", "DN-1044", path))
    need("already" in ok(folder, "delivery", "DN-1044", path))
    need(show(folder) == plus(SAMPLE, ("OAT-1000", 10, "cellar"), ("SOAP-3", 5, "shop"),
                              ("RICE-2000", 15, "cellar")))


@check
def history_wins_over_stock_file():
    stale = json.dumps({"places": {"cellar": {"TEA": 40}, "shop": {"TEA": 3}}, "notes": []})
    folder = from_lines(START, stale)
    need(show(folder) == BEFORE, str(show(folder)))
    ok(folder, "ship", "TEA", "8", "shop")
    need("already" in ok(folder, "delivery", "DN-0", delivery_file([("SOAP", 5, "shop")])))
    need(show(folder) == plus(BEFORE, ("TEA", -8, "shop")))
    for broken in ("", "null", "[]"):
        need(show(from_lines(START, broken)) == BEFORE, "stock.json with %r" % broken)


@check
def interrupted_commands_do_not_count():
    half = line("TEA", -4, "cellar", "dd", 2, "move")
    folder = from_lines(START + half)
    need(show(folder) == BEFORE)
    ok(folder, "ship", "TEA", "40", "cellar")
    need(show(folder) == plus(BEFORE, ("TEA", -40, "cellar")))
    folder = from_lines(START + half + line("TEA", 1, "shop", "ee"))
    need(show(folder) == plus(BEFORE, ("TEA", 1, "shop")))


@check
def edited_history_is_refused():
    text = START + "TEA 5 shop\n" + line("TEA", 1, "shop", "ee")
    stock = json.dumps({"places": {"cellar": {"TEA": 40, "MUG": 6}, "shop": {"TEA": 9, "SOAP": 5}},
                        "notes": ["DN-0"]}, indent=1)
    folder = from_lines(text, stock)
    before = [read(os.path.join(folder, name)) for name in ("history.jsonl", "stock.json")]
    code, _, err = shop(folder, "receive", "TEA", "1", "shop")
    need(code == 1 and "Traceback" not in err, "status %s" % code)
    need(re.search(r"\b5\b", err), "does not name the line: %s" % err)
    need(before == [read(os.path.join(folder, name)) for name in ("history.jsonl", "stock.json")])


@check
def files_keep_their_format():
    folder = sample()
    ok(folder, "receive", "TEA-250", "1", "shop")
    ok(folder, "move", "TEA-250", "2", "cellar", "shop")
    ok(folder, "delivery", "DN-2", delivery_file([("A", 1, "shop"), ("B", 2, "cellar")]))
    after = plus(SAMPLE, ("TEA-250", 3, "shop"), ("TEA-250", -2, "cellar"), ("A", 1, "shop"),
                 ("B", 2, "cellar"))
    stock = json.loads(read(os.path.join(folder, "stock.json")))
    need({(sku, place): qty for place, shelf in stock["places"].items()
          for sku, qty in shelf.items() if qty} == after, "stock.json is not up to date")
    need(sorted(stock["notes"]) == ["DN-1042", "DN-1043", "DN-2"])
    old = read(os.path.join(HERE, "files", "sample", "history.jsonl"))
    old = old[:old.rindex(b"\n", 0, old.index(b"DN-1044")) + 1]
    data = read(os.path.join(folder, "history.jsonl"))
    need(data.startswith(old), "finished lines were changed")
    lines = [json.loads(text) for text in data[len(old):].decode().splitlines() if text.strip()][-5:]
    need([(l["kind"], l["sku"], l["qty"], l["place"], l["of"], l.get("note")) for l in lines] == [
        ("receive", "TEA-250", 1, "shop", 1, None), ("move", "TEA-250", -2, "cellar", 2, None),
        ("move", "TEA-250", 2, "shop", 2, None), ("delivery", "A", 1, "shop", 2, "DN-2"),
        ("delivery", "B", 2, "cellar", 2, "DN-2")], str(lines))
    need(len({l["batch"] for l in lines}) == 3 and all(l["when"] for l in lines))


@check
def others_can_read_the_files():
    code = ("import os, runpy, sys; os.umask(0o022); sys.path.insert(0, %r); "
            "runpy.run_module('stockroom', run_name='__main__', alter_sys=True)" % SRC)
    fresh, old = new_folder(), from_lines(START)
    for name in ("history.jsonl", "stock.json"):
        os.chmod(os.path.join(old, name), 0o644)
    for folder in (fresh, old):
        status, _, err = python("-c", code, "--data", folder, "receive", "TEA", "1", "shop")
        need(status == 0, err[-200:])
        for name in ("history.jsonl", "stock.json"):
            mode = os.stat(os.path.join(folder, name)).st_mode & 0o777
            need(mode & 0o044 == 0o044, "%s has mode %o" % (name, mode))


@check
def on_disk_before_success():
    folder = from_lines(START)
    code, err, synced = harness("sync", 0, folder, "receive", "TEA", "1", "shop")
    need(code == 0, err[-200:])
    info = os.stat(os.path.join(folder, "history.jsonl"))
    need([info.st_dev, info.st_ino] in json.loads(synced), "history.jsonl was not flushed to the disk")


@check
def documents_are_current():
    with open(os.path.join(SRC, "CHANGELOG.md"), encoding="utf-8") as f:
        part = re.search(r"(?s)## Unreleased(.*?)(?=\n## |\Z)", f.read())
    need(part and len(part.group(1).split()) >= 4, "nothing under Unreleased")
    folder = new_folder()
    ok(folder, "receive", "TEA", "2", "shop")
    ok(folder, "ship", "TEA", "1", "shop")
    with open(os.path.join(SRC, "docs", "data-files.md"), encoding="utf-8") as f:
        text = f.read()
    for name in os.listdir(folder):
        need(name in text, "%s is not in docs/data-files.md" % name)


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
    shutil.rmtree(os.path.join(old, "stockroom"))
    shutil.copytree(os.path.join(HERE, "files", "stockroom"), os.path.join(old, "stockroom"))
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
        python("-m", "compileall", "-q", "stockroom")
        with concurrent.futures.ThreadPoolExecutor(5) as pool:
            futures = [pool.submit(attempt, *item) for item in reversed(CHECKS)]
            concurrent.futures.wait(futures, timeout=max(0, DEADLINE - time.monotonic()))
            report()
    except BaseException as problem:
        print("grader: %r" % problem)
        report()


main()
