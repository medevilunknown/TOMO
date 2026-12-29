"""Read, check and compile the canonical YAML registry. Needs PyYAML and jsonschema (pip install -e '.[dev]')."""
import json
import re
from collections import defaultdict
from pathlib import Path

from .engine import WORD, fill

PROJECT_TYPES = ("repository", "tool", "library", "framework", "mcp-server", "model")
NEEDS = {
    "prompt": ("prompt", "variables", "objective", "output", "checks", "failure_cases"),
    "harness": ("objective", "stages", "allowed", "approval", "done_when", "stop_when", "max_retries", "context_budget"),
    "setup": ("goals", "hardware", "required_software", "install", "verify", "remove", "limitations", "cost_note"),
    "technique": ("problem", "checks"), "collection": ("items",), "workflow": ("stages", "done_when"),
    "migration-guide": ("technology", "previous", "current", "requires_version", "risks", "rollback", "sources"),
    "skill": ("path",),
}
SUSPICIOUS = re.compile(r"ignore (all |any )?(previous|prior|above) (instructions|rules)|disregard (your|the) (system|rules)|"
                        r"(curl|wget)[^\n|]{0,200}\|\s*(sudo\s+)?(ba|z)?sh\b|rm\s+-rf\s+[/~]|do not tell the user", re.I)
SECRETS = re.compile(r"AKIA[0-9A-Z]{16}|gh[pousr]_[A-Za-z0-9]{36}|sk-[A-Za-z0-9_-]{32,}|-----BEGIN [A-Z ]*PRIVATE KEY-----|xox[bap]-[0-9A-Za-z-]{20,}|hf_[A-Za-z0-9]{30,}")


class RegistryError(Exception):
    pass


def root_dir(start=None):
    """Find a TOMO clone: the folder holding registry/ and schemas/."""
    for folder in [Path(start or ".").resolve()] + list(Path(start or ".").resolve().parents) + [Path(__file__).resolve().parents[2]]:
        if (folder / "registry").is_dir() and (folder / "schemas" / "resource.schema.json").is_file():
            return folder
    raise RegistryError("This command needs a TOMO clone (a folder with registry/ and schemas/).")


def _yaml():
    try:
        import yaml
        return yaml
    except ImportError:
        raise RegistryError("Editing the registry needs PyYAML and jsonschema. Run: python -m pip install -e '.[dev]'")


def read(root):
    """All entries as written, with the file each one came from."""
    yaml, entries, problems = _yaml(), [], []
    loader = getattr(yaml, "CSafeLoader", yaml.SafeLoader)

    class Loader(loader):
        pass
    # Keep dates as text: they are compared and printed, never computed.
    Loader.yaml_implicit_resolvers = {k: [r for r in v if r[0] != "tag:yaml.org,2002:timestamp"] for k, v in loader.yaml_implicit_resolvers.items()}
    for path in sorted((root / "registry").rglob("*.yaml")):
        rel = path.relative_to(root).as_posix()
        if rel.startswith("registry/search/"):
            continue
        try:
            rows = yaml.load(path.read_text(encoding="utf8"), Loader=Loader)
        except yaml.YAMLError as e:
            problems.append("%s: not valid YAML: %s" % (rel, str(e).replace("\n", " ")))
            continue
        if not isinstance(rows, list):
            problems.append("%s: must be a list of entries" % rel)
            continue
        entries += [(rel, r) for r in rows]
    return entries, problems


def evidence(root):
    out = {}
    for name in ("github", "huggingface"):
        path = root / "registry" / "evidence" / (name + ".json")
        out[name] = json.loads(path.read_text(encoding="utf8")) if path.is_file() else {}
    return out


def compile_entry(entry, facts):
    """Join human judgement (YAML) with machine-read facts (evidence)."""
    r = dict(entry)
    fact = facts["github"].get(r.get("repo")) if r.get("repo") else facts["huggingface"].get(r.get("hub_id")) if r.get("hub_id") else None
    if fact:
        r.setdefault("license", fact.get("license") or "unknown")
        r["verification_status"] = r.get("verification_status") or "source-verified"
        r["last_verified"] = fact["checked"]
        if fact.get("archived"):
            r["status"] = "archived"
        for k in ("language", "last_push", "release", "gated", "parameters", "task", "revision", "last_modified"):
            if fact.get(k) not in (None, "", False):
                r[k] = fact[k]
        if r.get("hub_id"):
            r.setdefault("url", "https://huggingface.co/" + ("datasets/" if r["type"] == "dataset" else "") + r["hub_id"])
    r.setdefault("license", "unknown" if r["type"] in PROJECT_TYPES + ("dataset", "asset", "research-paper", "integration") else "CC-BY-4.0")
    r.setdefault("verification_status", "unverified")
    r.setdefault("status", "active")
    return r


