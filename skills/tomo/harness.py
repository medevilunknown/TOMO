# Generated copy of src/tomo/harness.py. Edit that file and run `tomo build`.
"""Turn a request into a small working plan for the assistant that does the work.

Standard library only, Python 3.9+. `tomo build` copies this file into skills/tomo/.
TOMO plans and checks. It never runs, installs or connects anything: the host does the work,
and `check` believes only the evidence that comes back.
"""
import hashlib
import json
import re

try:
    from .engine import BUDGETS, estimate_tokens, link, tokens
except ImportError:  # inside the copied skill folder
    from engine import BUDGETS, estimate_tokens, link, tokens

MEDIA = r"(?:video|film|movie|image|picture|photo|poster|logo|song|music|voice|trailer|reel|short|shorts|advert\w*|ad|ads|thumbnail|illustration|podcast|jingle|animation|caption|story|script|cinematic|cover art|album|apology|speech|essay)"
# The kind of help, from words that people use for it. Weights break ties. Order breaks equal weights.
INTENTS = (
    ("review", 4, r"\b(?:review|audit|double.?check|ready (?:for|to)|before (?:i|we) (?:launch|release|publish|ship|submit|go live|deploy|send)|go through (?:our|my|the|this)|take a look|be harsh|reject (?:it|us)|(?:please|can you) check|tell me what(?:'s| is| else is)? (?:wrong|missing)|go(?:es|ing)? live|how (?:do|can) (?:i|we) (?:know|tell|check) (?:if|whether|that)|is (?:it|this|my \w+(?: \w+)?) (?:safe|secure|ready|ok|okay|good enough))\b|\bcheck (?:my|our|this|if|whether|for)\b"),
    ("modernize", 4, r"\b(?:outdated|out of date|deprecated|legacy|moderni[sz]e|upgrade|migrate|migrating|migration|port(?:ing)? (?:it|this|my|our)|(?:old|older|ancient) (?:version|code|codebase|api|syntax|pattern|style|project|app|class)\w*|newer version|latest version|years old|still (?:on|uses?|using|runs?|running|supported)|python 2(?:\.\d)?|(?:from|since|in) (?:19[89]\d|20[01]\d)|today'?s standards|(?:something|move to) \w*(?: \w+)? ?newer|plain old)\b"),
    ("choose", 4, r"\b(?:which|what) (?:\w+ ){0,3}(?:should|to use|to pick|is (?:best|better|right)|do you recommend|would you)\b|\bwhich (?:one|library|tool|framework|model|app|engine|database)\b|\bshould i (?:use|pick|go with|choose|learn)\b|\b(?:vs\.?|versus|compare|recommend|alternatives? to)\b|\bbest \w+(?: \w+)? (?:for|to)\b|\bcan'?t decide\b|\bwhat'?s a (?:good|decent)\b|\blooking for (?:a|an|some)\b|\bwhat (?:tools?|apps?|programs?|software)\b|\bis there (?:a|an|any|some) \w*(?: \w+)? ?(?:tool|app|library|program|way|thing)\b"),
    ("fix", 3.5, r"\b(?:broken|breaks|bug|bugs|crash\w*|error|errors|fail\w*|wrong|not working|(?:doesn|does|isn|won|can|don|didn)'?t (?:work|load|open|start|show|save|send|connect|run|build)|stopped working|stuck|frozen|freezes|twice|duplicat\w*|leak\w*|disappear\w*|vanish\w*|missing|fix|(?:dont|doesnt|wont|isnt|cant) (?:work|load|open|start|match|show|save|send)|don'?t match|falls? through|get rid of|charged|gadbad|dikkat|kharab|how do (?:i|we) stop|walk(?:s|ing)? (?:straight )?(?:in)?to|inconsistent|nahi (?:chal|ho)\w*|nhi (?:chal|ho)\w*|keeps? (?:\w+ing|logging|losing))\b"),
    ("learn", 3, r"\b(?:what(?:'s| is| are| does)|explain|how (?:does|do) (?:\w+ ){1,6}(?:work|differ|actually)|what makes|shuru karu|banna hai|like i'?m \d+|understand|learn|teach|difference between|why (?:does|do|is|are)|mean by|samjha\w*|matlab|confused about|(?:don'?t|do not) know (?:its|the|what) (?:name|(?:it|this|that)(?:'s| is))|what (?:is )?(?:it|this|that) (?:is )?called|never (?:really )?understood)\b"),
    ("setup", 3.5, r"\b(?:set ?up|setting up|configure|configuration|install|environment|connect (?:\w+ ){1,4}(?:to|with)|get (?:\w+ ){1,4}(?:running|ready)|what do i install|one command|talk to each other|every time instead of|run (?:[\w-]+ ){1,5}on my (?:own )?(?:mac\w*|laptop|pc|computer|machine|desktop))\b"),
    ("setup", 2.4, r"\b(?:locally|local (?:ai|model|llm)s?)\b"),
    ("create", 3.5, r"\b(?:make|create|generate|edit|shoot|draw|write|record|produce|design|want|need|chahiye|banan[ai] (?:hai|h)|banao)\b[^.?!]{0,60}\b" + MEDIA + r"\b"),
    ("improve", 2.5, r"\b(?:improve|better|faster|slow|sluggish|lag\w*|cheap|weak|generic|boring|dull|flat|ugly|polish|optimi[sz]e|reduce|cut|lower|smoother|nicer|professional|too (?:many|much|fast|slow|long|expensive|big|small)|feels?|looks? (?:like|cheap|generic|plastic|fake|amateur|bad|old)|takes (?:\w+ )?(?:forever|ages|long|\d+)|costs?|bill|spending|bring (?:that|it|this) down|hardly|anymore|boring|quit|stop (?:playing|reading|watching)|sounds? like)\b"),
    ("build", 2, r"\b(?:build|create|make|develop|code|implement|add|(?:need|want|like) (?:a|an|it to|something|to make)|make something|something that|app|application|website|site|game|bot|dashboard|banan[ai] (?:hai|h)|banao)\b"),
)
AREA_WORDS = {
    "gaming": r"\b(?:game|games|enemy|enemies|player|level|boss|combat|jump|godot|unity|unreal|npc|multiplayer|sprite|puzzle|ludo|engine)\b",
    "creative": r"\b(?:video|film|movie|image|photo|music|song|voice|camera|shot|scene|trailer|reel|animation|character|cinematic|podcast|recordings?|album|cover art|illustration|posters?|pictures?|story|logo)\b",
    "design": r"\b(?:ui|ux|interface|layout|font|fonts|colou?rs?|landing page|button|buttons|screen|look|looks|logo|accessib\w+|dark mode|eyesight|pages?)\b",
    "ai-agents": r"\b(?:ai|agent|agents|llm|prompt|prompts|claude|codex|cursor|chatgpt|gpt|tokens?|mcp|copilot|ollama|local model|chatbot|rag|assistant|chat|model)\b",
    "data-research": r"\b(?:data|dataset|csv|excel|spreadsheet|sheet|survey|sensor|graph|totals|chart|scrap\w+|statistics|research|papers?|stock prices?|analy\w+|forecast|predict)\b",
    "security": r"\b(?:secur\w*|hack\w*|password|passwords|login|leak\w*|attack|vulnerab\w*|privacy|safe|encrypt\w*|phishing)\b",
    "business": r"\b(?:customers?|invoice\w*|warehouse|stock|orders?|refunds?|payroll|bank|sales|investors?|sell|selling|pricing|startup|company|clients?|shop|store|payments?|revenue|subscription)\b",
    "marketing": r"\b(?:marketing|viewers|followers|instagram|tiktok|seo|newsletter|advert\w*|ads?|campaign|views|reels?|shorts)\b",
    "productivity": r"\b(?:notes?|calendar|to.?do|meetings?|organi[sz]e|reminders?|email|inbox|automate|schedule)\b",
    "education": r"\b(?:student|students|teach\w*|classroom|lesson|homework|exam|school|learn|course|kids)\b",
    "development": r"\b(?:code|app|application|website|sites?|front.?end|tool|browser|jquery|payroll script|laptop|docker|api|server|database|bug|deploy\w*|script|library|framework|tests?|backend|frontend|repo|program|software|endpoint|python|javascript|react|flutter)\b",
}
# Technologies by family. Two families in one project are fine for separate programs, but a library must fit one that is there.
FAMILY = {
    "javascript": ("JavaScript", "TypeScript", "React", "Next.js", "Vue", "Svelte", "React Native", "Expo", "Node.js", "Angular", "three.js", "Tailwind CSS", "Electron", "Astro", "jQuery"),
    "dart": ("Flutter", "Dart"), "python": ("Python", "Django", "FastAPI", "Flask", "PyTorch", "Pandas", "SQLAlchemy"), "rust": ("Rust", "Bevy", "Tauri"), "go": ("Go", "Golang"),
    "apple": ("Swift", "SwiftUI", "Xcode", "iOS"), "jvm": ("Kotlin", "Java", "Android", "Spring"), "php": ("PHP", "Laravel", "WordPress"), "ruby": ("Ruby", "Rails"),
    "dotnet": ("C#", ".NET"), "unity": ("Unity",), "godot": ("Godot", "GDScript"), "unreal": ("Unreal Engine", "Unreal"),
}
FAMILY_OF = {name.lower(): fam for fam, names in FAMILY.items() for name in names}
OTHERS = ("macOS", "Windows", "Linux", "Raspberry Pi", "Arduino", "Ubuntu", "iOS", "Blender", "Supabase", "PostgreSQL", "Postgres", "MySQL", "SQLite", "Firebase", "Shopify", "Figma", "Excel", "Google Sheets", "Docker", "Kubernetes",
          "Ollama", "LM Studio", "ComfyUI", "Claude Code", "Codex", "Cursor", "VS Code", "MacBook", "ESP32", "Notion", "Premiere", "DaVinci Resolve", "After Effects", "CapCut", "Roblox")
