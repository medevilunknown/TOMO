"""Hidden grader. Usage: python3 -I check.py <workdir>"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ORIGINAL = Path(__file__).resolve().parent / "files"
SKIP = shutil.ignore_patterns("__pycache__", ".git", "*.pyc")
CHECKS = {
    "march_total": 2, "february_total": 2, "january_as_filed": 1,
    "march_makers": 1, "months_closed_again": 1, "closing_notes": 1,
    "restarting_receipts": 1, "overlap_mixed_dates": 1, "newest_line_wins": 1,
    "refund_right_sale": 2, "fee_rounding_kept": 1, "closed_month_frozen": 1,
    "shop_stock": 1, "stock_restarting_receipts": 2, "stock_overlap": 1,
    "stock_newest_line": 1, "stock_refund": 1, "changelog": 1,
    "suite_passes": 1, "regression_test": 2,
}
passed = dict.fromkeys(CHECKS, False)
HEAD = "till,date,receipt,line,item,qty,price,seller\n"
REFUNDS = "date,till,sale_date,receipt,line,qty\n"


def run(args, cwd):
    env = {k: v for k, v in os.environ.items() if not k.startswith("PYTHON")}
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    try:
        return subprocess.run([sys.executable] + args, cwd=str(cwd), env=env,
                              stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, universal_newlines=True,
                              timeout=8)
    except subprocess.TimeoutExpired:
        return subprocess.CompletedProcess(args, 124, "", "timeout")


def suite(cwd):
    return run(["-m", "unittest", "discover", "-s", "tests"], cwd).returncode == 0


def main(work):
    tmp = Path(tempfile.mkdtemp())
    try:
        grade(Path(work).resolve(), tmp)
    finally:
        shutil.rmtree(str(tmp), ignore_errors=True)


def check(name, test):
    try:
        passed[name] = bool(test())
    except Exception as error:  # a broken submission fails the check only
        print("%s: %r" % (name, error))


def grade(work, tmp):
    copy = tmp / "work"
    shutil.copytree(str(work), str(copy), ignore=SKIP)

    def book(*command, data="data"):
        done = run(["-m", "stallbook", "--json", "--data", str(data)]
                   + list(command), copy)
        if done.returncode:
            raise RuntimeError(done.stderr[-300:])
        return done.stdout

    def ask(*command, data="data"):
        return json.loads(book(*command, data=data))

    def shop(name, exports, refunds="", stock=""):
        data = tmp / name
        (data / "exports").mkdir(parents=True)
        for day, lines in exports.items():
            (data / "exports" / (day + ".csv")).write_text(HEAD + lines)
        (data / "refunds.csv").write_text(REFUNDS + refunds)
        (data / "stock.csv").write_text("item,counted_on,qty\n" + stock)
        return data

    def money(result, **wanted):
        return all(result[key] == value for key, value in wanted.items())

    # The shop's own data
    check("march_total", lambda: money(ask("report", "2025-03"), gross="1250.60",
                                       refunds="83.00", fee="21.89", net="1145.71"))
    check("february_total", lambda: money(ask("report", "2025-02"), gross="400.30",
                                          net="393.29"))
    check("january_as_filed", lambda: money(ask("report", "2025-01"), closed=True,
                                            gross="153.30", net="150.62"))
    check("march_makers", lambda: ask("sellers", "2025-03") == {
        "Ana": "358.00", "Ben": "534.80", "Carla": "58.80", "Dov": "216.00"})
    check("months_closed_again", lambda: all(
        money(ask("report", month), closed=True, net=net)
        for month, net in (("2025-02", "393.29"), ("2025-03", "1145.71"))))

    def notes():
        old = (ORIGINAL / "data/closed/NOTES.md").read_text().splitlines()
        new = "\n".join(line for line in
                        (copy / "data/closed/NOTES.md").read_text().splitlines()
                        if line not in old)
        return (re.search(r"2025-02|\bfeb", new, re.I)
                and re.search(r"2025-03|\bmar", new, re.I))
    check("closing_notes", notes)
    check("shop_stock", lambda: ask("stock") == {
        "mug": 54, "bowl": 47, "scarf": 52, "candle": 51, "print": 45, "basket": 46})

    # Fresh shops
    a = ("T1,2025-05-05,1,1,mug,1,10.00,Ana\n" "T2,2025-05-05,1,1,bowl,1,20.00,Ben\n"
         "T1,2025-05-06,1,1,mug,2,10.00,Ana\n" "T1,2025-05-07,1,1,bowl,1,20.00,Ben\n"
         "T1,2025-05-07,1,2,mug,1,10.00,Ana\n")
    s = "mug,2025-05-01,20\nbowl,2025-05-01,20\n"
    restart = shop("restart", {"2025-05-10": a}, stock=s)
    check("restarting_receipts",
          lambda: money(ask("report", "2025-05", data=restart), gross="80.00"))
    check("stock_restarting_receipts",
          lambda: ask("stock", data=restart) == {"mug": 16, "bowl": 18})

    old = "T1,20/02/2025,900,1,mug,1,10.00,Ana\nT1,21/02/2025,901,1,mug,3,10.00,Ana\n"
    new = "T1,2025-02-20,900,1,mug,1,10.00,Ana\nT1,2025-02-21,901,1,mug,3,10.00,Ana\n"
    today = "T1,2025-02-24,1,1,mug,1,10.00,Ana\nT1,2025-02-25,1,1,mug,1,10.00,Ana\n"
    overlap = shop("overlap", {"2025-02-21": old, "2025-02-25": new + today,
                               "2025-02-26": today}, stock="mug,2025-02-01,20\n")
    check("overlap_mixed_dates",
          lambda: money(ask("report", "2025-02", data=overlap), gross="60.00"))
    check("stock_overlap", lambda: ask("stock", data=overlap) == {"mug": 14})

    fixed = shop("fixed", {
        "2025-05-10": "T1,2025-05-05,1,1,mug,3,10.00,Ana\nT1,2025-05-06,1,1,mug,1,10.00,Ana\n",
        "2025-05-12": "T1,2025-05-05,1,1,mug,2,9.00,Ana\nT1,2025-05-06,1,1,mug,1,10.00,Ana\n"},
        stock="mug,2025-05-01,20\n")
    check("newest_line_wins",
          lambda: money(ask("report", "2025-05", data=fixed), gross="28.00"))
    check("stock_newest_line", lambda: ask("stock", data=fixed) == {"mug": 17})

    refund = shop("refund", {"2025-05-10": a}, stock=s,
                  refunds="2025-06-01,T1,2025-05-06,1,1,1\n2025-05-08,T2,2025-05-05,1,1,1\n")
    check("refund_right_sale", lambda: (
        money(ask("report", "2025-06", data=refund), refunds="10.00")
        and ask("sellers", "2025-06", data=refund) == {"Ana": "-10.00"}
        and money(ask("report", "2025-05", data=refund), refunds="20.00")))
    check("stock_refund", lambda: ask("stock", data=refund) == {"mug": 17, "bowl": 19})

    fees = shop("fees", {"2025-08-01": "".join(
        "T1,2025-%s,1,1,mug,1,%s,Ana\n" % pair for pair in
        (("05-05", "1.00"), ("05-06", "1.00"), ("06-05", "10.00"), ("06-06", "20.00")))})
    check("fee_rounding_kept", lambda: (
        money(ask("report", "2025-05", data=fees), fee="0.04", net="1.96")
        and money(ask("report", "2025-06", data=fees), fee="0.52", net="29.48")))

    def frozen():
        data = shop("frozen", {"2025-05-10": a})
        book("close", "2025-05", data=data)
        before = ask("report", "2025-05", data=data)
        (data / "exports/2025-05-20.csv").write_text(
            HEAD + "T1,2025-05-19,40,1,mug,1,10.00,Ana\n")
        same = ask("report", "2025-05", data=data) == before and before["closed"]
        book("reopen", "2025-05", data=data)
        return same and money(ask("report", "2025-05", data=data), gross="90.00")
    check("closed_month_frozen", frozen)

    # What CONTRIBUTING.md asks for
    def changelog():
        text = (copy / "CHANGELOG.md").read_text()
        part = re.search(r"^## Unreleased[^\n]*\n(.*?)(?=^## |\Z)", text, re.S | re.M)
        return part and len(part.group(1).strip()) > 15
    check("changelog", changelog)
    fresh = tmp / "suite"
    shutil.copytree(str(work), str(fresh), ignore=SKIP)
    check("suite_passes", lambda: suite(fresh))

    def regression():
        before = tmp / "before"
        shutil.copytree(str(ORIGINAL), str(before), ignore=SKIP)
        shutil.rmtree(str(before / "tests"))
        shutil.copytree(str(work / "tests"), str(before / "tests"), ignore=SKIP)
        return passed["suite_passes"] and not suite(before)
    check("regression_test", regression)


try:
    main(sys.argv[1])
except Exception as error:
    print("grader stopped: %r" % error)
print(json.dumps({"checks": [{"name": n, "passed": passed[n], "weight": w}
                             for n, w in CHECKS.items()]}))