def compiled(root):
    entries, problems = read(root)
    if problems:
        raise RegistryError("\n".join(problems))
    facts = evidence(root)
    return sorted((compile_entry(e, facts) for _, e in entries), key=lambda r: r["id"])


def validate(root):
    """Return (errors, warnings). Every message names the file and entry to fix."""
    try:
        from jsonschema import Draft202012Validator
    except ImportError:
        raise RegistryError("Validation needs jsonschema. Run: python -m pip install -e '.[dev]'")
    entries, errors = read(root)
    warnings, facts = [], evidence(root)
    schema = Draft202012Validator(json.loads((root / "schemas" / "resource.schema.json").read_text(encoding="utf8")))
    ids, rows = {}, []
    for rel, r in entries:
        rid = r.get("id") if isinstance(r, dict) else None
        where = "%s: %s" % (rel, rid or str(r)[:50])
        bad = [("%s: %s" % ("/".join(map(str, e.absolute_path)) or "entry", e.message))[:260] for e in schema.iter_errors(r)]
        errors += ["%s: %s" % (where, b) for b in bad]
        if bad:
            if rid:
                ids.setdefault(rid, where)
            continue
        if rid in ids:
            errors.append("%s: the id is already used in %s" % (where, ids[rid]))
        ids[rid] = where
        rows.append((where, r))
    by_id = {r["id"]: r for _, r in rows}

    seen = {}
    for where, r in rows:
        for field in NEEDS.get(r["type"], ()):
            if field not in r:
                errors.append("%s: a %s needs '%s'" % (where, r["type"], field))
        for key in ("repo", "hub_id"):
            if r.get(key):
                k = (key, r["type"] == "dataset", r[key].lower())
                if k in seen:
                    errors.append("%s: %s is already listed as %s" % (where, r[key], seen[k]))
                seen[k] = r["id"]
        k = ("name", r["type"], " ".join(WORD.findall(r["name"].lower())))
        if k in seen:
            errors.append("%s: another %s has the same name: %s" % (where, r["type"], seen[k]))
        seen[k] = r["id"]
        targets = [(kind, t) for kind, ts in (r.get("relations") or {}).items() for t in ts]
        targets += [("items", t) for t in r.get("items") or []] + [("stages", t) for s in r.get("stages") or [] for t in s.get("use") or []]
        for kind, t in targets:
            if t not in ids:
                errors.append("%s: %s points to '%s', which does not exist" % (where, kind, t))
            elif t == r["id"]:
                errors.append("%s: %s points to itself" % (where, kind))
        if r.get("subcategory") == "look":
            errors += ["%s: '%s' has no 'say', so a look cannot use it" % (where, t) for t in r.get("items") or [] if t in by_id and not by_id[t].get("say")]
        if r.get("prompt"):
            _, used = fill(r["prompt"], {})
            _, short = fill(r.get("short_prompt", ""), {})
            used, known = set(used) | set(short), set(r.get("variables") or {})
            if used - known:
                errors.append("%s: undeclared prompt variables: %s" % (where, ", ".join(sorted(used - known))))
            if known - used:
                errors.append("%s: declared but unused variables: %s" % (where, ", ".join(sorted(known - used))))
        text = json.dumps(r, ensure_ascii=False)
        if SUSPICIOUS.search(text):
            errors.append("%s: contains text that tries to steer an agent or pipes a download into a shell" % where)
        if SECRETS.search(text):
            errors.append("%s: contains something that looks like a secret" % where)
        errors += _trust(where, r, facts)
        fact = facts["github"].get(r.get("repo"))
        if fact and fact.get("name") and fact["name"].lower() != r["repo"].lower():
            warnings.append("%s: moved to %s" % (where, fact["name"]))
        if r["type"] == "skill":
            errors += ["%s: %s" % (where, p) for p in check_skill(root / r["path"])]
    errors += _cycles(by_id)
    errors += _similar_prompts(rows)
    listed = {r["path"] for _, r in rows if r["type"] == "skill" and "path" in r}
    # A versioned child of skill.tomo, distributed and validated with its parent.
    child = "skills/tomo/personal/annotated-codebase"
    if "skills/tomo" in listed and child not in listed:
        errors += [child + ": " + p for p in check_skill(root / child)]
        listed.add(child)
    # Compare the exact name: on Windows the pattern also matches skills/tomo/index/skill.md.
    for path in sorted(p for p in (root / "skills").rglob("*.md") if p.name == "SKILL.md"):
        rel = path.parent.relative_to(root).as_posix()
        if rel not in listed and "/drafts/" not in rel:
            errors.append("%s: this skill has no entry in registry/skills" % rel)
    return errors, warnings