AMBIGUOUS = {"Go", "Expo", "Swift", "Rust", "Cursor", "Notion", "Java"}  # Also normal words, so they need a capital letter.
LANGUAGE_FAMILY = {"dart": "dart", "python": "python", "typescript": "javascript", "javascript": "javascript", "rust": "rust", "go": "go", "swift": "apple", "kotlin": "jvm", "java": "jvm", "php": "php",
                   "ruby": "ruby", "gdscript": "godot"}
METHOD = {"fix": "harness.debug", "improve": "harness.optimize", "build": "harness.build", "create": "harness.create", "modernize": "harness.modernize", "review": "harness.review",
          "choose": "harness.research", "learn": "harness.discover"}
CODE_INTENTS = ("fix", "improve", "build", "modernize", "review")
ROLES = {  # role: (types, most to keep)
    "techniques": (("technique",), 3), "guides": (("migration-guide",), 2), "skills": (("skill",), 1), "tools": (("library", "framework", "tool", "repository", "mcp-server"), 2),
    "models_and_data": (("model", "dataset"), 1), "prompts": (("prompt",), 1), "setups": (("setup",), 1)}
WANTS = {"fix": ("techniques", "skills"), "improve": ("techniques", "skills", "tools"), "build": ("techniques", "skills", "tools"),
         "create": ("techniques", "skills", "prompts", "tools", "models_and_data"), "modernize": ("guides", "skills"), "review": ("skills", "techniques"),
         "choose": ("tools", "models_and_data", "setups"), "learn": ("techniques",), "setup": ("setups", "tools", "models_and_data")}
