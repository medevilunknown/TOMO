"""Export the relations between resources."""


def subset(index, rid=None, depth=1):
    if rid is None:
        nodes = {i for a, _, b in index.edges() for i in (a, b)}
    else:
        nodes = {rid} | {r["id"] for r in index.related(rid, depth, limit=80)}
    edges = [(a, k, b) for a, k, b in index.edges() if a in nodes and b in nodes]
    return sorted(nodes), edges


def as_json(index, rid=None, depth=1):
    nodes, edges = subset(index, rid, depth)
    return {"format": "tomo.graph/1",
            "nodes": [{k: index.resources[n][k] for k in ("id", "type", "name", "category")} for n in nodes if n in index.resources],
            "edges": [{"from": a, "relation": k, "to": b} for a, k, b in edges]}


def as_mermaid(index, rid=None, depth=1):
    nodes, edges = subset(index, rid, depth)
    key = {n: "n%d" % i for i, n in enumerate(nodes)}
    out = ["graph LR"]
    out += ['  %s["%s"]' % (key[n], index.resources[n]["name"].replace('"', "'")) for n in nodes if n in index.resources]
    out += ["  %s -->|%s| %s" % (key[a], k.replace("_", " "), key[b]) for a, k, b in edges]
    return "\n".join(out) + "\n"
