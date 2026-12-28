"""TOMO for assistants and terminals, from this folder alone. Python 3.9+, no packages, no network.

python3 tomo.py search "hits feel weak"     find by description
python3 tomo.py repos "3D browser"          find projects
python3 tomo.py translate "real graphics"   everyday words to professional ones, with a prompt
python3 tomo.py plan "multiplayer game"     break down a broad goal
python3 tomo.py compose "fix my login"      one method, a few helpers and checks for a piece of work
python3 tomo.py get <id>                    one full entry
python3 tomo.py related <id>                connected entries
python3 tomo.py harnesses                   list of working plans
python3 tomo.py draft my-skill              start a private skill
python3 tomo.py mcp                         run the local MCP server
"""
import argparse
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import harness  # noqa: E402
from engine import BUDGETS, Index, fit, link  # noqa: E402

base = HERE
_index = None


def index():
    global _index
    if _index is None:
        _index = Index.load(HERE / "index")
    return _index


def row(hit):
    """Search result with the field names of the first TOMO release plus the new ones."""
    r = index().resources[hit["id"]]
    out = {"term": r.get("repo") if r.get("repo") and hit.get("as_repo") else r["name"], "aliases": ", ".join(r.get("aliases") or []), "niche": r["category"], "meaning": r["summary"],
           "prompt": r.get("prompt"), "check": (r.get("checks") or [None])[0], "reference": link(r), "id": r["id"], "type": r["type"],
           "why": hit["why"][:2], "confidence": hit["confidence"], "notes": hit["limitations"][:2]}
    return {k: v for k, v in out.items() if v not in (None, [], "")}


def search(q, source="catalog", limit=3, budget="balanced"):
    """`catalog` searches everything, `repos` only projects. Best result first."""
    hits = index().search(q, limit=limit, **({"has_repo": True} if source == "repos" else {}))
    rows = [row(dict(h, as_repo=source == "repos")) for h in hits]
    return fit(rows, budget, lambda r: json.dumps(r, ensure_ascii=False))[0]


def harnesses():
    return {r["id"].split(".")[1]: {"use": r["summary"], "steps": [s["do"] for s in r["stages"]], "stop": " ".join(r["done_when"] + r["stop_when"])}
            for r in index().resources.values() if r["type"] == "harness"}


def draft(name):
    if len(name) > 64 or not re.fullmatch("[a-z0-9]+(-[a-z0-9]+)*", name):
        raise ValueError("Use lowercase letters, digits and single internal hyphens, maximum 64 characters")
    folder = base / "drafts" / name
    folder.mkdir(parents=True, exist_ok=False)
    (folder / "SKILL.md").write_text("""---
name: %s
description: Replace with the specific task and when to use this skill.
---
## Scope and exclusions
Define permitted inputs, permissions and cases to skip.
## Steps
Describe one repeatable workflow and its stop condition.
## Output
Define a concrete deliverable and quality check.
""" % name, encoding="utf8")
    (folder / "review.md").write_text("Owner and source rights\nRequired context and permissions\nPositive cases 1 and 2\nNegative case\nExpected results and actual evidence\nPrivacy review\n", encoding="utf8")
    return str(folder)


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("command", choices=["search", "repos", "translate", "plan", "compose", "get", "related", "harnesses", "draft", "mcp"])
    p.add_argument("value", nargs="?", default="")
    p.add_argument("--limit", type=int, default=3)
    p.add_argument("--budget", choices=sorted(BUDGETS), default="balanced")
    a = p.parse_args()
    if a.command == "mcp":
        from mcp import Server, serve
        return serve(Server(index(), budget=a.budget))
    if a.command in ("search", "repos"):
        out = search(a.value, "repos" if a.command == "repos" else "catalog", a.limit, a.budget)
    elif a.command == "translate":
        out = index().translate(a.value) or {"note": "TOMO knows no words for this. Use your own, and say that they are yours."}
    elif a.command == "plan":
        out = {g: [{"id": h["id"], "name": h["name"], "summary": h["summary"]} for h in hits] for g, hits in index().plan(a.value).items()}
        out = out or {"note": "TOMO has no good match for this goal. Search for its parts, or answer from your own knowledge and say so."}
    elif a.command == "compose":
        out = harness.compose(index(), a.value, budget=a.budget)
        print(out.get("instructions") or out["message"])
        return 0
    elif a.command == "get":
        out = index().resources.get(a.value)
        if not out:
            print("No entry with the id '%s'" % a.value, file=sys.stderr)
            return 1
    elif a.command == "related":
        out = [{k: r[k] for k in ("id", "type", "name", "relation", "summary")} for r in index().related(a.value)]
    elif a.command == "harnesses":
        out = harnesses()
    else:
        print(draft(a.value))
        return 0
    print(json.dumps(out, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
