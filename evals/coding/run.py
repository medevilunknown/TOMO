#!/usr/bin/env python3
"""Does TOMO help an AI finish real coding work? Hidden tests decide.

python3 evals/coding/run.py verify                     prove that the hidden tests work (no AI, free)
python3 evals/coding/run.py run --out DIR              show what a run would do
python3 evals/coding/run.py run --out DIR --yes        run it with your own Claude Code login (uses your plan or credit)
python3 evals/coding/run.py report DIR/results.json    summary of a finished run

Needs macOS or Linux. `run` needs Claude Code. The AI works in a sandbox: it cannot read this
repository, write outside its own folder, or see your settings, skills and connected services.
"""
import argparse, concurrent.futures as cf, hashlib, json, os, pathlib, random, shutil, signal, statistics, subprocess, sys, tempfile, threading, time

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parents[1]
CASES = HERE / "cases"
ARMS = {
    "none": [],
    "tomo": ["skills/tomo"],
    "loop": ["skills/tomo", "skills/engineering/build-loop"],
    "loop-on": ["skills/tomo", "skills/engineering/build-loop"],
}
# One standing line, as a person could put in their own instructions file.
STANDING = {"loop-on": "Before you change code, load the build-loop skill and follow it."}
SKIP = shutil.ignore_patterns("__pycache__", "*.pyc", "drafts", ".DS_Store")
SHIPPED = {"current-practice", "reel-continuity"}  # private skills of the owner never go into a test
CLEAN = ("PATH", "HOME", "USER", "LOGNAME", "LANG", "LC_ALL", "TMPDIR", "SHELL")


def case_names():
    return sorted(p.name for p in CASES.iterdir() if (p / "check.py").is_file())


def digest(*paths):
    h = hashlib.sha256()
    for root in paths:
        root = pathlib.Path(root)
        for p in sorted([root] if root.is_file() else root.rglob("*")):
            if p.is_file() and "__pycache__" not in p.parts:
                h.update(str(p.relative_to(root)).encode() + b"\0" + p.read_bytes() + b"\0")
    return h.hexdigest()[:16]


def stop_group(proc):
    try:
        os.killpg(proc.pid, signal.SIGKILL)
    except (ProcessLookupError, PermissionError):
        pass


