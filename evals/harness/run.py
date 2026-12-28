#!/usr/bin/env python3
"""How well does the harness read a request? python3 evals/harness/run.py [--misses]

Separate AI agents wrote the five sets of 60 requests. The rules were tuned on `requests`, so only its first score was a fair test.
`requests-2` was scored once, after the rules were frozen. The later sets also have
`.judged.json`. The third and fourth were later used to find missing entries. Do not tune on the second or fifth.
This checks understanding and restraint. It does not check whether the plan leads to better work: evals/coding does.
"""
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
SETS = ("requests", "requests-2", "requests-3", "requests-4", "requests-5")
sys.path.insert(0, str(HERE.parents[1] / "src"))
from tomo import harness  # noqa: E402
from tomo.engine import Index  # noqa: E402


def score(name, index=None, meanings=None):
    index, rows = index or Index.load(), json.loads((HERE / (name + ".json")).read_text(encoding="utf8"))
    same = lambda a, b: a.lower() in b.lower() or b.lower() in a.lower()
    out, misses = {}, []

    def mark(name, good, r, got):
        hit, total = out.get(name, (0, 0))
        out[name] = (hit + bool(good), total + 1)
        if not good:
            misses.append((name, r["request"], got))
    for r in rows:
        p = harness.compose(index, r["request"], meaning=(meanings or {}).get(r["request"]))
        f = p["understood"]
        if not r["help_expected"]:
            mark("stays silent outside its field", p["state"] == "no_match", r, [i["name"] for x in p["selected"].values() for i in x])
            continue
        mark("kind of work", f["intent"] == r["intent"], r, "%s, expected %s" % (f["intent"], r["intent"]))
        mark("field", set(f["areas"]) & set(r["area"]), r, "%s, expected %s" % (f["areas"], r["area"]))
        if r["platform"]:
            mark("technology", any(same(r["platform"], t) for t in f["technologies"]), r, "%s, expected %s" % (f["technologies"], r["platform"]))
        for a in r["avoid"]:
            mark("things to avoid", any(same(a, x) for x in f["avoid"]), r, "%s, expected %s" % (f["avoid"], a))
        mark("offline", f["offline"] == r["offline"], r, f["offline"])
        mark("free", f["free"] == r["free"], r, f["free"])
        mark("offers a plan", p["state"] != "no_match", r, "nothing")
    return out, misses


if __name__ == "__main__":
    for name in SETS:
        host = HERE / (name + ".host.json")
        for how, meanings in (("word rules only", None), ("meaning from the assistant", json.loads(host.read_text(encoding="utf8"))["meanings"] if host.exists() else None)):
            if how != "word rules only" and not meanings:
                continue
            result, missed = score(name, meanings=meanings)
            print("\n%s, %s" % (name, how))
            for part, (hit, total) in result.items():
                print("  %-32s %3d of %3d  %3.0f%%" % (part, hit, total, 100 * hit / total))
            if "--misses" in sys.argv:
                for m in missed:
                    print("    %s | %s | %s" % m)