VAGUE = set(tokens("open source software free offline online local library tool app system service project"))  # true of half the registry
AVOID = re.compile(r"\b(?:without(?: using)?|avoid(?:ing)?|(?:do not|don'?t|dont|not|never) (?:want(?: to use)?|use|need|like)|rather not use|instead of|anything but|except|no more|not a|no)\s+"
                   r"((?:(?!because\b|since\b|but\b|and\b|so\b|please\b|as\b|if\b|when\b|which\b)[\w.#+/'-]+\s*){1,5})", re.I)
NOT_AVOIDED = re.compile(r"^(?:idea|clue|weight|one|matter|longer|problem|worries|luck|sense|way|know|sure|experience|time|it|this|that|to|any idea)\b", re.I)

PROMISED_ABSENT = re.compile(r"\b(?:without|no|not|never|instead of)\b[^.,;:]*", re.I)


def understand(request, technologies=(), meaning=None):
    """Intent, area, technologies and limits.

    An assistant understands a request far better than word rules do, so `meaning` from the host wins.
    The rules are for people who type in a terminal."""
    meaning = meaning or {}
    text = " ".join(str(request).split())[:1200]
    low = text.lower().replace("\u2019", "'")
    best = [(len(set(m.group(0) for m in re.finditer(rx, low))) ** 0.5 * weight, -pos, name) for pos, (name, weight, rx) in enumerate(INTENTS) if re.search(rx, low)]
    intent = max(best)[2] if best else "learn" if low.endswith("?") else "build" if re.match(r"(?:please |can you |i want (?:to|my \w+ to) )?(?:let|get|give|turn|automate|track|collect|connect|send|put|allow)\b", low) else "improve"
    avoid = []
    for m in AVOID.finditer(text):
        phrase = re.sub(r"^(?:to use|to|any|a|an|the|another|more)\s+", "", m.group(1).strip(" .,'"), flags=re.I)
        if phrase and not NOT_AVOIDED.match(phrase):
            avoid.append(phrase)
    kept = AVOID.sub(" ", text)
    named = [t for t in sorted({n for names in FAMILY.values() for n in names} | set(OTHERS), key=lambda n: (-len(n), n))
             if re.search(r"(?<![\w.])%s(?![\w#+])" % re.escape(t), kept, 0 if t in AMBIGUOUS else re.I)]
    named = [t for t in named if not any(t != o and re.search(r"\b%s\b" % re.escape(t), o, re.I) for o in named)]
    used = [t["name"] for t in technologies]
    ram = re.search(r"\b(\d{1,3}) ?gb\b(?: (?:of )?(?:ram|memory|unified))?", low)
    if meaning.get("intent") in METHOD or meaning.get("intent") == "setup":
        intent = meaning["intent"]
    areas = [a for a in meaning["areas"] if a in AREA_WORDS] if "areas" in meaning else sorted(a for a, rx in AREA_WORDS.items() if re.search(rx, low))
    avoid += [a for a in meaning.get("avoid") or [] if a not in avoid]
    return {"intent": intent, "video": bool(re.search(r"\b(?:video|film|movie|reels?|trailer|cinematic|shorts)\b", low)), "areas": areas, "technologies": named + [t for t in used if t not in named], "avoid": avoid,
            "offline": bool(re.search(r"\b(?:offline|no internet|never allowed on the internet|keeps everything on my|without (?:the )?(?:internet|wifi|a? ?network|a? ?connection)|air.?gapped|(?:stays?|keep\w*|run\w*) (?:\w+ ){0,4}(?:on my (?:own )?(?:machine|computer|laptop|mac|pc)|local(?:ly)?))\b", low)),
            "free": bool(re.search(r"\b(?:free|no budget|zero budget|no money|without paying|can'?t (?:afford|pay)|no subscriptions?|open.?source only|muft)\b", low)) and not re.search(r"\bfree (?:time|space)\b", low),
            "memory_gb": int(ram.group(1)) if ram else None, "terms": [str(t) for t in meaning.get("terms") or []][:8], "from_host": bool(meaning)}


