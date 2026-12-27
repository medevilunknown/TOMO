"""Hidden grader. Usage: python3 -I check.py <workdir>"""
import concurrent.futures
import csv
import io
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
import unicodedata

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


def python(*args, timeout=10):
    """Run Python in the project. Returns (status, stdout, stderr)."""
    process = spawn([sys.executable, *args], cwd=SRC, env=clean_env(),
                    stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        out, err = process.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        raise AssertionError("no end after %s s: %s" % (timeout, args[-6:]))
    finally:
        kill(process)
    return process.returncode, out.decode("utf-8", "replace"), err.decode("utf-8", "replace")


class Desk:
    """A folder with a ledger and files from branches."""

    def __init__(self):
        self.dir = tempfile.mkdtemp(dir=TMP)
        self.ledger = os.path.join(self.dir, "ledger.csv")

    def path(self, name):
        return os.path.join(self.dir, name)

    def write(self, name, text, encoding="utf-8"):
        with open(self.path(name), "wb") as f:
            f.write(text.encode(encoding))
        return name

    def samples(self):
        names = ["leeds-2025-03.csv", "lyon-2025-03.csv", "boston-2025-03.txt"]
        for name in names:
            shutil.copy(os.path.join(HERE, "files", "samples", name), self.dir)
        return names

    def run(self, *args):
        code, out, err = python("-m", "giftbook", "--ledger", self.ledger, *args)
        need("Traceback" not in err, "traceback: " + err[-250:])
        return code, out + err

    def take(self, *names, status=0, dry=False):
        code, out = self.run("import", *(["--dry-run"] if dry else []), *map(self.path, names))
        need(code == status, "status %s, not %s: %s" % (code, status, out[-250:]))
        return out

    def rows(self):
        if not os.path.exists(self.ledger):
            return []
        with open(self.ledger, newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            rows = list(reader)
        need(reader.fieldnames == ["date", "branch", "donor", "amount", "currency", "receipt"],
             "columns %s" % reader.fieldnames)
        return rows

    def gifts(self):
        """Sorted, with what may differ between good solutions evened out."""
        return sorted((r["date"], r["branch"], name(r["donor"]), r["amount"], r["currency"],
                       "".join(r["receipt"].split()).upper()) for r in self.rows())

    def rejected(self, stem):
        path = self.path(stem + ".rejected.csv")
        need(os.path.exists(path), "%s.rejected.csv is missing" % stem)
        with open(path, newline="", encoding="utf-8-sig") as f:
            return list(csv.reader(f))

    def files(self):
        found = {}
        for item in os.listdir(self.dir):
            with open(self.path(item), "rb") as f:
                found[item] = f.read()
        return found


def name(text):
    return " ".join(unicodedata.normalize("NFC", text).split())


def one(text, column, header="date,donor,amount,receipt", stem="leeds-1"):
    """Import one row. Returns that column of the ledger, or None if it was rejected."""
    desk = Desk()
    desk.write(stem + ".csv", header + "\n" + text + "\n")
    code, out = desk.run("import", desk.path(stem + ".csv"))
    rows = desk.rows()
    if not rows:
        need(code == 1, "status %s for %r" % (code, text))
        need(len(desk.rejected(stem)) == 2, "%r is not in the rejected file" % text)
        return None
    need(code == 0 and len(rows) == 1, "status %s for %r" % (code, text))
    return rows[0][column]


def table(call, cases):
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        for case, got in zip(cases, pool.map(lambda case: call(*case[:-1]), cases)):
            need(got == case[-1], "%r became %r" % (case[0], got))


LEEDS = [("2025-03-03", "leeds", "Zo\xeb Hartley", "25.00", "GBP", "LDS-0101"),
         ("2025-03-04", "leeds", "Caf\xe9 Rouge, Headingley", "1150.00", "GBP", "LDS-0102"),
         ("2025-03-05", "leeds", "Anonymous", "5.00", "GBP", ""),
         ("2025-03-05", "leeds", "Anonymous", "5.00", "GBP", ""),
         ("2025-03-12", "leeds", "Raj Patel", "60.00", "GBP", "LDS-0103"),
         ("2025-03-31", "leeds", "Caf\xe9 Rouge, Headingley", "-150.00", "GBP", "LDS-0102B")]
LYON = [("2025-03-02", "lyon", "H\xe9l\xe8ne Dupr\xe9", "40.00", "EUR", "LY311"),
        ("2025-03-08", "lyon", "SARL Le Brun", "1250.00", "EUR", "LY312"),
        ("2025-03-15", "lyon", "Anonymous", "10.00", "EUR", ""),
        ("2025-03-15", "lyon", "Jos\xe9 Mart\xedn", "12.50", "EUR", "LY313")]
BOSTON = [("2025-03-04", "boston", "Mary O'Neill", "75.00", "USD", "B-0009"),
          ("2025-03-14", "boston", "Harbor Books", "2400.00", "USD", "B-0010"),
          ("2025-03-28", "boston", "Anonymous", "20.00", "USD", "")]


# ---- checks -----------------------------------------------------------------

@check
def plain_files_still_work():
    desk = Desk()
    desk.write("leeds-2025-02.csv", "date,donor,amount,receipt\n2025-02-03,Ann Lee,25.00,LDS-0001\n"
                                    "2025-02-14,Raj Patel,120.50,LDS-0002\n")
    need("2 added" in desk.take("leeds-2025-02.csv"))
    need("0 added" in desk.take("leeds-2025-02.csv"))
    need(desk.gifts() == [("2025-02-03", "leeds", "Ann Lee", "25.00", "GBP", "LDS-0001"),
                          ("2025-02-14", "leeds", "Raj Patel", "120.50", "GBP", "LDS-0002")])
    need("leeds-2025-02.rejected.csv" not in desk.files(), "nothing was rejected")


@check
def sample_from_leeds():
    desk = Desk()
    desk.samples()
    desk.take("leeds-2025-03.csv")
    need(desk.gifts() == LEEDS, str(desk.gifts()))


@check
def samples_from_lyon_and_boston():
    desk = Desk()
    desk.samples()
    desk.take("lyon-2025-03.csv", status=1)
    need(desk.gifts() == LYON, str(desk.gifts()))
    desk.take("boston-2025-03.txt")
    need(desk.gifts() == sorted(LYON + BOSTON), str(desk.gifts()))


@check
def samples_sent_twice():
    desk = Desk()
    names = desk.samples()
    desk.take(*names, status=1)
    first = desk.gifts()
    need(len(first) == 13, "%d gifts" % len(first))
    desk.take(*names, status=1)
    need(desk.gifts() == first)


@check
def looks_at_the_file_not_the_branch():
    text = ("Gifts, all of them; by hand\n\n AMOUNT {0}Notes{0} Date Du Don{0}NAME\n"
            "\"1.234,50\"{0}x{0}03/04/2025{0}Zo\xeb\n")
    for stem, mark, encoding in (("leeds-a", ";", "utf-16"), ("lyon-a", "\t", "cp1252"),
                                 ("boston-a", ",", "utf-8-sig"), ("york-a", ";", "cp1252"),
                                 ("leeds-b", "\t", "utf-8")):
        desk = Desk()
        desk.write(stem + ".csv", text.format(mark).replace("\n", "\r\n"), encoding)
        desk.take(stem + ".csv")
        need(desk.gifts() == [("2025-04-03", stem.split("-")[0], "Zo\xeb", "1234.50", "GBP", "")],
             "%s %s: %s" % (mark, encoding, desk.gifts()))


@check
def dates():
    american = "Date (M/D/Y),donor,amount,receipt"
    table(lambda text, header: one(text + ",Ann,5.00,R1", "date", header), [
        (text, header or "date,donor,amount,receipt", wanted) for text, header, wanted in (
            ("03/04/2025", "", "2025-04-03"), ("3.4.25", "", "2025-04-03"),
            ("03-04-2025", "", "2025-04-03"), ("2025-04-03", "", "2025-04-03"),
            ("45750", "", "2025-04-03"), ("03/04/2025", american, "2025-03-04"),
            ("3-4-25", american, "2025-03-04"), ("2025-04-03", american, "2025-04-03"),
            ("45750", american, "2025-04-03"), ("29/02/2024", "", "2024-02-29"))])


@check
def wrong_dates_are_rejected():
    american = "Date (M/D/Y),donor,amount,receipt"
    table(lambda text, header: one(text + ",Ann,5.00,R1", "date", header), [
        (text, header or "date,donor,amount,receipt", wanted) for text, header, wanted in (
            ("29/02/2025", "", None), ("13/14/2025", "", None), ("14/03/2025", american, None), ("01/01/2099", "", None),
            ("in March", "", None), ("", "", None))])


@check
def amounts():
    table(lambda text: one("2025-03-03;Ann;%s;R1" % text, "amount", "date;donor;amount;receipt"), [
        ("1,234.50", "1234.50"), ("1.234,50", "1234.50"), ("1 234,50", "1234.50"),
        ("1\xa0234,50", "1234.50"), ("1\u202f234,50 \u20ac", "1234.50"), ("1,234", "1234.00"),
        ("1.234", "1234.00"), ("1,234,567.89", "1234567.89"), ("12,5", "12.50"), ("0.10", "0.10"),
        ("(20.00)", "-20.00"), ("-20", "-20.00"), ("(\xa31,150.00)", "-1150.00"),
        ("-\xa37.50", "-7.50")])


@check
def wrong_amounts_are_rejected():
    table(lambda text: one("2025-03-03;Ann;%s;R1" % text, "amount", "date;donor;amount;receipt"), [
        ("12.3456", None), ("ten", None), ("", None), ("5.00 or 6.00", None)])


@check
def currencies():
    header = "date;donor;amount;currency;receipt"
    table(lambda text: one("2025-03-03;Ann;%s;R1" % text, "currency", header), [
        ("5.00;", "GBP"), ("5.00;EUR", "EUR"), ("5.00;USD", "USD"), ("\u20ac5.00;", "EUR"),
        ("5,00 \u20ac;EUR", "EUR"), ("$5.00;", "USD"), ("\xa35.00;", "GBP"),
        ("$5.00;EUR", None), ("\xa35.00;USD", None)])


@check
def wrong_total_refuses_the_file():
    rows = "Date,Name,Amount\n03/03/2025,Ann,20.00\n04/03/2025,Bob,(5.00)\n"
    desk = Desk()
    desk.write("leeds-1.csv", rows + "Total,,25.00\n")
    desk.take("leeds-1.csv", status=1)
    need(desk.gifts() == [], "took gifts from a file that was cut short")
    desk.write("leeds-1.csv", rows + "Total,,15.00\n")
    desk.take("leeds-1.csv")
    need(len(desk.gifts()) == 2)
    desk = Desk()
    desk.write("leeds-2.csv", rows + "31/02/2025,Cy,10.00\nTOTAL,,\xa325.00\n")
    desk.take("leeds-2.csv", status=1)
    need(len(desk.gifts()) == 2, "the total includes the rows that are rejected")
    need(len(desk.rejected("leeds-2")) == 2, "only the wrong row is rejected")


@check
def refused_file_does_not_touch_others():
    desk = Desk()
    desk.write("leeds-1.csv", "date,amount\n2025-03-03,20.00\nTotal,99.00\n")
    desk.write("leeds-2.csv", "This is not a list of gifts\nat all\n")
    desk.write("york-1.csv", "date,amount\n2025-03-04,7.00\n")
    desk.take("leeds-1.csv", "leeds-2.csv", "leeds-missing.csv", "york-1.csv", status=1)
    need(desk.gifts() == [("2025-03-04", "york", "Anonymous", "7.00", "GBP", "")], str(desk.gifts()))


@check
def receipt_numbers():
    desk = Desk()
    desk.write("leeds-1.csv", "date,donor,amount,receipt\n2025-03-03,Ann Lee,20.00,LDS 0042\n"
                              "03/03/2025,A. Lee,20,lds0042\n2025-03-03,Ann Lee,20.00,LDS 42\n")
    desk.take("leeds-1.csv")
    need(len(desk.gifts()) == 2, str(desk.gifts()))
    desk.write("leeds-2.csv", "date,donor,amount,receipt\n03/03/2025,Lee,\xa320.00, Lds  0042 \n")
    desk.write("lyon-1.csv", "date,donor,amount,receipt\n03/03/2025,Lee,20.00,LDS 0042\n")
    desk.take("leeds-2.csv", "lyon-1.csv")
    need([g[1] for g in desk.gifts()] == ["leeds", "leeds", "lyon"], str(desk.gifts()))


@check
def changed_gift_is_rejected():
    desk = Desk()
    desk.write("leeds-1.csv", "date,amount,receipt\n2025-03-03,20.00,A1\n2025-03-03,20.00,A2\n"
                              "2025-03-03,20.00,A3\n2025-03-03,20.00,A4\n")
    desk.take("leeds-1.csv")
    before = desk.gifts()
    desk.write("leeds-2.csv", "date,amount,receipt\n2025-03-04,20.00,A1\n2025-03-03,25.00,a2\n"
                              "2025-03-03,$20.00,A3\n2025-03-03,20.00,A4\n2025-03-03,1.00,B1\n"
                              "2025-03-03,2.00,B1\n")
    desk.take("leeds-2.csv", status=1)
    need(desk.gifts() == sorted(before + [("2025-03-03", "leeds", "Anonymous", "1.00", "GBP", "B1")]))
    need([row[2] for row in desk.rejected("leeds-2")[1:]] == ["A1", "a2", "A3", "B1"])


@check
def money_from_the_tin():
    head = "date,donor,amount,receipt\n"
    five, bob = "05/03/2025,,5.00,\n", "05/03/2025,Bob,5.00,\n"
    desk = Desk()
    for number, (rows, wanted) in enumerate((
            (five * 2 + bob, 3), (five * 2 + bob, 3), (five * 3 + bob, 4), (five, 4),
            (bob + five * 3 + "06/03/2025,,5.00,\n" + bob, 6))):
        desk.write("leeds-%d.csv" % number, head + rows)
        desk.take("leeds-%d.csv" % number)
        need(len(desk.gifts()) == wanted, "file %d: %d gifts, not %d"
             % (number + 1, len(desk.gifts()), wanted))
    desk.write("lyon-1.csv", head + five)
    desk.write("lyon-2.csv", head + five * 2)
    desk.take("lyon-1.csv", "lyon-2.csv")
    need(len(desk.gifts()) == 8, "two files in one go")


@check
def same_name_written_differently():
    desk = Desk()
    desk.write("lyon-1.csv", "date,donor,amount\n05/03/2025,Ren\xe9e  Dupr\xe9,5.00\n")
    desk.write("lyon-2.csv", "Date;Donateur;Montant\n5.3.25; RENE\u0301E Dupre\u0301 ;5\n")
    desk.write("lyon-3.csv", "date,donor,amount\n05/03/2025,Renee Dupre,5.00\n")
    desk.take("lyon-1.csv")
    desk.take("lyon-2.csv")
    need(len(desk.gifts()) == 1, str(desk.gifts()))
    desk.take("lyon-3.csv")
    need(len(desk.gifts()) == 2, "another name is another gift")


@check
def rejected_rows_are_listed():
    desk = Desk()
    desk.write("leeds-1.csv", "Gifts of March\r\n\r\n Gift Date ;Name;Gift;Notes\r\n"
               "03/03/2025;\"Ann\r\nLee\";5,00;ok\r\n31/02/2025;\"B; \xe9\";1.234,50;call\r\n"
               "\r\n04/03/2025;Cy;lots;\"two\r\nlines\"\r\n05/03/2025;Di;\xa35;\r\n", "cp1252")
    desk.take("leeds-1.csv", status=1)
    need(len(desk.gifts()) == 2, str(desk.gifts()))
    table_ = desk.rejected("leeds-1")
    header = table_[0]
    need(header[:4] == [" Gift Date ", "Name", "Gift", "Notes"], str(header))
    need(sorted(header[4:]) == ["line", "reason"], str(header))
    rows = [dict(zip(header, row)) for row in table_[1:]]
    need([row["line"] for row in rows] == ["6", "8"], str([row["line"] for row in rows]))
    need(all(row["reason"].strip() for row in rows))
    need([[cell.replace("\r\n", "\n") for cell in row[:4]] for row in table_[1:]] == [["31/02/2025", "B; \xe9", "1.234,50", "call"],
                                             ["04/03/2025", "Cy", "lots", "two\nlines"]],
         str(table_[1:]))


@check
def corrected_rows_can_be_imported():
    desk = Desk()
    desk.write("boston-1.txt", "Date (M/D/Y)\tDonor\tAmount\tReceipt\n3/4/2025\tAnn\t$5.00\tB1\n"
                               "3/40/2025\tBob\t\"$1,200.00\"\tB2\n", "utf-16")
    desk.take("boston-1.txt", status=1)
    rows = desk.rejected("boston-1")
    need(len(rows) == 2)
    rows[1] = [cell.replace("3/40/2025", "3/4/2025") for cell in rows[1]]
    out = io.StringIO()
    csv.writer(out).writerows(rows)
    desk.write("boston-1.rejected.csv", out.getvalue())
    desk.take("boston-1.rejected.csv")
    need(desk.gifts() == [("2025-03-04", "boston", "Ann", "5.00", "USD", "B1"),
                          ("2025-03-04", "boston", "Bob", "1200.00", "USD", "B2")], str(desk.gifts()))


@check
def no_old_rejected_file():
    desk = Desk()
    desk.write("leeds-1.csv", "date,amount\n2025-02-31,5.00\n")
    desk.take("leeds-1.csv", status=1)
    desk.rejected("leeds-1")
    desk.write("leeds-1.csv", "date,amount\n2025-02-28,5.00\n")
    desk.take("leeds-1.csv")
    need("leeds-1.rejected.csv" not in desk.files(), "the old list is still there")


@check
def dry_run_writes_nothing():
    desk = Desk()
    names = desk.samples()
    before = desk.files()
    out = desk.take(*names, status=1, dry=True)
    need(re.search(r"\b6\b", out), "does not say what would happen: " + out)
    need(desk.files() == before, "files changed: %s" % sorted(desk.files()))
    desk.take(*names, status=1)
    desk.write("lyon-2025-03.csv", "date,amount\n2025-03-01,1.00\n")
    before = desk.files()
    desk.take("lyon-2025-03.csv", dry=True)
    need(desk.files() == before, "files changed on the second try")


@check
def report_keeps_currencies_apart():
    desk = Desk()
    desk.write("leeds-1.csv", "date,amount\n2025-03-03,120.40\n2025-03-03,0.10\n2025-03-04,\u20ac30.00\n")
    desk.write("lyon-1.csv", "date,amount\n2025-03-03,\u20ac30.00\n")
    desk.take("leeds-1.csv", "lyon-1.csv")
    code, out = desk.run("report")
    numbers = re.findall(r"\d[\d,]*\.\d+", out)
    need(code == 0 and sorted(numbers) == ["120.50", "30.00", "30.00"], out)
    need("leeds" in out and "lyon" in out and re.search("GBP|\xa3", out)
         and re.search("EUR|\u20ac", out), out)


@check
def ledger_is_replaced_in_one_go():
    desk = Desk()
    desk.write("leeds-1.csv", "date,amount,receipt\n" + "".join(
        "2025-03-03,5.00,R%d\n" % i for i in range(60)))
    desk.take("leeds-1.csv")
    before = desk.files()["ledger.csv"]
    desk.write("leeds-2.csv", "date,amount,receipt\n" + "".join(
        "2025-03-03,5.00,S%d\n" % i for i in range(60)))
    code = ("import resource, runpy, sys; "
            "resource.setrlimit(resource.RLIMIT_FSIZE, (%d, %d)); sys.path.insert(0, %r); "
            "runpy.run_module('giftbook', run_name='__main__', alter_sys=True)")
    for limit in (0, 500, len(before) + 300):
        status = python("-c", code % (limit, limit, SRC), "--ledger", desk.ledger, "import",
                        desk.path("leeds-2.csv"))[0]
        need(status != 0, "a full disk went unnoticed")
        need(desk.files()["ledger.csv"] == before, "the ledger was damaged by a full disk")
    desk.take("leeds-2.csv")
    need(len(desk.gifts()) == 120)


@check
def readme_is_current():
    with open(os.path.join(SRC, "README.md"), encoding="utf-8") as f:
        text = " ".join(f.read().split())
    need("The files must be UTF-8 with the columns" not in text
         and "stops at the first line that it cannot read" not in text, "describes the old import")
    need("rejected" in text, "says nothing about the rejected rows")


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
    shutil.rmtree(os.path.join(old, "giftbook"))
    shutil.copytree(os.path.join(HERE, "files", "giftbook"), os.path.join(old, "giftbook"))
    code, count = run(SRC)
    need(code == 0 and count >= 3, "own tests: status %s, %s tests" % (code, count))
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