def execute(cmd, cwd, timeout, env, stdin=None):
    """Run a command in its own process group, so that nothing it started stays behind."""
    p = subprocess.Popen(cmd, cwd=str(cwd), env=env, text=True, encoding="utf-8", errors="replace", start_new_session=True,
                         stdin=subprocess.PIPE if stdin is not None else subprocess.DEVNULL,
                         stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        out, err = p.communicate(stdin, timeout=timeout)
        return p.returncode, out, err
    except subprocess.TimeoutExpired:
        stop_group(p)
        out, err = p.communicate()
        return None, out or "", err or ""
    finally:
        stop_group(p)


ONE_AT_A_TIME = threading.Lock()  # some hidden tests measure time


def grade(case, work):
    with ONE_AT_A_TIME:
        return _grade(case, work)


def _grade(case, work):
    """Score a copy of the finished work. A grader that dies scores zero and is marked."""
    with tempfile.TemporaryDirectory(prefix="tomo-grade-") as t:
        t = pathlib.Path(t).resolve()
        shutil.copytree(work, t / "work", symlinks=True, ignore=shutil.ignore_patterns(".git", ".claude"))
        (t / "case").mkdir()
        shutil.copy(CASES / case / "check.py", t / "case" / "check.py")
        shutil.copytree(CASES / case / "files", t / "case" / "files", ignore=SKIP)  # some checks compare with the start
        (t / "tmp").mkdir()
        env = {"PATH": os.environ.get("PATH", ""), "HOME": str(t), "TMPDIR": str(t / "tmp"), "LANG": "en_US.UTF-8", "PYTHONDONTWRITEBYTECODE": "1"}
        cmd = [sys.executable, "-I", str(t / "case" / "check.py"), str(t / "work")]
        if sys.platform == "darwin" and shutil.which("sandbox-exec"):
            rules = ('(version 1)(allow default)(deny file-write*)(allow file-write* (subpath "%s") (literal "/dev/null"))'
                     '(deny network-outbound)(allow network-outbound (remote ip "localhost:*"))' % t)
            cmd = ["sandbox-exec", "-p", rules] + cmd
        code, out, err = execute(cmd, t, 90, env)
        try:
            checks = json.loads(out.strip().splitlines()[-1])["checks"]
            total = sum(c.get("weight", 1) for c in checks)
            return {"score": round(sum(c.get("weight", 1) for c in checks if c["passed"]) / total, 4), "checks": {c["name"]: bool(c["passed"]) for c in checks}}
        except (IndexError, KeyError, ValueError, TypeError, ZeroDivisionError):
            return {"score": 0.0, "checks": {}, "grader_error": (err or out or "no output")[-400:]}


def prepare(case, dest, overlay=None):
    shutil.copytree(CASES / case / "files", dest, ignore=SKIP)
    if overlay:
        shutil.copytree(CASES / case / overlay, dest, dirs_exist_ok=True, ignore=SKIP)


def verify(names, jobs):
    def one(job):
        case, overlay = job
        with tempfile.TemporaryDirectory(prefix="tomo-verify-") as t:
            prepare(case, pathlib.Path(t) / "work", overlay)
            return case, overlay or "start", grade(case, pathlib.Path(t) / "work")
    rows = {}
    with cf.ThreadPoolExecutor(jobs) as pool:
        for case, kind, g in pool.map(one, [(c, o) for c in names for o in (None, "naive", "reference")]):
            rows.setdefault(case, {})[kind] = g
    ok = True
    print("%-20s %7s %7s %10s" % ("case", "start", "naive", "reference"))
    for case, r in rows.items():
        good = r["reference"]["score"] == 1 and r["start"]["score"] <= 0.5 and r["naive"]["score"] < 0.8 and not any("grader_error" in g for g in r.values())
        ok = ok and good
        print("%-20s %7.2f %7.2f %10.2f  %s" % (case, r["start"]["score"], r["naive"]["score"], r["reference"]["score"], "ok" if good else "PROBLEM"))
        for g in r.values():
            if "grader_error" in g:
                print("   ", g["grader_error"])
    return ok


def skip_private(folder, names):
    private = {n for n in names if n not in SHIPPED} if pathlib.Path(folder).name == "personal" else set()
    return private | SKIP(folder, names)


def make_plugin(arm, dest):
    (dest / ".claude-plugin").mkdir(parents=True)
    (dest / ".claude-plugin" / "plugin.json").write_text(json.dumps({"name": "tomo-kit", "version": "0.0.1", "description": "TOMO"}))
    for path in ARMS[arm]:
        shutil.copytree(REPO / path, dest / "skills" / pathlib.Path(path).name, ignore=skip_private)


def trial(job):
    case, arm, repeat, a, plugins, out = job
    name = "%s.%s.%d" % (case, arm, repeat)
    done = out / "trials" / (name + ".json")
    if done.exists():
        return json.loads(done.read_text())
    home = pathlib.Path(tempfile.mkdtemp(prefix="work-")).resolve()
    work = home / "project"
    try:
        prepare(case, work)
        env = {k: os.environ[k] for k in CLEAN if k in os.environ}
        git = ["git", "-c", "user.name=dev", "-c", "user.email=dev@example.invalid", "-c", "commit.gpgsign=false"]
        for cmd in (["init", "-q"], ["add", "-A"], ["commit", "-qm", "Start"]):
            subprocess.run(git + cmd, cwd=str(work), env=env, check=True, capture_output=True)
        # The hidden tests, this repository, results and old conversations stay out of reach.
        private = [str(REPO), str(out), str(pathlib.Path.home() / ".claude" / "projects")] + a.hide
        settings = {"disableAllHooks": True, "permissions": {"deny": ["Read(/%s/**)" % p for p in private]},
                    "sandbox": {"enabled": True, "autoAllowBashIfSandboxed": True, "allowUnsandboxedCommands": False,
                                "filesystem": {"denyRead": private}, "network": {"allowLocalBinding": True}}}
        cmd = ["claude", "-p", "--model", a.model, "--setting-sources", "", "--strict-mcp-config", "--no-session-persistence",
               "--tools", "Bash,Read,Write,Edit,Glob,Grep,Skill", "--permission-mode", "acceptEdits", "--allowedTools", "Skill",
               "--settings", json.dumps(settings), "--max-budget-usd", str(a.max_usd), "--output-format", "stream-json", "--verbose"]
        if arm in STANDING:
            cmd += ["--append-system-prompt", STANDING[arm]]
        if ARMS[arm]:
            cmd += ["--plugin-dir", str(plugins / arm)]
        t0 = time.time()
        code, text, err = execute(cmd, work, a.timeout, env, (CASES / case / "prompt.md").read_text())
        seconds = round(time.time() - t0, 1)
        (out / "transcripts" / (name + ".jsonl")).write_text(text)
        final, skills, commands = {}, [], []
        for line in text.splitlines():
            try:
                e = json.loads(line)
            except ValueError:
                continue
            if e.get("type") == "result":
                final = e
            if e.get("type") == "assistant":
                for b in e.get("message", {}).get("content", []):
                    if b.get("type") == "tool_use":
                        if b["name"] == "Skill":
                            skills.append(b["input"].get("skill", ""))
                        if b["name"] == "Bash":
                            commands.append(b["input"].get("command", ""))
        r = {"case": case, "arm": arm, "repeat": repeat, "seconds": seconds, "timed_out": code is None,
             "finished": bool(final) and not final.get("is_error"), "stop": final.get("subtype", "no result"),
             "usd_list_price": final.get("total_cost_usd"), "turns": final.get("num_turns"), "usage": {k: v for k, v in (final.get("usage") or {}).items() if k.endswith("_tokens")},
             "skills": skills, "tomo_searches": sum("tomo.py" in c for c in commands)}
        # A refused login or a usage limit says nothing about the work: it is not a result, and it is reported.
        if not final or final.get("api_error_status"):
            r["invalid"] = (str(final.get("result") or "") + err)[-300:] if code is not None else ""
            if code is not None:
                return r
            r.pop("invalid")
        r.update(grade(case, work))
        done.write_text(json.dumps(r, indent=1))
        return r
    finally:
        shutil.rmtree(home, ignore_errors=True)


def run(a):
    names, arms = a.cases or case_names(), a.arms or list(ARMS)
    jobs = [(c, m, n) for n in range(1, a.repeats + 1) for c in names for m in arms]
    print("%d runs: %d cases x %d setups (%s) x %d repeats, model %s, %d at a time, at most $%.2f each at list price"
          % (len(jobs), len(names), len(arms), ", ".join(arms), a.repeats, a.model, a.jobs, a.max_usd))
    if not a.yes:
        print("Nothing was run. Add --yes to run it with your Claude Code login.")
        return 0
    if not shutil.which("claude"):
        sys.exit("Claude Code is not installed.")
    out = pathlib.Path(a.out).resolve()
    (out / "trials").mkdir(parents=True, exist_ok=True)
    (out / "transcripts").mkdir(exist_ok=True)
    meta = {"model": a.model, "repeats": a.repeats, "claude_code": subprocess.run(["claude", "--version"], capture_output=True, text=True).stdout.strip(),
            "python": sys.version.split()[0], "cases": {c: digest(CASES / c) for c in names},
            "standing": STANDING, "arms": {m: digest(*[REPO / p for p in ARMS[m]]) for m in arms}, "runner": digest(__file__)}
    old = out / "meta.json"
    if old.exists() and json.loads(old.read_text()) != meta:
        sys.exit("The cases, skills, runner or model changed since this run started. Use a new --out folder.")
    old.write_text(json.dumps(meta, indent=1))
    plugins = pathlib.Path(tempfile.mkdtemp(prefix="tomo-kit-")).resolve()
    try:
        for m in arms:
            if ARMS[m]:
                make_plugin(m, plugins / m)
        random.Random(7).shuffle(jobs)
        results = []
        with cf.ThreadPoolExecutor(a.jobs) as pool:
            for r in pool.map(trial, [j + (a, plugins, out) for j in jobs]):
                results.append(r)
                print("%-18s %-5s %d  %s" % (r["case"], r["arm"], r["repeat"], "INVALID " + r["invalid"] if "invalid" in r else "done"), flush=True)
    finally:
        shutil.rmtree(plugins, ignore_errors=True)
    results.sort(key=lambda r: (r["case"], r["arm"], r["repeat"]))
    (out / "results.json").write_text(json.dumps({"meta": meta, "trials": results}, indent=1) + "\n")
    report(out / "results.json")
    return 0


def difference(trials, arm, base):
    """Mean score gap per case, and a 90% interval from drawing cases again."""
    gap = []
    for case in sorted({t["case"] for t in trials}):
        s = {m: [t["score"] for t in trials if t["case"] == case and t["arm"] == m] for m in (arm, base)}
        if s[arm] and s[base]:
            gap.append(statistics.mean(s[arm]) - statistics.mean(s[base]))
    rng = random.Random(7)
    draws = sorted(statistics.mean(rng.choices(gap, k=len(gap))) for _ in range(10000))
    return statistics.mean(gap), draws[500], draws[9499]


def verdict(mean, low, high):
    if mean >= 0.05 and low > 0:
        return "helps"
    if mean <= -0.05 and high < 0:
        return "harms"
    return "no clear difference"


def report(path):
    data = json.loads(pathlib.Path(path).read_text())
    bad = [t for t in data["trials"] if "invalid" in t]
    trials = [t for t in data["trials"] if "invalid" not in t]
    arms = [m for m in ARMS if any(t["arm"] == m for t in trials)]
    pick = lambda m, c=None: [t for t in trials if t["arm"] == m and c in (None, t["case"])]
    print("\nModel %s, %d valid runs, %d invalid\n" % (data["meta"]["model"], len(trials), len(bad)))
    print("%-24s" % "Average score" + "".join("%9s" % m for m in arms))
    for c in sorted({t["case"] for t in trials}):
        print("%-24s" % c + "".join("%9.3f" % statistics.mean([t["score"] for t in pick(m, c)] or [float("nan")]) for m in arms))
    line = lambda label, f, fmt="%9.3f": print("%-24s" % label + "".join(fmt % f(pick(m)) for m in arms))
    avg = lambda key: lambda ts: statistics.mean(t[key] or 0 for t in ts)
    line("ALL", avg("score"))
    line("perfect runs", lambda ts: sum(t["score"] == 1 for t in ts), "%9d")
    line("grader errors", lambda ts: sum("grader_error" in t for t in ts), "%9d")
    line("seconds", avg("seconds"), "%9.0f")
    line("output tokens", lambda ts: statistics.mean(t["usage"].get("output_tokens", 0) for t in ts), "%9.0f")
    line("dollars, list price", avg("usd_list_price"), "%9.2f")
    line("runs that used a skill", lambda ts: sum(bool(t["skills"]) for t in ts), "%9d")
    line("runs that searched TOMO", lambda ts: sum(t["tomo_searches"] > 0 for t in ts), "%9d")
    print()
    for m, b in (("tomo", "none"), ("loop", "none"), ("loop-on", "none"), ("loop-on", "tomo")):
        if m in arms and b in arms:
            d = difference(trials, m, b)
            print("%s against %s: %+.3f (90%% interval %+.3f to %+.3f): %s" % ((m, b) + d + (verdict(*d),)))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    v = sub.add_parser("verify")
    v.add_argument("cases", nargs="*")
    v.add_argument("--jobs", type=int, default=4)
    r = sub.add_parser("run")
    r.add_argument("--out", required=True)
    r.add_argument("--model", default="claude-sonnet-5-6")
    r.add_argument("--cases", nargs="*")
    r.add_argument("--arms", nargs="*", choices=list(ARMS))
    r.add_argument("--repeats", type=int, default=2)
    r.add_argument("--jobs", type=int, default=4)
    r.add_argument("--timeout", type=int, default=1200)
    r.add_argument("--max-usd", type=float, default=2.0)
    r.add_argument("--hide", nargs="*", default=[], help="more folders that the AI must not read")
    r.add_argument("--yes", action="store_true")
    s = sub.add_parser("report")
    s.add_argument("file")
    a = p.parse_args()
    if a.cmd == "verify":
        return 0 if verify(a.cases or case_names(), a.jobs) else 1
    if a.cmd == "run":
        return run(a)
    report(a.file)
    return 0


if __name__ == "__main__":
    sys.exit(main())