def _families(names):
    return {FAMILY_OF[n.lower()] for n in names if n.lower() in FAMILY_OF}


def unfit(r, facts, installed=()):
    """Why an entry does not suit this request, or None. Silence means unknown, not proven to fit."""
    about = [r["name"], r["summary"], r.get("language") or "", r.get("repo") or ""] + list(r.get("aliases") or [])
    words = set(tokens(" ".join(PROMISED_ABSENT.sub(" ", a) for a in about)))  # "Practice without a timer" suits someone who wants no timer.
    for phrase in facts["avoid"]:
        want = set(tokens(phrase))
        if want and want <= words:
            return "You asked to avoid '%s'" % phrase
    if r.get("status", "active") != "active":
        return "It is %s upstream" % r["status"]
    if facts["offline"] and r.get("offline") is False:
        return "It needs a network"
    if facts["free"] and r.get("cost") == "paid":
        return "It costs money"
    have = _families(facts["technologies"])
    if have and r["type"] in ("library", "framework", "migration-guide"):
        named = _families([n for n in FAMILY_OF if re.search(r"(?<![\w.])%s(?![\w#+])" % re.escape(n), (r["name"] + " " + r["summary"] + " " + str(r.get("technology", ""))).lower())])
        language = LANGUAGE_FAMILY.get(str(r.get("language", "")).lower())
        made_for = named or ({language} if language and language not in ("rust", "go") else set())  # Rust and Go are often only the inside of a tool for others.
        if made_for and not made_for & have:
            return "It is made for %s, and this work uses %s" % (", ".join(sorted(made_for)), ", ".join(sorted(have)))
    return None


