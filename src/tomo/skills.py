"""Create, check, copy and remove skills. Every change is previewed first, recorded and reversible."""
import hashlib
import json
import re
import shutil
import time
import zipfile
from pathlib import Path

from .config import home, log
from .engine import data_dir
from .registry import SECRETS, check_skill, front_matter

MARK = ".tomo.json"
IGNORE = {"__pycache__", "drafts", ".DS_Store", MARK}
SHIPPED = {"current-practice", "reel-continuity", "annotated-codebase"}


class SkillError(Exception):
    pass


def shipped_root():
    """The folder that contains skills/: a clone, or the data inside the installed package."""
    return data_dir().parents[2]


def host_folder(target, project=False):
    """Folders from the official docs of Claude Code and Codex, or any folder the user names."""
    base = Path.cwd() if project else Path.home()
    known = {"claude": base / ".claude" / "skills", "codex": base / ".agents" / "skills"}
    return known.get(target) or Path(target).expanduser().resolve()


def personal():
    """Private skills on this computer: {name: folder}."""
    folder = home() / "skills"
    return {p.parent.name: p.parent for p in sorted(folder.glob("*/SKILL.md"))} if folder.is_dir() else {}


def find(name, index):
    """Return (kind, folder, registry entry or None)."""
    mine = personal()
    if name in mine:
        return "personal", mine[name], None
    r = index.resources.get(name) or index.resources.get("skill." + name)
    if r and r.get("path"):
        folder = shipped_root() / r["path"]
        if folder.is_dir():
            return "native", folder, r
    path = Path(name).expanduser()
    if (path / "SKILL.md").is_file():
        return "local", path.resolve(), None
    raise SkillError("No skill called '%s'. See: tomo skill list" % name)


def contents(folder):
    """The files that belong to a skill, as {relative path: bytes}."""
    out = {}
    for p in sorted(Path(folder).rglob("*")):
        rel = p.relative_to(folder)
        if p.is_symlink():
            raise SkillError("Links are not copied: %s" % rel)
        if not p.is_file() or IGNORE & set(rel.parts) or rel.suffix == ".pyc":
            continue
        if rel.parts[0] == "personal" and len(rel.parts) > 1 and rel.parts[1] not in SHIPPED:
            continue
        out[rel.as_posix()] = p.read_bytes()
    return out


def digest(data):
    return hashlib.sha256(data).hexdigest()


def state(folder):
    """What TOMO knows about a copy: its marker and the files a person changed."""
    folder = Path(folder)
    if not (folder / MARK).is_file():
        return None, []
    mark = json.loads((folder / MARK).read_text(encoding="utf8"))
    have = {k: digest(v) for k, v in contents(folder).items()}
    return mark, sorted(k for k in set(have) | set(mark["files"]) if have.get(k) != mark["files"].get(k))


def install(name, index, target="claude", project=False, apply=False):
    """Copy a skill to a host. Refuses to touch a folder that TOMO did not create or that was edited."""
    kind, source, entry = find(name, index)
    problems = check_skill(source)
    if problems:
        raise SkillError("This skill does not pass the check: " + "; ".join(problems))
    dest, files = host_folder(target, project) / source.name, contents(source)
    plan = {"skill": source.name, "kind": kind, "from": str(source), "to": str(dest), "files": len(files), "bytes": sum(map(len, files.values())), "action": "copy", "applied": False}
    if dest.exists():
        mark, edited = state(dest)
        if mark is None:
            raise SkillError("%s exists and was not created by TOMO. Move or rename it first. Nothing was changed." % dest)
        if edited:
            raise SkillError("You edited this copy: %s. Save your version elsewhere, then run: tomo skill disable %s" % (", ".join(edited[:5]), source.name))
        plan["action"] = "up to date" if mark["files"] == {k: digest(v) for k, v in files.items()} else "update"
    if apply and plan["action"] != "up to date":
        fresh = dest.with_name(dest.name + ".tomo-new")
        if fresh.exists():
            shutil.rmtree(fresh)
        for rel, data in files.items():
            (fresh / rel).parent.mkdir(parents=True, exist_ok=True)
            (fresh / rel).write_bytes(data)
        (fresh / MARK).write_text(json.dumps({"installed_by": "tomo", "source": entry["id"] if entry else kind + ":" + source.name, "at": time.strftime("%Y-%m-%d"),
                                              "files": {k: digest(v) for k, v in files.items()}}, indent=1) + "\n", encoding="utf8")
        if dest.exists():
            shutil.rmtree(dest)
        fresh.rename(dest)
        plan["applied"] = True
        log("skill-" + plan["action"], skill=source.name, to=str(dest))
    return plan


def uninstall(name, target="claude", project=False, apply=False):
    """Move a copy made by TOMO to TOMO's trash folder."""
    dest = host_folder(target, project) / Path(name.replace("skill.", "", 1)).name
    if not dest.exists():
        raise SkillError("Not installed: %s" % dest)
    if state(dest)[0] is None:
        raise SkillError("%s was not created by TOMO, so TOMO will not remove it" % dest)
    return _trash(dest, "skill-disable", apply)


