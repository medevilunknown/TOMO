"""The `tomo` command. Reading is the default; anything that writes shows a preview until you add --yes."""
import argparse
import json
import platform
import shlex
import subprocess
import sys
from pathlib import Path

from . import __version__, config, graph, hardware, harness, hub, net, project, revim, scout, skills
from .engine import BUDGETS, Index, data_dir, estimate_tokens, link
from .registry import RegistryError, root_dir

ERRORS = (config.ConfigError, net.NetError, revim.RevimError, scout.ScoutError, skills.SkillError, RegistryError)
OFFLINE = "This needs the network, and offline mode is on."


class Stop(Exception):
    """A readable end: message and exit code."""

    def __init__(self, message, code=1):
        super().__init__(message)
        self.code = code


class Context:
    def __init__(self, a):
        self.a = a
        self.config = config.load(getattr(a, "config", None))
        self.json, self.verbose = getattr(a, "json", False), getattr(a, "verbose", False)
        self.offline = getattr(a, "offline", False) or self.config["offline"]
        self.budget = getattr(a, "budget", None) or self.config["budget"]
        self.apply = getattr(a, "yes", False) and not getattr(a, "dry_run", False)
        self.hide = {"exclude_categories": self.config["disabled_categories"], "exclude_types": self.config["disabled_types"]}
        self._index = None

    @property
    def index(self):
        if self._index is None:
            self._index = Index.load()
        return self._index

    def online(self, service=None):
        if self.offline:
            raise Stop(OFFLINE + " Run without --offline, or set \"offline\": false.")
        if service and not self.config["integrations"].get(service, True):
            raise Stop("The %s integration is switched off in your settings." % service)

    def entry(self, rid):
        r = self.index.resources.get(rid)
        if not r:
            near = [h["id"] for h in self.index.search(rid.replace(".", " ").replace("-", " "), limit=3)]
            raise Stop("No entry with the id '%s'.%s" % (rid, "\nDid you mean:\n  " + "\n  ".join(near) if near else ""))
        return r


# -- plain text output -------------------------------------------------------------
def hit_lines(h, verbose=False):
    out = ["%s  [%s, %s match]" % (h["name"], h["type"], h["confidence"]), "  " + h["summary"], "  id: %s%s" % (h["id"], "   " + h["url"] if h.get("url") else "")]
    if h.get("why"):
        out.append("  why: " + "; ".join(h["why"][:3] if verbose else h["why"][:1]))
    if h.get("limitations"):
        out.append("  note: " + "; ".join(h["limitations"][:3] if verbose else h["limitations"][:1]))
    if verbose:
        out.append("  license: %s   checked: %s   status: %s" % (h["license"], h["verification_status"], h["status"]))
    return out


def show_hits(hits, c, empty="Nothing matches. Describe the goal or the visible problem in other words."):
    if not hits:
        return empty
    notes = sorted({n for h in hits for n in h.get("notes", [])})
    return ("TOMO has no clear match for this. These share a few words with it and may not fit:\n\n" if all(h["confidence"] == "weak" for h in hits) else "") + "\n\n".join("\n".join(hit_lines(h, c.verbose)) for h in hits) + ("\n\n(" + "; ".join(notes) + ")" if notes else "") + "\n\nRead one: tomo get " + hits[0]["id"]


ORDER = ("summary", "problem", "objective", "why", "use_when", "avoid_when", "how", "goals", "context", "allowed", "approval", "stages", "hardware", "required_software", "optional_software", "install",
         "config", "verify", "remove", "technology", "previous", "current", "introduced", "deprecated", "requires_version", "risks", "rollback", "variables", "prompt", "short_prompt", "output", "checks",
         "done_when", "stop_when", "max_retries", "failure_cases", "follow_ups", "engines", "performance", "accessibility", "evaluate", "limitations", "integration", "cost_note", "items", "relations", "path", "license", "last_push", "release",
         "parameters", "gated", "sources", "verification_status", "last_verified", "status")


def show_record(r):
    out = ["%s  [%s]" % (r["name"], r["type"]), "id: " + r["id"]] + (["link: " + link(r)] if link(r) else [])
    for key in ORDER:
        v = r.get(key)
        if v in (None, "", [], {}, False):
            continue
        label = key.replace("_", " ")
        if key == "stages":
            out += ["", "stages:"] + ["  %d. %s: %s%s%s" % (i, s["name"], s["do"], "  Check: " + s["check"] if s.get("check") else "", "  Use: " + ", ".join(s["use"]) if s.get("use") else "") for i, s in enumerate(v, 1)]
        elif key == "sources":
            out += ["sources:"] + ["  " + s["url"] for s in v]
        elif isinstance(v, dict):
            out += [label + ":"] + ["  %s: %s" % (k, ", ".join(x) if isinstance(x, list) else x) for k, x in v.items()]
        elif isinstance(v, list):
            out += [label + ":"] + ["  - %s" % x for x in v]
        elif "\n" in str(v):
            out += ["", label + ":", str(v).rstrip(), ""]
        else:
            out.append("%s: %s" % (label, v))
    return "\n".join(out)


def show_plan(p):
    lines = []
    for a in (p if isinstance(p, list) else [p]):
        lines.append("%s %s\n  from: %s\n  to:   %s%s" % (("Done:" if a["applied"] else "Up to date:" if a["action"] == "up to date" else "Preview:"), a["action"] + " " + a["skill"], a["from"], a["to"],
                                                       "" if a["applied"] or a["action"] == "up to date" else "\nNothing was changed. Add --yes to do this."))
    return "\n".join(lines)