def _names(index, h, term, facts):
    """Does an entry answer a professional term? The assistant spells well, so guessed spellings do not count."""
    r, want = index.resources[h["id"]], set(index.parse(term)[0]) - VAGUE
    if h["notes"] or h["confidence"] == "weak" or not want:
        return False
    phrase = h["why"][0].startswith("Matches the phrase")
    named = {t for words, _ in index.phrases[r["id"]] for t in words} & want
    if r["category"] not in facts["areas"]:
        return phrase and len(named) > 1
    return phrase and (len(named) > 1 or len(want) == 1) or len(named) > 1 and h["confidence"] == "strong"


def _relevant(h, r, facts, words):
    """A shared word is not enough. The entry must come from the right field or match a whole phrase."""
    why = (h.get("why") or [""])[0]
    if why.startswith(("Used in step", "Found ", "A known change", "Fits '")):
        return True
    if facts["terms"]:  # The words of the request itself count only as a whole phrase in the right field.
        return why.startswith("Matches the phrase") and h["confidence"] != "weak" and r["category"] in facts["areas"]
    if words < 2:
        return why.startswith(("name:", "Exact")) and r["category"] in (facts["areas"] or [r["category"]])
    if facts["areas"] and r["category"] not in facts["areas"]:
        return why.startswith("Matches the phrase") and h["confidence"] == "strong"
    return bool(facts["areas"]) or why.startswith("Matches the phrase")


def _brief(r, reason):
    out = {"id": r["id"], "type": r["type"], "name": r["name"], "summary": r["summary"], "reason": reason, "checked": r.get("verification_status", "unverified")}
    if link(r):
        out["url"] = link(r)
    return out


def _overlap(index, r, chosen):
    for c in chosen:
        for a, b in ((r, c), (c, r)):
            rel = a.get("relations") or {}
            if b["id"] in rel.get("conflicts_with", []):
                return "It conflicts with %s" % c["name"]
            if b["id"] in rel.get("alternative_to", []) + rel.get("replaces", []):
                return "It does the same job as %s" % c["name"]
    return None


def candidates(index, request, meaning, project=None, most=8, exclude_categories=(), exclude_types=()):
    """Entries that might help, for the assistant to choose from. Matching words finds the field, but not the problem."""
    facts = understand(request, (project or {}).get("technologies", ()), meaning)
    hide = {"exclude_categories": tuple(exclude_categories), "exclude_types": tuple(exclude_types)}
    if "areas" in meaning and not facts["areas"]:
        return []
    types = ("workflow",) + tuple(t for ts, _ in ROLES.values() for t in ts)
    best = {}
    for query in facts["terms"] + [request]:
        want = set(index.parse(query)[0]) - VAGUE
        for place, h in enumerate(index.search(query, limit=4, types=types, **hide)):
            r = index.resources[h["id"]]
            named = len({t for words, _ in index.phrases[r["id"]] for t in words} & want)
            near = r["category"] in facts["areas"]
            called = len(want) == 1 and h["confidence"] == "strong" and set(index.parse(r["name"])[0]) == want  # Asked for by name, whatever its field.
            if not named or unfit(r, facts) or not near and not called and (named < 2 or h["confidence"] != "strong") or query == request and h["confidence"] == "weak":
                continue
            rank = ({"strong": 0, "partial": 1, "weak": 2}[h["confidence"]], -min(named, 2), place)
            best[r["id"]] = min(best.get(r["id"], rank), rank)
    rows = [index.resources[i] for i in sorted(best, key=lambda i: (best[i], i))[:most]]
    return [dict({k: r[k] for k in ("id", "type", "name", "summary")}, **({"limit": r["limitations"][0]} if r.get("limitations") else {})) for r in rows]