def remove(name, apply=False):
    """Move a personal skill to the trash folder."""
    mine = personal()
    if name not in mine:
        raise SkillError("Only personal skills can be removed. To stop using a copy, run: tomo skill disable %s" % name)
    return _trash(mine[name], "skill-remove", apply)


def _trash(folder, action, apply):
    bin_ = home() / "trash" / ("%s-%s" % (folder.name, time.strftime("%Y%m%d-%H%M%S")))
    n = 2
    while bin_.exists():
        bin_ = bin_.with_name("%s-%d" % (bin_.name, n))
        n += 1
    if apply:
        bin_.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(folder), str(bin_))
        log(action, skill=folder.name, moved_to=str(bin_))
    return {"skill": folder.name, "from": str(folder), "to": str(bin_), "action": "move to trash", "applied": apply}


def listing(index, query=""):
    rows = [{"name": n, "id": None, "kind": "personal", "summary": ((front_matter((f / "SKILL.md").read_text(encoding="utf8"))[0] or {}).get("description") or "")[:160]} for n, f in personal().items()]
    rows += [{"name": r["id"].split(".")[-1], "id": r["id"], "kind": "native", "summary": r["summary"]} for r in index.resources.values() if r["type"] == "skill"]
    rows += [{"name": r["name"], "id": r["id"], "kind": "external", "summary": r["summary"], "url": "https://github.com/" + r["repo"]} for r in index.resources.values()
             if r.get("repo") and r.get("subcategory") == "skills" and r["type"] == "repository"]
    if query:
        found = [h["id"] for h in index.search(query, limit=10, types=("skill",))]
        words = set(re.findall(r"\w+", query.lower()))
        rows = [r for r in rows if r["id"] in found or (r["kind"] == "personal" and words & set(re.findall(r"\w+", (r["name"] + " " + r["summary"]).lower())))]
        rows.sort(key=lambda r: found.index(r["id"]) if r["id"] in found else -1)
    return rows


def create(name, does="", when="", inputs=(), steps=(), checks=(), output="", examples=(), not_for="", source="", apply=True):
    """Write a private skill. Missing answers become clear gaps that `validate` reports."""
    if len(name) > 64 or not re.fullmatch("[a-z0-9]+(-[a-z0-9]+)*", name):
        raise SkillError("Use lowercase letters, digits and single hyphens, up to 64 characters")
    folder = home() / "skills" / name
    if folder.exists():
        raise SkillError("%s already exists" % folder)
    gap = "TODO: "
    items = lambda values, ask: "\n".join("- " + v for v in values) or "- " + gap + ask
    one = lambda s: " ".join(str(s).split())
    description = one("%s Use %s" % (does.rstrip(".") + ".", when)) if does and when else "Replace with what the skill does and when to use it, in words people really type."
    body = """---
name: %s
description: %s
metadata:
  visibility: private
  created: "%s"
---

# %s

## Inputs
%s

## Steps
%s

## Output
%s

## Quality checks
%s

## Examples
%s
- Not for this skill: %s

## Stop
Stop when every check passes, or after two failed repairs. Report what is not verified.
""" % (name, description, time.strftime("%Y-%m-%d"), name.replace("-", " ").capitalize(), items(inputs, "what the skill needs before it starts"),
       "\n".join("%d. %s" % (i, s) for i, s in enumerate(steps, 1)) or "1. " + gap + "the first step and how to check it",
       output or gap + "the exact result", items(checks, "what must be true at the end"), items(examples, "two real requests"), not_for or gap + "a similar request that should not use it")
    cases = {"should_trigger": list(examples), "should_not_trigger": [not_for] if not_for else [], "result_checks": list(checks), "note": "Run each case with and without the skill and compare."}
    files = {"SKILL.md": body, "evals/cases.json": json.dumps(cases, ensure_ascii=False, indent=2) + "\n",
             "ATTRIBUTION.md": "# Attribution\n\nSource: %s\n\nKeep the creator, license and link of anything you adapt. This skill is private until you share it.\n" % (source or "written by the owner of this folder")}
    if any(SECRETS.search(v) for v in files.values()):
        raise SkillError("The text contains something that looks like a password or key. Nothing was written.")
    if apply:
        for rel, text in files.items():
            (folder / rel).parent.mkdir(parents=True, exist_ok=True)
            (folder / rel).write_text(text, encoding="utf8")
        log("skill-create", skill=name)
    return {"skill": name, "folder": str(folder), "files": sorted(files), "applied": apply, "to_finish": check_skill(folder) if apply else []}


def export(name, index, out):
    """Pack one skill as a zip file for sharing. Refuses unfinished skills and secrets."""
    _, folder, _ = find(name, index)
    problems = check_skill(folder)
    if problems:
        raise SkillError("Finish the skill first: " + "; ".join(problems))
    files, out = contents(folder), Path(out).expanduser()
    for rel, data in files.items():
        if SECRETS.search(data.decode("utf8", "replace")):
            raise SkillError("%s contains something that looks like a password or key" % rel)
    if out.exists():
        raise SkillError("%s already exists" % out)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for rel, data in files.items():
            z.writestr("%s/%s" % (folder.name, rel), data)
    log("skill-export", skill=folder.name, to=str(out))
    return {"skill": folder.name, "file": str(out), "files": sorted(files), "note": "Read these files once more before you share them."}
