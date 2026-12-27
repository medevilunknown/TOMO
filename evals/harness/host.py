#!/usr/bin/env python3
"""Let a real assistant fill in tomo_compose_harness, and store what it sends. Uses your Claude Code login.

python3 evals/harness/host.py requests-2 --yes

The assistant sees the requests and the tool description, nothing else: no tools, no files, no expected answers.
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
from tomo.mcp import TOOLS  # noqa: E402

MODEL = "claude-sonnet-5-6"


def ask(batch):
    spec = TOOLS["tomo_compose_harness"]["spec"]
    prompt = ("For each request below, write the arguments that you would send to this tool.\n\nTool: %s\n%s\nInput schema: %s\n\nRequests:\n%s\n\n"
              "Answer with only a JSON list, in the same order, one object of arguments for each request. Copy the request text exactly.") % (
        spec["name"], spec["description"], json.dumps(spec["inputSchema"]), json.dumps(batch, ensure_ascii=False, indent=1))
    with tempfile.TemporaryDirectory() as t:
        r = subprocess.run(["claude", "-p", "--model", MODEL, "--setting-sources", "", "--strict-mcp-config", "--no-session-persistence", "--tools", "", "--output-format", "json"],
                           input=prompt, capture_output=True, text=True, cwd=t, timeout=300)
    text = json.loads(r.stdout)["result"]
    rows = json.loads(text[text.index("["):text.rindex("]") + 1])
    if len(rows) != len(batch):
        raise SystemExit("The assistant answered %d of %d requests" % (len(rows), len(batch)))
    return {q: {k: a[k] for k in ("intent", "areas", "terms", "avoid", "technologies") if k in a} for q, a in zip(batch, rows)}


if __name__ == "__main__":
    name = sys.argv[1]
    requests = [r["request"] for r in json.loads((HERE / (name + ".json")).read_text(encoding="utf8"))]
    batches = [requests[i:i + 12] for i in range(0, len(requests), 12)]
    if "--yes" not in sys.argv:
        raise SystemExit("Would send %d requests to %s in %d calls. Add --yes to do it." % (len(requests), MODEL, len(batches)))
    out = {}
    with cf.ThreadPoolExecutor(3) as pool:
        for part in pool.map(ask, batches):
            out.update(part)
    (HERE / (name + ".host.json")).write_text(json.dumps({"model": MODEL, "meanings": out}, ensure_ascii=False, indent=1) + "\n", encoding="utf8")
    print(len(out), "requests understood by", MODEL)