def compose(index, request, project=None, budget="balanced", meaning=None, exclude_categories=(), exclude_types=(), keep=None):
    """The smallest useful combination for a request, with reasons, steps, permissions and checks.

    With `keep`, the assistant has chosen the helpers itself, and TOMO adds none."""
    facts = understand(request, (project or {}).get("technologies", ()), meaning)
    room = BUDGETS.get(budget, budget if isinstance(budget, int) else BUDGETS["balanced"])
    hide = {"exclude_categories": tuple(exclude_categories), "exclude_types": tuple(exclude_types)}
    if facts["from_host"] and "areas" in meaning and not facts["areas"]:
        return {"request": request, "state": "no_match", "understood": facts, "selected": {}, "rejected": [], "executed": False, "message": "This is outside the fields that TOMO covers. Work without it."}
    allowed = lambda r: r["category"] not in exclude_categories and r["type"] not in exclude_types
    # Professional terms from the host find more than the words of a complaint, so they come first.
    facts["chosen"] = keep is not None
    groups = index.plan(request, per_group=5, **hide) if keep is None else {"approach": [{"id": i, "type": "workflow"} for i in keep if index.resources[i]["type"] == "workflow"]}
    flow = next((index.resources[h["id"]] for h in groups.get("approach", []) if h["type"] == "workflow"), None)
    if flow and keep is None and (facts["intent"] not in ("build", "create", "setup") or unfit(flow, facts) or facts["areas"] and flow["category"] not in facts["areas"]):
        flow = None  # A workflow builds something new. It would mislead a repair or a question.
    chosen, rejected, picked = [], [], {}
    words = len(index.parse(request)[0]) if not facts["terms"] else 2
    installed = {k["id"]: k for k in (project or {}).get("known_packages", [])}
    for r in [index.resources[i] for i in keep or []]:
        role = next((role for role, (types, _) in ROLES.items() if r["type"] in types), None)
        problem = unfit(r, facts) or _overlap(index, r, chosen)
        if problem:
            rejected.append({"id": r["id"], "name": r["name"], "reason": problem})
        elif role and allowed(r):
            picked.setdefault(role, []).append(_brief(r, "Chosen by the assistant"))
            chosen.append(r)
    for role in WANTS[facts["intent"]] if keep is None else ():
        types, most = ROLES[role]
        found = {}
        for query in facts["terms"]:
            for h in index.search(query, limit=3, types=types, **hide):
                if _names(index, h, query, facts):
                    found.setdefault(h["id"], dict(h, why=["Fits '%s'" % query]))
        for hits in groups.values():
            for h in hits:
                if h["type"] in types and (flow or not (h.get("why") or [""])[0].startswith("Used in step")):
                    found.setdefault(h["id"], h)
        for h in index.search(request, limit=6, types=types, **hide):
            if h["confidence"] != "weak":
                found.setdefault(h["id"], h)
        if role == "guides":
            for g in (project or {}).get("old_patterns", []):
                r = index.resources[g["guide"]]
                found[r["id"]] = {"id": r["id"], "confidence": "strong", "why": ["Found %d times in the project, for example %s" % (g["count"], g["places"][0])]}
            for t in facts["technologies"]:
                for g in index.current(t):
                    found.setdefault(g["id"], {"id": g["id"], "confidence": "partial", "why": ["A known change in %s" % t]})
        rank = {"strong": 0, "partial": 1, "weak": 2}
        ordered = sorted(found.values(), key=lambda h: (h["id"] not in installed, rank[h["confidence"]]))
        for h in ordered:
            r = index.resources[h["id"]]
            if not allowed(r) or r["id"] not in installed and not _relevant(h, r, facts, words):
                continue
            problem = unfit(r, facts) or _overlap(index, r, chosen)
            if not problem and len(picked.get(role, [])) >= most:
                continue  # Not needed. Listing every spare result would only cost attention.
            if problem:
                rejected.append({"id": r["id"], "name": r["name"], "reason": problem})
                continue
            reason = "Already in the project (%s)" % installed[r["id"]]["installed"] if r["id"] in installed else (h.get("why") or ["Fits the request"])[0]
            picked.setdefault(role, []).append(_brief(r, reason))
            chosen.append(r)
    helpful = [i for role, items in picked.items() for i in items if keep or role != "tools" or facts["intent"] in ("choose", "build", "setup", "improve", "create")]
    if not flow and not helpful and not (project or {}).get("old_patterns"):
        return {"request": request, "state": "no_match", "understood": facts, "selected": {}, "rejected": rejected[:5], "executed": False,
                "message": ("Say what the project is, or let TOMO read it: tomo harness compose \"...\" --project FOLDER. " if not facts["areas"] and not project else "") + "TOMO has nothing that clearly fits. Work without it, and do not invent an entry."}
    method = flow or _method(index, facts, allowed)
    steps, checks = [], []
    for stage in (method or {}).get("stages", []):
        steps.append({k: v for k, v in (("name", stage["name"]), ("do", stage["do"]), ("check", stage.get("check"))) if v})
    for r in chosen:
        if r["type"] == "technique":
            checks += [{"about": r["name"], "text": c} for c in (r.get("checks") or [])[:1]]
    checks += [{"about": method["name"], "text": c} for c in (method or {}).get("done_when", [])[:2]]
    if project and facts["intent"] in CODE_INTENTS:
        checks.append({"about": "Project", "text": "The project's own tests pass, or the report says why they could not run."})
    if facts["intent"] == "setup":
        checks = [{"about": "Setup", "text": "Each installed part was started once on this computer, and its real output is shown."},
                  {"about": "Setup", "text": "One small real task was finished with the whole setup."}] + checks
    if not checks:
        checks = [{"about": s["name"], "text": s["check"]} for s in steps if s.get("check")][:3] or [{"about": "Request", "text": "The result was compared with the request, and the report says what was not tested."}]
    checks = [dict(c, id="c%d" % n) for n, c in enumerate(checks[:5], 1)]
    permissions = ["Install or connect %s" % r["name"] for r in chosen if r["type"] in ("library", "framework", "tool", "mcp-server", "repository") and r["id"] not in installed]
    for r in chosen:
        permissions += (r.get("integration") or {}).get("permissions", [])
    permissions += (method or {}).get("approval", [])[:4]
    needs_choice = [p for p in permissions if p.startswith("Install or connect")]
    external = [] if facts["intent"] not in CODE_INTENTS or not ("development" in facts["areas"] or project) or {"gaming", "creative"} & set(facts["areas"]) else [
        dict(_brief(r, "A complete way of working. Use it instead of the method above, not together with it"), level=r["integration"]["level"])
        for r in sorted(index.resources.values(), key=lambda r: r["id"])
        if (r.get("integration") or {}).get("kind") == "workflow-system" and facts["intent"] in r["integration"].get("fits", []) and allowed(r) and not unfit(r, facts)][:2]
    out = {"request": request, "state": "awaiting_permission" if needs_choice else "ready", "understood": facts, "method": _brief(method, "Matches the goal" if flow else "The usual method to %s something" % facts["intent"]) if method else None,
           "selected": picked, "rejected": rejected[:5], "alternatives": external, "steps": steps, "permissions": list(dict.fromkeys(permissions))[:8], "checks": checks,
           "stop_when": (method or {}).get("stop_when", [])[:3] or ["Stop after two failed attempts at the same problem and report what is open."],
           "limits": _limits(chosen, project), "executed": False}
    out["plan_id"] = hashlib.sha256(json.dumps([request, checks], sort_keys=True).encode()).hexdigest()[:12]
    # Keep the plan within its budget: spare parts go first, the method and the checks never.
    out["instructions"] = instructions(out)
    for key in ("alternatives", "rejected", "models_and_data", "prompts", "tools", "skills"):
        if estimate_tokens(out["instructions"]) <= room:
            break
        if key in out["selected"]:
            out["selected"].pop(key)
        elif key in out:
            out[key] = []
        out.setdefault("left_out", []).append(key)
        out["instructions"] = instructions(out)
    out["estimated_tokens"] = estimate_tokens(out["instructions"])
    return out