def table(rows, *keys):
    if not rows:
        return "Nothing to show."
    width = [min(46, max(len(str(r.get(k) or "")) for r in rows)) for k in keys[:-1]]
    return "\n".join("  ".join([str(r.get(k) or "").ljust(w) for k, w in zip(keys, width)] + [str(r.get(keys[-1]) or "")]) for r in rows)


# -- commands: each returns (data for --json, text, exit code) -----------------------
def cmd_search(a, c):
    types = [t for t in (a.type or "").split(",") if t] or None
    hits = c.index.search(" ".join(a.query), limit=a.limit, types=types, category=a.category, license=a.license, works_with=a.works_with, offline=a.works_offline,
                          cost=a.cost, difficulty=a.difficulty, verification=a.verification, status=a.status, **c.hide)
    return hits, show_hits(hits, c), 0 if hits else 1


def cmd_find(a, c):
    goal = " ".join(a.goal)
    plan = c.index.plan(goal, **c.hide)
    room, used, out = BUDGETS[c.budget], 0, {}
    for depth in range(3):
        for g, hits in plan.items():
            if depth < len(hits):
                used += estimate_tokens(hits[depth]["summary"]) + 40
                if used <= room or not out:
                    out.setdefault(g, []).append(hits[depth])
    text = "\n\n".join("%s\n%s" % (g.replace("_", " ").upper(), "\n".join("  %s: %s\n    %s" % (h["name"], h["summary"], h["id"]) for h in hits)) for g, hits in out.items())
    return {"goal": goal, "groups": out}, text or "Nothing matches. Name the product, the platform or the visible problem.", 0 if out else 1


def cmd_repos(a, c):
    words = a.query[1:] if a.query[:1] == ["search"] else a.query
    if not words:
        raise Stop("Say what you need, for example: tomo repos search \"3D in the browser\"", 2)
    hits = c.index.search(" ".join(words), limit=a.limit, has_repo=True, license=a.license, works_with=a.works_with, **c.hide)
    return hits, show_hits(hits, c), 0 if hits else 1


def cmd_get(a, c):
    r = c.entry(a.id)
    return dict(r, url=link(r)), show_record(r), 0


def cmd_related(a, c):
    c.entry(a.id)
    rows = c.index.related(a.id, a.depth, 30)
    return rows, "\n".join("%s%s %s  (%s)" % ("  " * r["distance"], r["relation"].replace("_", " ") + (" (from)" if r["direction"] == "in" else ""), r["name"], r["id"]) for r in rows) or "No relations are recorded.", 0


def cmd_explain(a, c):
    out = c.index.explain(" ".join(a.term))
    if not out:
        raise Stop("TOMO has no entry for this. Try describing what you see.")
    text = show_record(dict(c.index.resources[out["id"]], aliases=None))
    return out, text + ("\n\nsee also: " + ", ".join(x["name"] for x in out["related"]) if out["related"] else ""), 0


def cmd_translate(a, c):
    out = c.index.translate(" ".join(a.wish), a.use)
    if not out:
        raise Stop("TOMO knows no words for this yet. Say what you see, for example: tomo translate \"shiny wet street at night\"")
    rows = lambda ws: "\n".join("  %s: %s" % (w["name"], w["means"]) for w in ws)
    if not out["sure"]:
        return out, "NOT SURE WHAT YOU MEAN. IS IT ONE OF THESE?\n%s\n\nIf so, ask again with that name. If not, say what you see in other words." % rows(out["maybe"]), 0
    here, other, flag = ("image and video tools", "a game, app or website", "build") if out["for"] == "picture" else ("a game, app or website", "image and video tools", "picture")
    text = "THE WORDS FOR IT%s\n%s\n" % (" (%s)" % out["look"]["name"] if out["look"] else "", rows(out["words"])) + ("\nMAYBE ALSO\n%s\n" % rows(out["maybe"]) if out["maybe"] else "")
    return out, text + "\nPASTE THIS INTO YOUR AI\n\n%s\n\nWritten for %s. For %s, add: --for %s" % (out["prompt"], here, other, flag), 0


def cmd_suggest(a, c):
    plan = c.index.plan(" ".join(a.task), per_group=2, **c.hide)
    hits = [h for group in plan.values() for h in group if h["confidence"] == "strong"][:8]
    return hits, show_hits(hits, c), 0 if hits else 1


def cmd_current(a, c):
    code = Path(a.file).read_text(encoding="utf8", errors="replace")[:20000] if a.file else ""
    question = " ".join(a.question)
    rows = c.index.current(question if not a.file else "", code, question)
    text = "\n\n".join(show_record(dict(r, type="migration-guide")) for r in rows[:4])
    return rows, text or "No guide for this. Read the official documentation for your installed version.", 0 if rows else 1


def cmd_prompt(a, c):
    c.entry(a.id)
    values = {}
    for pair in a.set or []:
        key, eq, value = pair.partition("=")
        if not eq:
            raise Stop("Use --set name=value", 2)
        values[key] = value
    out = c.index.generate(a.id, values, a.version)
    if not out:
        raise Stop("'%s' has no prompt. List prompts with: tomo search \"your task\" --type prompt" % a.id)
    return out, out["prompt"] + ("\n\nStill open:\n" + "\n".join("  %s: %s" % kv for kv in out["missing"].items()) if out["missing"] else ""), 0


def cmd_kind(kind):
    def run(a, c):
        if a.action == "list":
            rows = sorted((r for r in c.index.resources.values() if r["type"] == kind), key=lambda r: r["id"])
            return [{k: r[k] for k in ("id", "name", "summary")} for r in rows], table(rows, "id", "summary"), 0
        words = " ".join(a.words)
        if not words:
            raise Stop("Give an id or describe the work.", 2)
        if a.action == "show":
            r = c.index.resources.get(words) or c.index.resources.get("%s.%s" % (kind, words))
            if not r or r["type"] != kind:
                c.entry(words)
                raise Stop("'%s' is not a %s." % (words, kind))
            return r, show_record(r), 0
        hits = c.index.search(words, limit=a.limit, types=(kind,))
        return hits, show_hits(hits, c), 0 if hits else 1
    return run