def _trust(where, r, facts):
    status, out = r.get("verification_status"), []
    checked = r.get("repo") in facts["github"] or r.get("hub_id") in facts["huggingface"]
    # A contributor cannot read upstream facts without a token, so a submission may arrive without them.
    if (r.get("repo") or r.get("hub_id")) and not checked and status != "community-submitted":
        out.append("%s: no upstream facts are recorded. Run: tomo refresh" % where)
    if status == "source-verified" and not checked and not any(s.get("quote") and s.get("checked") for s in r.get("sources") or []):
        out.append("%s: 'source-verified' needs a source with a quote and a checked date" % where)
    if status == "tested" and not (r.get("test_evidence") and r.get("last_verified")):
        out.append("%s: 'tested' needs test_evidence and last_verified" % where)
    return out


def _cycles(by_id):
    """Find loops in requires/depends_on, and requirements that conflict with each other."""
    need = {i: [t for k in ("requires", "depends_on") for t in (r.get("relations") or {}).get(k, [])] for i, r in by_id.items()}
    out, state = [], {}

    def visit(node, path):
        state[node] = 1
        for t in need.get(node, ()):
            if state.get(t) == 1:
                out.append("circular requirement: " + " -> ".join(path + [node, t]))
            elif t not in state:
                visit(t, path + [node])
        state[node] = 2
    for i in need:
        if i not in state:
            visit(i, [])
    for i in by_id:
        everything, stack = set(), [i]
        while stack:
            n = stack.pop()
            if n not in everything:
                everything.add(n)
                stack += need.get(n, [])
        for a in everything:
            for b in (by_id.get(a, {}).get("relations") or {}).get("conflicts_with", []):
                if b in everything and need[i]:
                    out.append("%s requires both %s and %s, which conflict" % (i, a, b))
    return out


def _similar_prompts(rows):
    sets, out = [], []
    for where, r in rows:
        if r["type"] == "prompt" and "prompt" in r:
            w = WORD.findall(r["prompt"].lower())
            sets.append((r["id"], {tuple(w[i:i + 3]) for i in range(len(w) - 2)}))
    for i, (a, x) in enumerate(sets):
        for b, y in sets[i + 1:]:
            if x and y and len(x & y) / len(x | y) > 0.6:
                out.append("%s and %s are nearly the same prompt" % (a, b))
    return out


def front_matter(text):
    """Read the simple `key: value` front matter that SKILL.md files use, without PyYAML."""
    m = re.match(r"---\r?\n(.*?)\r?\n---\r?\n?(.*)", text, re.S)
    if not m:
        return None, text
    fields, parent = {}, None
    for line in m.group(1).splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        key, sep, value = line.partition(":")
        if not sep:
            return None, text
        value = value.strip()
        if len(value) > 1 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        if line[0] in " \t":
            if isinstance(fields.get(parent), dict):
                fields[parent][key.strip()] = value
        else:
            parent = key.strip()
            fields[parent] = value if value else {}
    return fields, m.group(2)


def check_skill(folder):
    """Check a skill folder against the Agent Skills format plus TOMO's own rules."""
    path = Path(folder) / "SKILL.md"
    if not path.is_file():
        return ["SKILL.md is missing in %s" % folder]
    if path.stat().st_size > 60000:
        return ["SKILL.md is larger than 60 KB"]
    text = path.read_text(encoding="utf8")
    fields, body = front_matter(text)
    if fields is None:
        return ["SKILL.md needs front matter between --- lines"]
    out, name, desc = [], fields.get("name") or "", fields.get("description") or ""
    if not isinstance(name, str) or not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", name) or len(name) > 64:
        out.append("name must be lowercase letters, digits and single hyphens, up to 64 characters")
    elif name != Path(folder).resolve().name:
        out.append("name '%s' must match the folder name" % name)
    if not isinstance(desc, str) or not 30 <= len(desc) <= 1024:
        out.append("description must be 30 to 1024 characters")
    if "Replace with" in desc or "TODO" in text:
        out.append("placeholder text is still present")
    unknown = set(fields) - {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}
    if unknown:
        out.append("unknown front matter: " + ", ".join(sorted(unknown)))
    if len(body.split()) < 40:
        out.append("instructions are too short to be useful")
    if SUSPICIOUS.search(text):
        out.append("contains text that tries to steer an agent or pipes a download into a shell")
    if SECRETS.search(text):
        out.append("contains something that looks like a secret")
    for target in re.findall(r"\]\((?!https?:|#|mailto:)([^)\s]+)\)", body):
        full = (Path(folder) / target.split("#")[0])
        if not full.exists():
            out.append("links to a missing file: " + target)
    return out


def counts(rows):
    out = defaultdict(int)
    for r in rows:
        out[r["type"]] += 1
    return dict(out)