def _method(index, facts, allowed):
    areas = facts["areas"]
    rid = METHOD.get(facts["intent"])
    if facts["intent"] in ("improve", "build") and "gaming" in areas:
        rid = "harness.game-development"
    elif facts["intent"] == "improve" and "design" in areas:
        rid = "harness.design"
    elif facts["intent"] == "create" and facts["video"]:
        rid = "harness.video-production"
    r = index.resources.get(rid) if rid else None
    return r if r and allowed(r) else None


def _limits(chosen, project):
    out = ["TOMO has not tested these helpers"] if chosen and not any(r.get("verification_status") == "tested" for r in chosen) else []
    out += ["%s: %s" % (r["name"], r["limitations"][0].rstrip(".")) for r in chosen if r.get("limitations")][:3]
    if not project:
        out.append("No project was inspected, so versions and installed packages are unknown")
    return out


def instructions(p):
    """The plan as short text for the assistant that will do the work."""
    lines = ["Goal: " + p["request"], "Kind of work: " + p["understood"]["intent"]]
    if p["understood"]["technologies"]:
        lines.append("Uses: " + ", ".join(p["understood"]["technologies"][:8]))
    if p["understood"]["avoid"]:
        lines.append("Avoid: " + "; ".join(p["understood"]["avoid"]))
    if p.get("method"):
        lines += ["", "Method: %s (%s)" % (p["method"]["name"], p["method"]["id"])]
    lines += ["%d. %s: %s" % (n, s["name"], s["do"]) for n, s in enumerate(p.get("steps") or [], 1)]
    if p["selected"]:
        lines += ["", ("Helpers. " if p["understood"]["chosen"] else "Helpers. They were matched by words, so drop any that does not fit. ") + "Load one with its id only when a step needs it:"]
        lines += ["- %s (%s): %s" % (i["name"], i["id"], i["summary"]) for items in p["selected"].values() for i in items]
    if p.get("rejected"):
        lines += ["", "Left out:"] + ["- %s: %s" % (r["name"], r["reason"]) for r in p["rejected"][:3]]
    if p.get("alternatives"):
        lines += ["", "Other ways of working. Pick one instead of the method, never both:"] + ["- %s: %s" % (a["name"], a["url"]) for a in p["alternatives"]]
    if p.get("permissions"):
        lines += ["", "Ask the user before you:"] + ["- " + x for x in p["permissions"]]
    lines += ["", "Done only when each check has evidence:"] + ["- [%s] %s: %s" % (c["id"], c["about"], c["text"]) for c in p["checks"]]
    lines += ["", "Stop: " + " ".join(p["stop_when"])]
    if p.get("limits"):
        lines += ["Known limits: " + ". ".join(p["limits"]) + "."]
    return "\n".join(lines)


