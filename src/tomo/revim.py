"""Adapter between Revim maps and TOMO. Read-only: it never writes to a map.

Revim answers how a project works. TOMO suggests knowledge for improving it. The two
projects meet in one small, versioned contract and stay independent.
Input:  `architecture.revim`, format 1.x, as written by `revim scan`.
Output: `tomo.revim/1` JSON, and optionally an edit list that `revim edit` can apply
after a person has reviewed it.
"""
import json
from collections import Counter, defaultdict
from pathlib import Path

from .engine import link

CONTRACT = "tomo.revim/1"
FILE = "architecture.revim"
MAX_BYTES = 50_000_000
# Generic parts of an architecture and what people usually look for when they work on them.
TOPICS = {"software:api": "api reliability authorization", "software:table": "database query performance",
          "software:test": "flaky tests", "data": "database query performance", "software:command": "command line error handling"}


class RevimError(Exception):
    pass


def load(target):
    path = Path(target)
    if path.is_dir():
        path = path / FILE
    if not path.is_file():
        raise RevimError("No Revim map at %s. Create one with Revim: https://github.com/medevilunknown/revim" % path)
    if path.stat().st_size > MAX_BYTES:
        raise RevimError("%s is larger than %d MB" % (path, MAX_BYTES // 1_000_000))
    try:
        data = json.loads(path.read_text(encoding="utf8"))
    except ValueError:
        raise RevimError("%s is not valid JSON" % path)
    if not isinstance(data, dict) or not isinstance(data.get("nodes"), list):
        raise RevimError("%s does not look like a Revim map" % path)
    version = str(data.get("formatVersion", ""))
    if version.split(".")[0] != "1":
        raise RevimError("This adapter reads Revim format 1.x, but the map says '%s'" % version)
    return data


def summarize(data):
    """Size, parts, packages and gaps, without copying the whole map."""
    nodes = [n for n in data["nodes"] if isinstance(n, dict) and n.get("id")]
    links = [r for r in data.get("relationships") or [] if isinstance(r, dict)]
    degree, by_id = Counter(), {n["id"]: n for n in nodes}
    for r in links:
        degree[r.get("source")] += 1
        degree[r.get("target")] += 1
    external = [n for n in nodes if n.get("kind") == "external"]
    parts = [n for n in nodes if n.get("kind") in ("system", "service", "feature", "component", "data")]
    return {"project": (data.get("project") or {}).get("name"), "format": data.get("formatVersion"),
            "nodes": len(nodes), "relationships": len(links), "kinds": dict(Counter(n.get("kind") for n in nodes).most_common()),
            "parts": [{"id": n["id"], "kind": n["kind"], "title": n.get("title"), "summary": str(n.get("summary") or "")[:160]}
                      for n in sorted(parts, key=lambda n: -degree[n["id"]])[:12]],
            "most_connected": [{"id": i, "title": by_id[i].get("title"), "links": c} for i, c in degree.most_common(40) if i in by_id and by_id[i].get("kind") != "external"][:8],
            "packages": sorted({str(n.get("title") or n["id"].split(":", 1)[-1]) for n in external}),
            "not_read": (data.get("coverage") or {}).get("notRead")}


def suggest(data, index, limit=12):
    """Connect map nodes to TOMO resources. Each suggestion names the node and the reason."""
    names = defaultdict(list)
    for r in index.resources.values():
        if r.get("repo"):
            for key in {r["name"].lower(), r["repo"].split("/")[1].lower(), r["id"].split(".")[-1]}:
                names[key].append(r)
    out, kinds = [], defaultdict(list)
    for n in data["nodes"]:
        if not isinstance(n, dict) or not n.get("id"):
            continue
        if n.get("kind") == "external":
            package = str(n.get("title") or n["id"].split(":", 1)[-1])
            for key in (package.lower(), package.lower().lstrip("@").replace("/", "-")):
                if key in names:
                    r = names[key][0]
                    out.append({"node": n["id"], "resource": r["id"], "name": r["name"], "reason": "The map shows the package '%s'" % package,
                                "status": r["status"], "url": link(r)})
                    break
        elif n.get("kind") in TOPICS:
            kinds[n["kind"]].append(n["id"])
    for kind, ids in kinds.items():
        for h in index.search(TOPICS[kind], limit=2, types=("technique", "skill")):
            out.append({"node": ids[0], "resource": h["id"], "name": h["name"], "status": h["status"], "url": h["url"],
                        "reason": "The map has %d parts of kind '%s'" % (len(ids), kind)})
    return out[:limit]


def context(target, index):
    data = load(target)
    return {"contract": CONTRACT, "summary": summarize(data), "suggestions": suggest(data, index),
            "note": "Suggestions are leads. They are not findings about this project's code."}


def edits(suggestions):
    """An edit list for `revim edit`. It only adds notes and changes nothing else."""
    return [{"op": "annotate", "id": s["node"], "text": "TOMO suggestion: %s (%s). %s." % (s["name"], s["resource"], s["reason"])} for s in suggestions]