def show_harness(p):
    if p["state"] == "no_match":
        return p["message"] + "".join("\n  left out: %s. %s" % (r["name"], r["reason"]) for r in p["rejected"])
    why = [i for items in p["selected"].values() for i in items]
    text = p["instructions"] + ("\n\nWhy these helpers\n" + "\n".join("  %s: %s. Checked: %s" % (i["name"], i["reason"], i["checked"]) for i in why) if why else "")
    text += "\n\nPlan %s, about %d tokens. State: %s. Nothing was run or installed." % (p["plan_id"], p["estimated_tokens"], p["state"].replace("_", " "))
    ready = [i["id"] for i in why if i.get("connect")]
    return text + "".join("\nSee how to connect it: tomo connect %s" % rid.split(".", 1)[1] for rid in ready)


def cmd_harness(a, c):
    words = " ".join(a.words)
    if a.action == "compose":
        if not words:
            raise Stop("Describe the work, for example: tomo harness compose \"my attacks feel weak\"", 2)
        seen = None
        if a.project:
            try:
                seen = project.inspect(a.project, c.index, False)
            except ValueError as e:
                raise Stop(str(e), 2)
        p = harness.compose(c.index, words, seen, c.budget, **c.hide)
        for items in p["selected"].values():
            for i in items:
                if (c.index.resources[i["id"]].get("integration") or {}).get("command"):
                    i["connect"] = True
        if a.out and p["state"] != "no_match":
            Path(a.out).write_text(json.dumps(p, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
        return p, show_harness(p), 0 if p["state"] != "no_match" else 1
    if a.action == "compare":
        if len(a.words) < 2:
            raise Stop("Give two or more ids, for example: tomo harness compare project.superpowers project.spec-kit", 2)
        out = harness.compare(c.index, [c.entry(w)["id"] for w in a.words])
        text = "\n\n".join("%s  [%s]\n  %s\n  does: %s\n  works with TOMO at this level: %s\n  license: %s   last change: %s%s" % (
            r["name"], r["type"], r["summary"], ", ".join(r["capabilities"]) or "not recorded", r["integration"], r["license"], r["last_push"], "".join("\n  note: " + x for x in r["limitations"])) for r in out["rows"])
        return out, text + ("\n\nThey overlap in: %s. Use one of them for that." % ", ".join(out["overlap"]) if out["overlap"] else "") + "".join("\n  " + n for n in out["compatibility"]["problems"] + out["compatibility"]["notes"]), 0
    if a.action == "check":
        if len(a.words) != 2:
            raise Stop("Give the plan and the evidence: tomo harness check plan.json evidence.json", 2)
        try:
            plan, evidence = (json.loads(Path(w).read_text(encoding="utf8")) for w in a.words)
            out = harness.check(plan["checks"], evidence)
        except (ValueError, KeyError, TypeError, AttributeError):
            raise Stop("These files are not a plan and its evidence. Evidence looks like: {\"c1\": {\"passed\": true, \"evidence\": \"12 tests passed\"}}", 2)
        return out, "State: %s\n%s\n%s" % (out["state"], "\n".join("  %-7s %s\n          %s" % (r["state"], r["text"], r["detail"]) for r in out["checks"]), out["note"]), 0 if out["state"] == "completed" else 1
    return cmd_kind("harness")(a, c)


def cmd_connect(a, c):
    """Show how to connect an outside project. Prints only: TOMO never installs or connects one."""
    able = sorted((r for r in c.index.resources.values() if (r.get("integration") or {}).get("command")), key=lambda r: r["id"])
    if not a.name:
        return [r["id"] for r in able], table([{"name": r["id"].split(".", 1)[1], "summary": r["summary"]} for r in able], "name", "summary"), 0
    r = c.index.resources.get(a.name) or c.index.resources.get("project." + a.name.lower())
    if not r:
        c.entry(a.name)
    i = r.get("integration") or {}
    if not i.get("command"):
        raise Stop("TOMO has no tested connection for %s. Follow its own instructions: %s%s" % (r["name"], i.get("docs") or link(r), "".join("\n  " + n for n in i.get("notes", []))))
    name = r["id"].split(".", 1)[1]
    text, entry = host_settings(name, i["command"], i.get("args", []), a.host)
    out = {"id": r["id"], "host": a.host, "needs": i.get("needs", []), "install": i.get("install", []), "server": entry, "settings": text, "permissions": i.get("permissions", []), "notes": i.get("notes", []) + r.get("limitations", []),
           "docs": i["docs"], "tested": i.get("tested", "Not tested by TOMO"), "applied": False}
    show = lambda title, rows: "\n\n%s\n%s" % (title, "\n".join("  " + x for x in rows)) if rows else ""
    return out, "%s: %s" % (r["name"], r["summary"]) + show("You need", out["needs"]) + show("1. Install it yourself, best in a new virtual environment", out["install"]) \
        + "\n\n2. Connect it\n" + "\n".join("  " + x for x in text.splitlines()) + show("This will", out["permissions"]) + show("Good to know", out["notes"]) \
        + "\n\nChecked by TOMO: %s\nOfficial guide: %s\nNothing was installed or changed. If the program is not found, use its full path." % (out["tested"], out["docs"]), 0


def cmd_setup(a, c):
    if a.action != "recommend":
        return cmd_kind("setup")(a, c)
    computer = hardware.detect()
    for key, value in (("ram_gb", a.ram), ("vram_gb", a.vram), ("os", a.os)):
        if value is not None:
            computer[key] = value
    rows = hardware.recommend(c.index, " ".join(a.words), computer, a.budget_level, a.works_offline or c.offline, a.limit)
    text = "This computer: %s, %s GB memory, GPU %s. These facts stay here.\n\n" % (computer["os"], computer["ram_gb"] or "unknown", computer["gpu"] or "unknown")
    text += "\n\n".join("%s  [%s]\n  %s\n  %s\n  cost: %s\n  full steps: tomo setup show %s" % (r["name"], r["fit"], r["summary"], "; ".join(r["reasons"]) or "No hardware minimum is stated", r["cost_note"], r["id"]) for r in rows)
    text += "\n\nThe fit compares stated minimums only. TOMO did not test these setups on your computer." if rows else "No setup matches. Try: tomo setup list"
    return {"computer": computer, "setups": rows}, text, 0 if rows else 1


def cmd_model(a, c):
    query = " ".join(a.query)
    if a.live:
        c.online("huggingface")
        rows = hub.search(query, a.kind, a.limit)
        return rows, table(rows, "id", "license", "url") + "\n\nLive from Hugging Face. Not reviewed by TOMO.", 0 if rows else 1
    hits = c.index.search(query, limit=a.limit, types=("dataset",) if a.kind == "datasets" else ("model",))
    return hits, show_hits(hits, c) + "\nSearch the whole Hub: tomo model search \"%s\" --live" % query, 0 if hits else 1


def cmd_skill(a, c):
    act, words = a.action, a.words
    if act in ("list", "search"):
        rows = skills.listing(c.index, " ".join(words))
        return rows, table(rows, "name", "kind", "summary"), 0 if rows else 1
    if len(words) != 1:
        raise Stop("Name one skill, for example: tomo skill %s research-brief" % act, 2)
    name = words[0]
    if act == "inspect":
        kind, folder, r = skills.find(name, c.index)
        files = skills.contents(folder)
        text = (folder / "SKILL.md").read_text(encoding="utf8")
        out = {"name": folder.name, "kind": kind, "folder": str(folder), "files": sorted(files), "problems": skills.check_skill(folder), "tokens": estimate_tokens(text), "entry": r}
        return dict(out, text=text), "%s skill, %d files, about %d tokens\n%s\n\n%s" % (kind, len(files), out["tokens"], folder, text), 0
    if act == "create":
        out = skills.create(name, a.does or "", a.when or "", a.input or (), a.step or (), a.check or (), a.output or "", a.example or (), a.not_for or "", a.source or "", apply=not getattr(a, "dry_run", False))
        text = "%s %s\n%s" % ("Created" if out["applied"] else "Would create", out["folder"], "\n".join("  " + f for f in out["files"]))
        return out, text + ("\n\nStill to finish:\n  " + "\n  ".join(out["to_finish"]) if out["to_finish"] else "") + "\n\nIt is private. Use it with: tomo skill enable %s --yes" % name, 0
    if act == "validate":
        _, folder, _ = skills.find(name, c.index)
        problems = skills.check_skill(folder)
        return {"skill": name, "problems": problems}, "\n".join(problems) or "%s passes." % name, 1 if problems else 0
    if act in ("enable", "update"):
        out = skills.install(name, c.index, a.to, a.project, c.apply)
    elif act == "disable":
        out = skills.uninstall(name, a.to, a.project, c.apply)
    elif act == "remove":
        out = skills.remove(name, c.apply)
    else:
        out = skills.export(name, c.index, a.out or name.replace("skill.", "") + ".zip")
        return out, "Wrote %s\n%s\n%s" % (out["file"], "\n".join("  " + f for f in out["files"]), out["note"]), 0
    return out, show_plan(out), 0


def cmd_sync(a, c):
    out = skills.uninstall("tomo", a.target, a.project, c.apply) if a.remove else skills.install("skill.tomo", c.index, a.target, a.project, c.apply)
    return out, show_plan(out) + ("\nStart a new session in your assistant, then ask it to use TOMO." if out["applied"] and not a.remove else ""), 0


def cmd_inspect(a, c):
    try:
        out = project.inspect(a.folder, c.index, c.config["integrations"]["revim"])
    except ValueError as e:
        raise Stop(str(e), 2)
    if a.revim_edits:
        rows = (out.get("revim") or {}).get("suggestions")
        if not rows:
            raise Stop("No Revim map with matching parts was found in this folder.")
        Path(a.revim_edits).write_text(json.dumps(revim.edits(rows), indent=2) + "\n", encoding="utf8")
        return {"file": a.revim_edits, "edits": len(rows)}, "Wrote %d notes to %s. Read them, then apply them with: revim edit %s <folder>" % (len(rows), a.revim_edits, a.revim_edits), 0
    text = "Technologies\n" + ("\n".join("  %s %s  (%s)" % (t["name"], t["version"], t["source"]) for t in out["technologies"]) or "  none recognised")
    text += "\n\nOld patterns\n" + ("\n".join("  %s: %d found, for example %s\n    needs: %s" % (h["name"], h["count"], h["places"][0], h["requires_version"]) for h in out["old_patterns"]) or "  none that TOMO has a guide for")
    if out["known_packages"]:
        text += "\n\nKnown packages\n" + "\n".join("  %s %s%s" % (k["name"], k["installed"], "  ARCHIVED upstream" if k["status"] == "archived" else "") for k in out["known_packages"])
    if "revim" in out:
        r = out["revim"]
        text += "\n\nRevim map\n" + ("  " + r["error"] if "error" in r else "  %s: %d parts, %d relations\n" % (r["summary"]["project"], r["summary"]["nodes"], r["summary"]["relationships"]) + "\n".join("  %s: %s" % (s["name"], s["reason"]) for s in r["suggestions"][:6]))
    return out, text + "\n\n" + out["limits"], 0


def cmd_compat(a, c):
    out = c.index.compatibility(a.ids, a.platform or "", a.version or "")
    return out, "\n".join([out["verdict"].capitalize()] + ["  problem: " + p for p in out["problems"]] + ["  note: " + n for n in out["notes"]] + ["  unknown id: " + m for m in out["missing"]]), 1 if out["problems"] or out["missing"] else 0


def cmd_graph(a, c):
    if a.id:
        c.entry(a.id)
    out = graph.as_json(c.index, a.id, a.depth)
    return out, graph.as_mermaid(c.index, a.id, a.depth) if a.format == "mermaid" else json.dumps(out, ensure_ascii=False, indent=1), 0


def cmd_scout(a, c):
    if a.accept:
        root = root_dir()
        target, text = scout.accept(a.input, root)
        if not c.apply:
            return {"to": str(target), "entry": text, "applied": False}, "Would add to %s:\n\n%s\nNothing was changed. Add --yes to do this." % (target, text), 0
        before = target.read_text(encoding="utf8") if target.exists() else None
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text((before or "") + text, encoding="utf8")
        from .registry import validate
        errors, _ = validate(root)
        if errors:
            target.write_text(before, encoding="utf8") if before is not None else target.unlink()
            raise Stop("Not added, because the registry would no longer be valid:\n  " + "\n  ".join(errors[:8]))
        return {"to": str(target), "applied": True}, "Added to %s. Run `tomo build`, read the diff and open a pull request." % target, 0
    kind, _ = scout.identify(a.input)
    if kind in ("github", "paper", "page", "video") or kind.startswith("hf-"):
        c.online("github" if kind == "github" else "huggingface" if kind.startswith("hf-") else None)
    r = scout.run(a.input, c.index, a.url, save=not getattr(a, "dry_run", False))
    text = "%s\n  type: %s (a guess)   category: %s (a guess)   license: %s\n  from: %s" % (r["draft"]["name"], r["draft"]["type"], r["draft"]["category"], r["facts"].get("license", "unknown"), r["input"]["source"])
    for title, rows in (("May already exist", [d["id"] + ", " + d["why"] for d in r["possible_duplicates"]]), ("Claims to verify", r["claims_to_verify"]), ("Known resources it mentions", r["mentions_known"]),
                        ("New repositories it mentions", r["mentions_new_repositories"]), ("Text that tries to give orders. It was ignored", r["suspicious_text"]), ("Before you share it", r["review"])):
        if rows:
            text += "\n\n%s\n%s" % (title, "\n".join("  - " + x for x in rows))
    if r.get("missing"):
        text += "\n\n" + r["missing"]
    return r, text + ("\n\nDraft saved: %s\nNothing was published." % r["saved"] if r.get("saved") else "\n\nNothing was saved."), 0


HOSTS = ("claude-code", "codex", "cursor", "vscode", "json")


def host_settings(name, command, args, host):
    entry = {"command": command, "args": args}
    line = " ".join(shlex.quote(x) for x in [command] + args)
    text = {"claude-code": "claude mcp add %s -- %s" % (name, line), "codex": "codex mcp add %s -- %s" % (name, line),
            "cursor": "Put this in .cursor/mcp.json:\n" + json.dumps({"mcpServers": {name: entry}}, indent=2),
            "vscode": "Put this in .vscode/mcp.json:\n" + json.dumps({"servers": {name: dict({"type": "stdio"}, **entry)}}, indent=2),
            "json": json.dumps({"mcpServers": {name: entry}}, indent=2)}[host]
    return text, entry


def cmd_mcp(a, c):
    if a.action == "serve":
        from .mcp import Server, serve
        serve(Server(c.index, c.config["disabled_categories"], c.config["disabled_types"], c.budget))
        return None, None, 0
    command, args = sys.executable, ["-m", "tomo", "mcp", "serve"]
    if not data_dir().parts[-4:-3] == ("_data",):
        args = [str(data_dir().parent / "tomo.py"), "mcp"]
    text, entry = host_settings("tomo", command, args, a.host)
    return {"host": a.host, "server": entry, "instructions": text}, text, 0


def cmd_config(a, c):
    path = Path(a.config) if getattr(a, "config", None) else config.home() / "config.json"
    data = c.config
    if a.key:
        if a.value is None:
            raise Stop("Give a value, for example: tomo config disabled_categories '[\"marketing\"]'", 2)
        try:
            value = json.loads(a.value)
        except ValueError:
            value = a.value
        top, _, sub = a.key.partition(".")
        if top not in config.DEFAULTS or (sub and sub not in config.DEFAULTS["integrations"]) or type(value) is not (bool if sub else type(config.DEFAULTS[top])) or (top == "budget" and value not in BUDGETS):
            raise Stop("Unknown setting or wrong kind of value. Settings: %s" % json.dumps(config.DEFAULTS), 2)
        if sub:
            data[top][sub] = value
        else:
            data[top] = value
        if not getattr(a, "dry_run", False):
            config.save(data, path)
    return dict(data, file=str(path)), "%s\n%s" % (path, json.dumps(data, indent=2)), 0


def cmd_init(a, c):
    path = Path(a.config) if getattr(a, "config", None) else config.home() / "config.json"
    fresh = not path.exists()
    if fresh and not getattr(a, "dry_run", False):
        config.save(c.config, path)
    text = "%s %s\n\nNext\n  tomo search \"my buttons feel lifeless\"\n  tomo sync claude          preview adding the TOMO skill to Claude Code\n  tomo sync codex           the same for Codex\n  tomo mcp config --host cursor   settings for other assistants\n\nNo account, no telemetry. Your files stay on this computer." % ("Created" if fresh else "Settings already exist:", path)
    return {"config": str(path), "created": fresh}, text, 0


def cmd_doctor(a, c):
    rows = []
    add = lambda name, good, detail: rows.append({"check": name, "ok": good, "detail": detail})
    add("Python", sys.version_info >= (3, 9), platform.python_version())
    add("Index", bool(c.index.resources), "%d entries in %s" % (len(c.index.resources), data_dir()))
    add("Settings", True, str(config.home() / "config.json"))
    for host in ("claude", "codex"):
        dest = skills.host_folder(host) / "tomo"
        if dest.exists():
            mark, edited = skills.state(dest)
            files = {k: skills.digest(v) for k, v in skills.contents(skills.find("skill.tomo", c.index)[1]).items()}
            add("Skill in " + host, mark is not None and not edited and mark["files"] == files, "not created by TOMO" if mark is None else "edited by hand" if edited else "current" if mark["files"] == files else "older than this copy. Run: tomo sync %s --yes" % host)
        else:
            add("Skill in " + host, None, "not installed. Preview with: tomo sync " + host)
    try:
        root = root_dir()
        from .build import build
        _, changed, extra = build(root, check=True)
        add("Generated files", not changed and not extra, "up to date" if not changed and not extra else "%d out of date. Run: tomo build" % len(changed + extra))
    except (RegistryError, OSError) as e:
        add("Registry tools", None, str(e))
    bad = [r for r in rows if r["ok"] is False]
    return rows, "\n".join("%s  %-18s %s" % ({True: "ok  ", False: "FAIL", None: "-   "}[r["ok"]], r["check"], r["detail"]) for r in rows), 1 if bad else 0


def cmd_stats(a, c):
    from collections import Counter
    rows = list(c.index.resources.values())
    out = {"total": len(rows), "types": dict(Counter(r["type"] for r in rows).most_common()), "categories": dict(Counter(r["category"] for r in rows).most_common()),
           "verification": dict(Counter(r["verification_status"] for r in rows).most_common()), "relations": sum(1 for _ in c.index.edges()), "index_bytes": (data_dir() / "resources.jsonl").stat().st_size}
    return out, "\n".join(["%d entries, %d relations" % (out["total"], out["relations"])] + ["\n%s\n%s" % (k, "\n".join("  %-20s %d" % kv for kv in out[k].items())) for k in ("types", "categories", "verification")]), 0


def cmd_validate(a, c):
    from .registry import validate
    root = root_dir(a.folder)
    errors, warnings = validate(root)
    if not errors:
        from .build import build
        _, changed, extra = build(root, check=True)
        errors += ["%s is out of date. Run: tomo build" % x for x in changed[:10] + extra[:10]]
    return {"errors": errors, "warnings": warnings}, "\n".join(["error: " + e for e in errors] + ["warning: " + w for w in warnings]) or "The registry is valid and every generated file is current.", 1 if errors else 0


def cmd_build(a, c):
    from .build import build
    from .registry import validate
    root = root_dir(a.folder)
    errors, _ = validate(root)
    if errors:
        raise Stop("Fix these first:\n  " + "\n  ".join(errors[:20]))
    rows, changed, extra = build(root, check=getattr(a, "dry_run", False))
    return {"entries": len(rows), "changed": changed, "removed": extra}, "%d entries. %d files %s." % (len(rows), len(changed) + len(extra), "would change" if getattr(a, "dry_run", False) else "written"), 0


def cmd_update(a, c):
    try:
        root = root_dir()
    except RegistryError:
        root = None
    if not root or not (root / ".git").exists():
        return {"applied": False}, "TOMO is installed as a package. To update it, get the newest copy from https://github.com/medevilunknown/TOMO and run there: python -m pip install .", 0
    command = ["git", "-C", str(root), "pull", "--ff-only"]
    if not c.apply:
        return {"command": command, "applied": False}, "Would run: %s\nNothing was changed. Add --yes to do this." % " ".join(map(shlex.quote, command)), 0
    c.online()
    r = subprocess.run(command, capture_output=True, text=True)
    if r.returncode:
        raise Stop("Git could not update this clone:\n" + r.stderr.strip())
    return {"applied": True, "output": r.stdout.strip()}, r.stdout.strip() + "\nRefresh installed copies with: tomo sync claude --yes", 0


def cmd_export(a, c):
    rows = [r for r in c.index.resources.values() if (not a.type or r["type"] in a.type.split(",")) and (not a.category or r["category"] == a.category)]
    if a.format == "explorer":
        from .explorer import page
        text = page(rows, c.index.words)
    elif a.format == "markdown":
        text = "\n\n".join("## " + show_record(r) for r in rows) + "\n"
    else:
        text = json.dumps(rows, ensure_ascii=False, indent=1) + "\n"
    # The explorer is a web page of several megabytes, so it always goes to a file.
    if a.out or a.format == "explorer":
        out = Path(a.out or "Explorer.html")
        if out.exists() and not c.apply:
            raise Stop("%s exists. Add --yes to replace it." % out)
        out.write_text(text, encoding="utf8")
        return {"file": str(out), "entries": len(rows)}, "Wrote %d entries to %s" % (len(rows), out), 0
    return rows, text, 0


def cmd_refresh(a, c):
    from . import freshness
    from .registry import compiled
    c.online("github")
    root = root_dir()
    out = freshness.refresh(root, compiled(root), write=c.apply)
    text = "%d projects and models read. %d changes, %d not found." % (out["checked"], len(out["changes"]), len(out["missing"]))
    text += "".join("\n  %(resource)s: %(field)s %(before)s -> %(after)s" % x for x in out["changes"]) + "".join("\n  %(resource)s: %(reason)s" % x for x in out["missing"])
    if a.report:
        Path(a.report).write_text(freshness.report_markdown(out, None, None), encoding="utf8")
    return out, text + ("" if c.apply else "\nNothing was changed. Add --yes to store the new facts."), 0


def cmd_check(a, c):
    from . import freshness
    c.online()
    rows = freshness.check(c.index.resources.values())
    bad = [r for r in rows if r["state"] != "ok"]
    if a.report:
        Path(a.report).write_text(freshness.report_markdown(None, rows, freshness.stale(c.index.resources.values())), encoding="utf8")
    text = "%d addresses opened, %d need a look." % (len(rows), len(bad)) + "".join("\n  %s: %s\n    %s\n    used by %s" % (r["state"], r["url"], r["detail"], ", ".join(r["ids"][:3])) for r in bad)
    return rows, text, 1 if any(r["state"] in ("broken", "quote missing") for r in bad) else 0


def cmd_completion(a, c):
    names = " ".join(sorted(COMMANDS))
    text = {"bash": "_tomo(){ [ \"$COMP_CWORD\" -eq 1 ] && COMPREPLY=($(compgen -W \"%s\" -- \"${COMP_WORDS[1]}\")); }\ncomplete -o default -F _tomo tomo" % names,
            "zsh": "#compdef tomo\n_tomo(){ if (( CURRENT == 2 )); then compadd -- %s; else _files; fi }\ncompdef _tomo tomo" % names,
            "fish": "complete -c tomo -n __fish_use_subcommand -f -a \"%s\"" % names}[a.shell]
    return {"shell": a.shell, "script": text}, text, 0


COMMANDS = {}


def parser():
    shared = argparse.ArgumentParser(add_help=False, argument_default=argparse.SUPPRESS)
    g = shared.add_argument_group("options for every command")
    g.add_argument("--json", action="store_true", help="machine-readable output")
    g.add_argument("--offline", action="store_true", help="never use the network")
    g.add_argument("--verbose", action="store_true", help="more detail")
    g.add_argument("--dry-run", action="store_true", help="show what would happen and change nothing")
    g.add_argument("--budget", choices=sorted(BUDGETS), help="how much context answers may use")
    g.add_argument("--config", metavar="FILE", help="another settings file")
    p = argparse.ArgumentParser(prog="tomo", description="One repo. A world of knowledge. Describe what you want and find what helps.", parents=[shared],
                                epilog="Example: tomo search \"my attacks feel weak\"")
    p.add_argument("--version", action="version", version="tomo " + __version__)
    sub = p.add_subparsers(dest="command", metavar="command")

    def add(name, fn, text, *aliases):
        COMMANDS[name] = fn
        s = sub.add_parser(name, help=text, description=text, parents=[shared], aliases=list(aliases))
        s.set_defaults(fn=fn)
        return s

    def yes(s):
        s.add_argument("--yes", action="store_true", help="do it. Without this you only see a preview")

    s = add("search", cmd_search, "Find anything by describing it")
    s.add_argument("query", nargs="+")
    s.add_argument("--type", help="for example prompt,skill,technique")
    for flag in ("--category", "--license", "--works-with", "--cost", "--difficulty", "--verification", "--status"):
        s.add_argument(flag)
    s.add_argument("--works-offline", action="store_true", help="only resources that run without a network")
    s.add_argument("--limit", type=int, default=5)
    s = add("find", cmd_find, "Plan a broad goal: workflow, techniques, projects, skills and prompts")
    s.add_argument("goal", nargs="+")
    s = add("repos", cmd_repos, "Find open source projects", "repo")
    s.add_argument("query", nargs="+")
    s.add_argument("--license")
    s.add_argument("--works-with")
    s.add_argument("--limit", type=int, default=5)
    s = add("get", cmd_get, "Read one entry in full")
    s.add_argument("id")
    s = add("related", cmd_related, "Follow relations from one entry")
    s.add_argument("id")
    s.add_argument("--depth", type=int, default=1, choices=(1, 2, 3))
    s = add("explain", cmd_explain, "Name and explain an effect or term")
    s.add_argument("term", nargs="+")
    s = add("translate", cmd_translate, "Turn everyday words into the professional ones, with a prompt to paste")
    s.add_argument("wish", nargs="+")
    s.add_argument("--for", dest="use", choices=("picture", "build"), help="picture: image and video tools. build: a game, app or website")
    s = add("suggest", cmd_suggest, "Suggest resources you may not know about")
    s.add_argument("task", nargs="+")
    s = add("current", cmd_current, "Replace outdated patterns, with official sources")
    s.add_argument("question", nargs="*", default=[])
    s.add_argument("--file", help="look for old patterns in this source file")
    s = add("prompt", cmd_prompt, "Fill a prompt with your facts")
    s.add_argument("id")
    s.add_argument("--set", action="append", metavar="NAME=VALUE")
    s.add_argument("--version", choices=("short", "detailed", "agent"), default="detailed", dest="version")
    s = add("skill", cmd_skill, "List, create, check, copy or remove skills", "skills")
    s.add_argument("action", choices=("list", "search", "inspect", "create", "validate", "enable", "disable", "update", "remove", "export"))
    s.add_argument("words", nargs="*", metavar="name")
    s.add_argument("--to", default="claude", help="claude, codex or a folder")
    s.add_argument("--project", action="store_true", help="use the skill folder of the current project")
    s.add_argument("--out", help="file name for export")
    for flag, text in (("--does", "what the skill does"), ("--when", "when to use it"), ("--output", "the result it produces"), ("--not-for", "a request it should not handle"), ("--source", "where the idea comes from")):
        s.add_argument(flag, help=text)
    for flag in ("--input", "--step", "--check", "--example"):
        s.add_argument(flag, action="append", help="repeat for several")
    yes(s)
    for kind, text in (("harness", "Working plans for agents, with checks and stop rules"), ("setup", "Complete AI setups, matched to this computer")):
        s = add(kind, cmd_setup if kind == "setup" else cmd_harness, text)
        s.add_argument("action", choices=("list", "show", "search") + (("recommend",) if kind == "setup" else ("compose", "compare", "check")))
        s.add_argument("words", nargs="*")
        s.add_argument("--limit", type=int, default=3)
        if kind == "harness":
            s.add_argument("--project", metavar="FOLDER", help="read this project first, for compose")
            s.add_argument("--out", metavar="FILE", help="save the plan as JSON, for compose")
        if kind == "setup":
            s.add_argument("--ram", type=float, help="memory in GB, instead of reading it")
            s.add_argument("--vram", type=float, help="video memory in GB")
            s.add_argument("--os", choices=("macos", "linux", "windows"))
            s.add_argument("--cost", dest="budget_level", choices=("free", "low", "varies"))
            s.add_argument("--works-offline", action="store_true")
    s = add("model", cmd_model, "Find open models and datasets")
    s.add_argument("action", choices=("search",))
    s.add_argument("query", nargs="+")
    s.add_argument("--live", action="store_true", help="search all of Hugging Face")
    s.add_argument("--kind", choices=("models", "datasets"), default="models")
    s.add_argument("--limit", type=int, default=5)
    s = add("inspect", cmd_inspect, "Read a project: versions, old patterns and its Revim map")
    s.add_argument("folder", nargs="?", default=".")
    s.add_argument("--revim-edits", metavar="FILE", help="write suggestions as notes that `revim edit` can apply")
    s = add("compat", cmd_compat, "Check several entries against each other")
    s.add_argument("ids", nargs="+")
    s.add_argument("--platform")
    s.add_argument("--version")
    s = add("graph", cmd_graph, "Export relations as JSON or Mermaid")
    s.add_argument("id", nargs="?")
    s.add_argument("--format", choices=("json", "mermaid"), default="json")
    s.add_argument("--depth", type=int, default=1, choices=(1, 2, 3))
    s = add("scout", cmd_scout, "Turn a link, file or note into a draft for review")
    s.add_argument("input", help="a web address, a file or a quoted note")
    s.add_argument("--url", help="where a local file or note comes from")
    s.add_argument("--accept", action="store_true", help="add a finished draft to registry/community")
    yes(s)
    s = add("mcp", cmd_mcp, "Run the local MCP server or show how to connect it")
    s.add_argument("action", nargs="?", choices=("serve", "config"), default="serve")
    s.add_argument("--host", choices=HOSTS, default="json")
    s = add("connect", cmd_connect, "Show how to connect an outside tool to your assistant")
    s.add_argument("name", nargs="?", help="for example scrapling. Leave out for a list")
    s.add_argument("--host", choices=HOSTS, default="claude-code")
    s = add("sync", cmd_sync, "Add, update or remove the TOMO skill in your assistant")
    s.add_argument("target", help="claude, codex or a folder")
    s.add_argument("--project", action="store_true", help="only for the current project")
    s.add_argument("--remove", action="store_true")
    yes(s)
    add("init", cmd_init, "Create a settings file")
    s = add("config", cmd_config, "Show or change settings")
    s.add_argument("key", nargs="?")
    s.add_argument("value", nargs="?")
    add("doctor", cmd_doctor, "Check this installation")
    add("stats", cmd_stats, "Count entries")
    s = add("export", cmd_export, "Write entries as JSON, Markdown or an offline explorer")
    s.add_argument("--format", choices=("json", "markdown", "explorer"), default="json")
    s.add_argument("--type")
    s.add_argument("--category")
    s.add_argument("--out")
    yes(s)
    yes(add("update", cmd_update, "Update this clone"))
    for name, fn, text in (("validate", cmd_validate, "Maintainers: check the registry"), ("build", cmd_build, "Maintainers: write generated files")):
        s = add(name, fn, text)
        s.add_argument("folder", nargs="?", default=".")
    s = add("refresh", cmd_refresh, "Maintainers: read upstream facts again")
    s.add_argument("--report", metavar="FILE")
    yes(s)
    s = add("check", cmd_check, "Maintainers: open every source and look for its quote")
    s.add_argument("--report", metavar="FILE")
    s = add("completion", cmd_completion, "Print shell completion")
    s.add_argument("shell", choices=("bash", "zsh", "fish"))
    return p


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    p = parser()
    a = p.parse_args(argv)
    if not getattr(a, "fn", None):
        p.print_help()
        return 0
    as_json = getattr(a, "json", False)
    try:
        c = Context(a)
        data, text, code = a.fn(a, c)
        if data is not None or text is not None:
            print(json.dumps(data, ensure_ascii=False, indent=2) if as_json else text)
        return code
    except Stop as e:
        message, code = str(e), e.code
    except ERRORS as e:
        message, code = str(e), 1
    except (FileNotFoundError, PermissionError, IsADirectoryError, UnicodeDecodeError) as e:
        message, code = str(e), 1
    except BrokenPipeError:
        sys.stderr.close()
        return 0
    except KeyboardInterrupt:
        return 130
    print(json.dumps({"error": message}, ensure_ascii=False) if as_json else "tomo: " + message, file=sys.stdout if as_json else sys.stderr)
    return code