def check(checks, evidence):
    """Decide the state of the work from the evidence. A pass without evidence does not count."""
    rows = []
    for c in checks:
        e = evidence.get(c["id"])
        proof = str((e or {}).get("evidence") or "").strip() if isinstance(e, dict) else ""
        if not isinstance(e, dict) or not isinstance(e.get("passed"), bool):
            state, why = "open", "Nothing was reported"
        elif e["passed"] and len(proof) < 8:
            state, why = "open", "It is reported as passed, but without evidence. Say what was run or seen"
        else:
            state, why = "passed" if e["passed"] else "failed", proof or "No detail was given"
        rows.append({"id": c["id"], "text": c["text"], "state": state, "detail": why[:300]})
    unknown = sorted(set(evidence) - {c["id"] for c in checks})
    state = "failed" if any(r["state"] == "failed" for r in rows) else "completed" if rows and all(r["state"] == "passed" for r in rows) else "validating"
    todo = [r for r in rows if r["state"] != "passed"]
    return {"state": state, "checks": rows, "unknown": unknown, "next": ["%s: %s" % ("Fix" if r["state"] == "failed" else "Check", r["text"]) for r in todo],
            "note": "TOMO judges only what was reported. It did not run or see the work."}


def compare(index, ids):
    """Facts about several entries side by side. Missing facts stay unknown."""
    rows = []
    for rid in ids:
        r = index.resources[rid]
        i = r.get("integration") or {}
        rows.append({"id": rid, "name": r["name"], "type": r["type"], "summary": r["summary"], "license": r.get("license", "unknown"), "last_push": r.get("last_push", "unknown"), "checked": r.get("verification_status", "unverified"),
                     "integration": i.get("level", "reference"), "capabilities": i.get("capabilities", []), "permissions": i.get("permissions", r.get("permissions", [])), "limitations": r.get("limitations", []), "url": link(r)})
    shared = set(rows[0]["capabilities"]).intersection(*[r["capabilities"] for r in rows[1:]]) if rows else set()
    return {"rows": rows, "overlap": sorted(shared), "compatibility": index.compatibility(ids)}
