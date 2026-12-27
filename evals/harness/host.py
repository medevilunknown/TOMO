#!/usr/bin/env python3
"""Let a real assistant make both calls of tomo_compose_harness, and store what it sends. Uses your Claude Code login.

python3 evals/harness/host.py requests-3 --yes

The assistant sees the requests, the tool description and the candidates, nothing else: no tools, no files, no expected answers.
"""
import concurrent.futures as cf
import json
import pathlib
import re
import subprocess
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "src"))
from tomo import harness  # noqa: E402
from tomo.engine import Index  # noqa: E402
from tomo.mcp import CHOOSE, TOOLS  # noqa: E402

MODEL = "claude-sonnet-5-6"


def claude(prompt):
    with tempfile.TemporaryDirectory() as t:
        r = subprocess.run(["claude", "-p", "--model", MODEL, "--setting-sources", "", "--strict-mcp-config", "--no-session-persistence", "--tools", "", "--output-format", "json"],
                           input=prompt, capture_output=True, text=True, cwd=t, timeout=300)
    text = json.loads(r.stdout)["result"]
    return json.loads(text[text.index("["):text.rindex("]") + 1])


def ask(batch):
    spec = TOOLS["tomo_compose_harness"]["spec"]
    rows = claude(("For each request below, write the arguments that you would send to this tool in the first call.\n\nTool: %s\n%s\nInput schema: %s\n\nRequests:\n%s\n\n"
                   "Answer with only a JSON list, in the same order, one object of arguments for each request. Copy the request text exactly.") % (
        spec["name"], spec["description"], json.dumps(spec["inputSchema"]), json.dumps(batch, ensure_ascii=False, indent=1)))
    if len(rows) != len(batch):
        raise SystemExit("The assistant answered %d of %d requests" % (len(rows), len(batch)))
    return {q: {k: a[k] for k in ("intent", "areas", "terms", "avoid", "technologies") if k in a} for q, a in zip(batch, rows)}


def choose(batch):
    """The second call: the assistant sees each request with its candidates, and keeps some or none."""
    rows = claude("You called tomo_compose_harness for each request below. It returned these candidates and this note:\n\n%s\n\n%s\n\n"
                  "Answer with only a JSON list, in the same order, one object {\"helpers\": [ids]} for each request." % (CHOOSE, json.dumps([{"request": q, "candidates": c} for q, c in batch], ensure_ascii=False, indent=1)))
    if len(rows) != len(batch):
        raise SystemExit("The assistant answered %d of %d requests" % (len(rows), len(batch)))
    return {q: [i for i in row["helpers"] if i in {x["id"] for x in c}] for (q, c), row in zip(batch, rows)}


if __name__ == "__main__":
    name = sys.argv[1]
    path = HERE / (name + ".host.json")
    requests = [r["request"] for r in json.loads((HERE / (name + ".json")).read_text(encoding="utf8"))]
    if "--yes" not in sys.argv:
        raise SystemExit("Would send %d requests to %s in about %d calls. Add --yes to do it." % (len(requests), MODEL, len(requests) // 6))
    part = lambda rows, n: [rows[i:i + n] for i in range(0, len(rows), n)]
    with cf.ThreadPoolExecutor(3) as pool:
        meanings = json.loads(path.read_text(encoding="utf8"))["meanings"] if path.exists() else {k: v for d in pool.map(ask, part(requests, 12)) for k, v in d.items()}
        index = Index.load()
        found = [(q, harness.candidates(index, q, meanings[q])) for q in requests]
        kept = {k: v for d in pool.map(choose, part([x for x in found if x[1]], 8)) for k, v in d.items()}
    path.write_text(json.dumps({"model": MODEL, "meanings": meanings, "helpers": kept}, ensure_ascii=False, indent=1) + "\n", encoding="utf8")
    print("%d requests understood by %s. Kept %d of %d candidates" % (len(meanings), MODEL, sum(map(len, kept.values())), sum(len(c) for _, c in found)))
