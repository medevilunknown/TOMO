# Generated copy of src/tomo/engine.py. Edit that file and run `tomo build`.
"""Local search over the compiled TOMO registry.

Standard library only, Python 3.9+. This file is copied unchanged into
skills/tomo/ by `tomo build`, so the skill folder works on its own.
Everything it returns is data. Nothing here runs or installs a resource.
"""
import difflib
import json
import math
import re
from collections import Counter, defaultdict, deque
from pathlib import Path

FIELDS = {"name": 6.0, "aliases": 5.0, "use_when": 3.0, "tags": 2.5, "summary": 2.0,
          "subcategory": 1.5, "category": 1.0, "problem": 1.0, "compatible_with": 1.0}
STOP = set("""a an the and or but of to in on at by for from with without into over under as is are was were be been
being am do does did doing have has had having it its this that these those there here i me my mine we us our you
your he she they them their what which who how when where why can could should would will shall may might must not no
so if then than too very just also more most some any all each get gets got getting make makes making made want wants
need needs help helps please find show give tell suggest recommend using use used like feel feels look looks thing
things something about only while during same stays stay keep keeps keeping up out one new good best better way let
lets go going create creating build building app apps when after before me for
mera meri mere hai hain ho raha rahi rahe ka ki ke ko se mein main ye yeh wo woh aur kya kaise chahiye karna karo kar
kuch bahut thoda wala wali wale liye""".split())
# Words that say what kind of answer is wanted rather than what it is about.
KIND_WORDS = {
    "library": ("library", "framework"), "framework": ("framework", "library"), "tool": ("tool", "library"),
    "skill": ("skill",), "harness": ("harness",), "playbook": ("harness",), "repo": ("repository", "tool", "library", "framework"),
    "repository": ("repository", "tool", "library", "framework"), "model": ("model",), "dataset": ("dataset",),
    "setup": ("setup",), "prompt": ("prompt",), "workflow": ("workflow",), "mcp": ("mcp-server",),
    "paper": ("research-paper",), "collection": ("collection",), "term": ("terminology", "technique"), "technique": ("technique",),
}
WORD = re.compile(r"[^\W_]+(?:\+\+|#)?", re.UNICODE)
# "5 km" is a distance. Without this, the 5 would match version numbers in names.
DISTANCE = re.compile(r"\b[0-9]+(?:[.,][0-9]+)? *(?:km|kilomet(?:er|re)s?|miles?)\b", re.ASCII)
BUDGETS = {"minimal": 500, "balanced": 1500, "deep": 6000}


def stem(word):
    """Small, predictable suffix stripping. The explorer has the same rules in JavaScript."""
    if word in ("booking", "bookings"):  # an appointment, not a book
        return "booking"
    if len(word) > 4 and word.endswith("ies"):
        return word[:-3] + "y"
    if len(word) > 5 and word.endswith("ing"):
        word = word[:-3]
        if len(word) > 3 and word[-1] == word[-2] and word[-1] not in "ls":
            word = word[:-1]
    elif len(word) > 4 and word.endswith("ed"):
        word = word[:-2]
        if len(word) > 3 and word[-1] == word[-2] and word[-1] not in "ls":
            word = word[:-1]
    elif len(word) > 4 and word.endswith(("sses", "shes", "ches", "xes")):
        word = word[:-2]
    elif len(word) > 3 and word.endswith("s") and not word.endswith(("ss", "us", "is")):
        word = word[:-1]
    if len(word) > 4 and word.endswith("e"):
        word = word[:-1]
    return word


def tokens(text):
    return [stem(w) for w in WORD.findall(str(text).lower())]


def confidence(words, matched, coverage, phrase):
    """How far to trust a result. One shared word in a long question says little, so it stays weak."""
    if phrase and coverage >= 0.45 or coverage >= 0.6 and (matched > 1 or words == 1):
        return "strong"
    return "partial" if coverage >= 0.45 and matched > 1 or words < 3 and coverage >= 0.6 or coverage >= 0.3 and matched > 2 else "weak"


STOP_STEMS = {stem(w) for w in STOP}


def as_text(value):
    if isinstance(value, dict):
        return " ".join(as_text(v) for v in value.values())
    if isinstance(value, (list, tuple)):
        return " ".join(as_text(v) for v in value)
    return "" if value is None else str(value)


def data_dir():
    """The compiled index: beside this file in the skill, or in the repository or wheel."""
    here = Path(__file__).resolve().parent
    for candidate in (here / "index", here.parent.parent / "skills" / "tomo" / "index", here / "_data" / "skills" / "tomo" / "index"):
        if (candidate / "resources.jsonl").is_file():
            return candidate
    raise FileNotFoundError("The TOMO index is missing. In a clone, run: python -m tomo build")


def estimate_tokens(text):
    """Rough planning figure (4 characters per token). Not a model tokenizer."""
    return (len(text) + 3) // 4

PICTURE = re.compile(r"\b(?:images?|pictures?|photos?|posters?|portraits?|selfie|videos?|films?|movies?|reels?|clips?|trailers?|shots?|covers?|wallpapers?|illustrations?|midjourney|thumbnails?|adverts?|ads?|commercials?)\b", re.I)
BUILD = re.compile(r"\b(?:games?|unity|unreal|godot|engine|websites?|sites?|webpages?|pages?|apps?|ui|interface|three\.?js|webgl|buttons?|menus?|level|code|dashboard)\b", re.I)
CLEAR, GUESS = 16, 8  # translate() is sure from the first score on, and only asks from the second. About 4 in 100 questions about other things reach the first.
HEARD = 0.5  # How hard a half-said search phrase is discounted. 0 is not at all.


class Index:
    def __init__(self, resources, synonyms=None):
        self.resources = {r["id"]: r for r in resources}
        self.words = synonyms or {}
        self._told = None  # The translator's own small index, built when it is first needed.
        self.synonyms = {tuple(tokens(k)): [stem(t) for t in str(v).lower().split()] for k, v in (synonyms or {}).items()}
        self.weights, self.where, self.phrases = {}, {}, {}
        df = Counter()
        for rid, r in self.resources.items():
            w, where = defaultdict(float), defaultdict(set)
            for field, boost in FIELDS.items():
                value = r.get(field)
                if not value:
                    continue
                for tok, n in Counter(tokens(as_text(value))).items():
                    if tok in STOP_STEMS:
                        continue
                    # Saturate repeats so long entries cannot win by repetition.
                    w[tok] += boost * n / (n + 0.6) * 1.6
                    where[tok].add(field)
            self.weights[rid], self.where[rid] = dict(w), where
            self.phrases[rid] = [(set(t for t in tokens(a) if t not in STOP_STEMS), a) for a in [r["name"]] + list(r.get("aliases") or [])]
            df.update(w.keys())
        n = max(1, len(self.resources))
        self.idf = {t: math.log(1 + (n - d + 0.5) / (d + 0.5)) for t, d in df.items()}
        self.norm = {rid: 1 / (0.75 + 0.25 * len(w) / 28) for rid, w in self.weights.items()}

    @classmethod
    def load(cls, folder=None, extra=()):
        folder = Path(folder) if folder else data_dir()
        with open(folder / "resources.jsonl", encoding="utf8") as fh:
            rows = [json.loads(line) for line in fh if line.strip()]
        syn = folder / "synonyms.json"
        words = json.loads(syn.read_text(encoding="utf8")) if syn.is_file() else {}
        return cls(rows + list(extra), words)

    # -- query understanding -------------------------------------------------
    def parse(self, query):
        """Return ({token: weight}, wanted types, notes about corrections, every token said)."""
        raw = tokens(DISTANCE.sub("km", str(query)[:600].lower()))
        out, notes, i = {}, [], 0
        while i < len(raw):
            hit = next((n for n in (3, 2, 1) if tuple(raw[i:i + n]) in self.synonyms and len(raw[i:i + n]) == n), 0)
            if hit:
                for t in self.synonyms[tuple(raw[i:i + hit])]:
                    out[t] = max(out.get(t, 0), 0.9)
                if hit == 1 and raw[i] in self.idf and raw[i] not in STOP_STEMS:
                    out[raw[i]] = 1.0
                i += hit
                continue
            if raw[i] not in STOP_STEMS:
                out[raw[i]] = 1.0
            i += 1
        kinds = {k for w in list(out) for k in KIND_WORDS.get(w, KIND_WORDS.get({"librari": "library", "harnes": "harness"}.get(w, w), ()))}
        said = set(out)  # phrases may contain kind words, as in "agent harness"
        content = {t: w for t, w in out.items() if t not in KIND_WORDS}
        if content:
            out = content
        final = {}
        for t, w in out.items():
            if t in self.idf or len(t) < 4:
                final[t] = max(final.get(t, 0), w)
                continue
            near = difflib.get_close_matches(t, [v for v in self.idf if v[0] == t[0] and abs(len(v) - len(t)) < 2], 99, 0.75)
            swapped = [v for v in near if sorted(v) == sorted(t)]  # "waek" is "weak" with two letters swapped, not "week".
            near = swapped or (near if len(t) > 4 else [])  # Short words have too many neighbours to guess: "rent" is not "rest".
            if near:
                final[near[0]] = max(final.get(near[0], 0), 0.7)
                notes.append("read '%s' as '%s'" % (t, near[0]))
            else:
                final[t] = w
        return final, kinds, notes, said | set(final)

    # -- search --------------------------------------------------------------
    def search(self, query, limit=5, **filters):
        query = str(query).strip()
        exact = self.resources.get(query)
        if exact and self._passes(exact, filters):
            return [self._hit(exact, 100.0, "exact", ["Exact identifier"], [])]
        q, kinds, notes, said = self.parse(query)
        if not q:
            if not any(v for v in filters.values()):
                return []
            rows = [r for r in self.resources.values() if self._passes(r, filters)]
            return [self._hit(r, 0.0, "browse", ["Matches the filters"], []) for r in sorted(rows, key=lambda r: r["name"].lower())[:limit]]
        unknown_idf = math.log(1 + len(self.resources))
        total = sum(self.idf.get(t, unknown_idf) * (w if w > 0.7 else 1.4) for t, w in q.items())  # 0.7 marks a guessed spelling
        scored = []
        for rid, w in self.weights.items():
            matched = [t for t in q if t in w]
            if not matched:
                continue
            r = self.resources[rid]
            if r["subcategory"] == "look" and filters.get("subcategory") != "look":
                continue  # Looks belong to translate(). Their everyday phrases would crowd out other answers.
            if not self._passes(r, filters):
                continue
            heard = self._heard(rid, matched)
            coverage = sum(self.idf[t] * q[t] * heard.get(t, 1) for t in matched) / total
            score = sum(self.idf[t] * q[t] * w[t] * heard.get(t, 1) for t in matched) * self.norm[rid] * (0.35 + coverage)
            phrase = None
            for words, text in self.phrases[rid]:
                if words and words <= said and (len(words) > 1 or len(q) == 1):
                    if phrase is None or len(words) > phrase[0]:
                        phrase = (len(words), text)
            if phrase:
                score *= 1.25 + 0.2 * min(phrase[0], 3)
            if kinds:
                score *= 1.7 if r["type"] in kinds else 0.8
            if r["type"] == "terminology" and not phrase and not kinds:
                score *= 0.75  # A word with its meaning helps less than something to use, unless people said its phrase.
            if r.get("status") in ("archived", "deprecated"):
                score *= 0.35
            scored.append((score, coverage, rid, matched, phrase))
        if not scored:
            return []
        top, hits = max(s[0] for s in scored), []
        # An entry whose name is the whole query comes first. Its score stays the same, so nothing else is cut off.
        scored.sort(key=lambda s: (self.phrases[s[2]][0][0] != said, -s[0], s[2]))
        for score, coverage, rid, matched, phrase in scored:
            if score < top * 0.3 or (coverage < 0.2 and not phrase):
                continue
            hits.append(self._hit(self.resources[rid], score, confidence(len(q), len(matched), coverage, phrase), self._why(rid, matched, phrase), notes))
            if len(hits) >= limit:
                break
        return hits

    def _heard(self, rid, matched):
        """Words found only in search phrases count by how much of one phrase was said. One everyday word out of four says little."""
        only = {t for t in matched if self.where[rid][t] == {"aliases"}}
        if not only:
            return {}
        best, found = {}, set(matched)
        for words, _ in self.phrases[rid][1:]:
            both = words & found
            for t in both & only:
                best[t] = max(best.get(t, 0), min(1, len(both) / min(len(words), 4)) ** HEARD)
        return best

    def _why(self, rid, matched, phrase):
        why = []
        if phrase:
            why.append("Matches the phrase '%s'" % phrase[1])
        fields = defaultdict(list)
        for t in matched:
            best = max(self.where[rid][t], key=lambda f: FIELDS[f])
            fields[best].append(t)
        label = {"name": "name", "aliases": "known phrases", "use_when": "when to use it", "tags": "tags",
                 "summary": "description", "problem": "problem", "compatible_with": "compatibility"}
        for f in sorted(fields, key=lambda f: -FIELDS[f]):
            why.append("%s: %s" % (label.get(f, f), ", ".join(sorted(fields[f]))))
        return why

    def _passes(self, r, f):
        for key, want in f.items():
            if want in (None, "", [], (), False):
                continue
            if key == "sayable":
                if not r.get("say"):
                    return False
            elif key == "types":
                if r["type"] not in want:
                    return False
            elif key == "has_repo":
                if not r.get("repo"):
                    return False
            elif key == "exclude_categories":
                if r.get("category") in want:
                    return False
            elif key == "exclude_types":
                if r["type"] in want:
                    return False
            elif key == "offline":
                if r.get("offline") is not True:
                    return False
            elif key == "license":
                if str(want).lower() not in str(r.get("license", "")).lower():
                    return False
            elif key == "works_with":
                pool = [str(x).lower() for x in (r.get("compatible_with") or []) + (r.get("platforms") or []) + [r.get("language") or ""]]
                if not any(str(want).lower() in p for p in pool):
                    return False
            else:
                field = {"verification": "verification_status"}.get(key, key)
                if str(r.get(field, "")).lower() != str(want).lower():
                    return False
        return True

    def _hit(self, r, score, confidence, why, notes):
        return {"id": r["id"], "type": r["type"], "name": r["name"], "summary": r["summary"], "category": r.get("category"),
                "score": round(score, 2), "confidence": confidence, "why": why, "notes": notes, "url": link(r),
                "license": r.get("license", "unknown"), "status": r.get("status", "active"),
                "verification_status": r.get("verification_status", "unverified"),
                "limitations": limitations(r), "alternatives": self.neighbors(r["id"], ("alternative_to", "replaces"))[:3],
                "requires_install": r["type"] in ("tool", "library", "framework", "mcp-server", "model")}

    # -- graph ---------------------------------------------------------------
    def edges(self):
        for rid, r in self.resources.items():
            for kind, targets in (r.get("relations") or {}).items():
                for t in targets:
                    yield rid, kind, t

    def neighbors(self, rid, kinds=None):
        out = []
        for a, kind, b in self.edges():
            other = b if a == rid else a if b == rid else None
            if other and (not kinds or kind in kinds) and other not in out:
                out.append(other)
        return out

    def related(self, rid, depth=1, limit=12):
        """Breadth-first relations with the path that explains each one."""
        if rid not in self.resources:
            return []
        links = defaultdict(list)
        for a, kind, b in self.edges():
            links[a].append((kind, b, "out"))
            links[b].append((kind, a, "in"))
        seen, out, queue = {rid}, [], deque([(rid, 0)])
        while queue:
            node, d = queue.popleft()
            if d >= depth:
                continue
            for kind, other, way in links[node]:
                if other in seen or other not in self.resources:
                    continue
                seen.add(other)
                o = self.resources[other]
                out.append({"id": other, "type": o["type"], "name": o["name"], "summary": o["summary"], "relation": kind,
                            "direction": way, "via": node, "distance": d + 1})
                queue.append((other, d + 1))
        return out[:limit]

    # -- broad goals ---------------------------------------------------------
    def plan(self, goal, per_group=3, exclude_categories=(), exclude_types=()):
        """Split a broad goal into parts and return a small set for each kind of help."""
        parts = [p.strip() for p in re.split(r"[,.;]|\band\b|\bwith\b|\bfor\b|\busing\b", str(goal), flags=re.I) if len(p.strip()) > 3]
        parts = [p for p in parts if len(self.parse(p)[0]) > 1]  # One word, such as "recipe", says too little on its own.
        groups = {"approach": ("workflow", "harness", "collection"), "techniques": ("technique", "terminology"),
                  "skills": ("skill",), "prompts": ("prompt",), "projects": ("framework", "library", "tool", "repository", "mcp-server"),
                  "models_and_data": ("model", "dataset"), "setups_and_guides": ("setup", "migration-guide")}
        out = {}
        for group, types in groups.items():
            types = [t for t in types if t not in exclude_types]
            if not types:
                continue
            ranked = {}
            for query, weight in [(goal, 1.0)] + [(p, 0.8) for p in parts[:8] if p != goal]:
                hits = self.search(query, limit=4, types=types, exclude_categories=exclude_categories)
                for pos, h in enumerate(hits):
                    if h["confidence"] == "weak" or h["status"] != "active":
                        continue
                    gain = weight / (pos + 1.5) * (1.5 if h["confidence"] == "strong" else 1)
                    if h["id"] in ranked:
                        ranked[h["id"]][0] += gain
                    else:
                        ranked[h["id"]] = [gain, dict(h, for_part=query)]
            chosen = [h for _, h in sorted(ranked.values(), key=lambda x: (-x[0], x[1]["id"]))[:per_group]]
            if chosen:
                out[group] = chosen
        # A matching workflow or harness names what its steps use. That finds help the words alone would miss.
        lead = next((self.resources[h["id"]] for h in out.get("approach", [])[:1] if h["type"] == "workflow"), None)
        if lead:  # Loose word matches would push the parts of the workflow out.
            out = {g: [h for h in hits if h["id"] == lead["id"] or g != "approach" and h["confidence"] == "strong" and h["for_part"] == goal][:1] for g, hits in out.items()}
        for stage in (lead or {}).get("stages", []):
            for rid in stage.get("use", []):
                r = self.resources.get(rid)
                group = next((g for g, types in groups.items() if r and r["type"] in types), None)
                if not group or r["type"] in exclude_types or r["category"] in exclude_categories or r["status"] != "active":
                    continue
                have = out.setdefault(group, [])
                if len(have) < per_group + 2 and rid not in [h["id"] for h in have]:
                    have.append(dict(self._hit(r, 0.0, "strong", ["Used in step '%s' of %s" % (stage["name"], lead["name"])], []), for_part=stage["name"]))
        return {g: hits for g, hits in out.items() if hits}

    # -- focused answers -------------------------------------------------------
    def explain(self, term):
        """The best technique or term for a word or description, with what to read next."""
        hits = self.search(term, limit=3, types=("terminology", "technique"))
        if not hits:
            return None
        r = self.resources[hits[0]["id"]]
        keep = ("id", "name", "summary", "problem", "why", "how", "avoid_when", "engines", "performance", "accessibility", "checks", "sources", "verification_status")
        return dict({k: r[k] for k in keep if r.get(k)}, confidence=hits[0]["confidence"], related=self.related(r["id"], limit=5),
                    also=[{"id": h["id"], "name": h["name"]} for h in hits[1:]])

    def _meant(self, wish):
        """Entries that people describe in words like these, best first: (score, id, sure). Long, rambling wishes are fine.

        A usual BM25 ranking over names, search phrases, summaries and `heard`, with only the entries that translate() can use."""
        if self._told is None:
            docs = {}
            for r in self.resources.values():
                if r.get("say") or r["subcategory"] == "look":
                    docs[r["id"]] = Counter(t for f in ("name", "aliases", "summary", "heard") for t in tokens(as_text(r.get(f))) if t not in STOP_STEMS)
            df = Counter(t for c in docs.values() for t in c)
            size = {i: sum(c.values()) for i, c in docs.items()}
            mean = sum(size.values()) / max(1, len(size))
            self._told = docs, {t: math.log(1 + (len(docs) - n + 0.5) / (n + 0.5)) for t, n in df.items()}, {i: 1.2 * (0.3 + 0.7 * n / mean) for i, n in size.items()}
        docs, idf, size = self._told
        said = sorted({t for t in tokens(wish) if t not in STOP_STEMS})
        total, out = sum(idf.get(t, math.log(1 + len(docs))) for t in said), []
        for i, c in docs.items():
            hit = [t for t in said if t in c]
            score = sum(idf[t] * c[t] * 2.2 / (c[t] + size[i]) for t in hit)
            share = sum(idf[t] for t in hit) / total if hit else 0
            sure = score >= CLEAR or score >= GUESS and share >= 0.6 or score >= GUESS / 2 and share > 0.99
            if sure or score >= GUESS:
                out.append((round(score, 6), i, sure))
        return sorted(out, key=lambda x: (-x[0], x[1]))

    def translate(self, wish, use=None, terms=(), most=8):
        """Everyday words in, professional words and one ready prompt out. `use` is "picture" (image and video tools) or "build" (games, apps, websites).

        Only the best word or a whole look goes into the prompt, because a wrong word makes the result worse. Others are listed as `maybe`.
        Without a clear match there is no prompt. `terms` are professional words that an assistant already thought of."""
        wish = " ".join(str(wish).split())[:600]
        given = [h["id"] for t in terms for h in self.search(t, limit=1, types=("terminology", "technique"), sayable=True) if h["confidence"] == "strong"]
        meant, look = self._meant(wish), None
        sure = bool(given or meant and meant[0][2])
        near = [i for s, i, _ in meant if s >= 0.75 * meant[0][0] and self.resources[i].get("say")][:4]
        if sure and not given:
            look = next((self.resources[i] for s, i, _ in meant if s >= 0.9 * meant[0][0] and self.resources[i]["subcategory"] == "look"), None)
        ids = given or (near[:1] if near and near[0] == meant[0][1] else []) + (look["items"] if look else []) if sure else []
        ids = list(dict.fromkeys(ids))
        if not ids and not near:
            return None
        if use not in ("picture", "build"):
            found = sorted((m.start(), k) for k, m in (("picture", PICTURE.search(wish)), ("build", BUILD.search(wish))) if m)
            first = self.resources[(ids or near)[0]]
            use = found[0][1] if found else "picture" if (look or first)["category"] == "creative" else "build"
            if use not in first["say"]:
                use = "build" if use == "picture" else "picture"  # The best word only makes sense in the other one.
        tell = lambda i: {"id": i, "name": self.resources[i]["name"], "means": self.resources[i]["say"].get("means") or self.resources[i]["summary"]}
        said = [dict(tell(i), say=self.resources[i]["say"][use]) for i in ids if use in self.resources[i]["say"]][:most]
        maybe = [tell(i) for i in near if i not in {w["id"] for w in said}][:3]
        return {"wish": wish, "sure": bool(said), "for": use, "look": look and {"id": look["id"], "name": look["name"]}, "words": said, "maybe": maybe, "prompt": say_it(wish, use, said) if said else None}

    def current(self, technology="", code="", query=""):
        """Migration guides for a technology or snippet. Never assumes which version is installed."""
        want, out = set(tokens(technology)), []
        for r in self.resources.values():
            if r["type"] != "migration-guide":
                continue
            found = [d for d in r.get("detect", []) if code and re.search(d, str(code)[:20000])]
            same = bool(want) and bool(want & set(tokens(r["technology"])))
            if found or (same and not code):
                out.append((not found, r["name"], r))
        if not out and (query or code or technology):
            out = [(True, h["name"], self.resources[h["id"]]) for h in self.search(query or technology or "", limit=3, types=("migration-guide",)) if h["confidence"] != "weak"]
        keep = ("id", "name", "technology", "previous", "current", "introduced", "deprecated", "requires_version", "risks", "rollback", "sources", "last_verified", "verification_status")
        return [dict({k: r[k] for k in keep if r.get(k)}, found_in_code=not miss) for miss, _, r in sorted(out, key=lambda x: x[:2])]

    def compatibility(self, ids, platform="", version=""):
        """What the registry knows about using resources together. Unknown stays unknown."""
        rows, missing = [self.resources[i] for i in ids if i in self.resources], [i for i in ids if i not in self.resources]
        problems, notes, chosen = [], [], {r["id"] for r in rows}
        for r in rows:
            rel = r.get("relations") or {}
            problems += ["%s conflicts with %s" % (r["name"], self.resources[t]["name"]) for t in rel.get("conflicts_with", []) if t in chosen]
            notes += ["%s and %s do similar work. You probably need one" % (r["name"], self.resources[t]["name"]) for t in rel.get("alternative_to", []) if t in chosen]
            notes += ["%s also needs %s" % (r["name"], self.resources[t]["name"]) for k in ("requires", "depends_on") for t in rel.get(k, []) if t not in chosen]
            if r.get("status") != "active":
                problems.append("%s is %s" % (r["name"], r["status"]))
            if str(r.get("license", "unknown")).lower() in ("unknown", "other"):
                notes.append("Check the license of %s by hand" % r["name"])
            if platform:
                pool = [str(x).lower() for x in (r.get("platforms") or []) + (r.get("compatible_with") or []) + [r.get("language") or ""]]
                known = any(platform.lower() in x or (x and x in platform.lower()) for x in pool)
                notes.append("%s: %s is %s" % (r["name"], platform, "listed" if known else "not listed. That means unknown, not incompatible"))
        if version:
            notes.append("TOMO does not store a version matrix. Compare %s with the upstream release notes" % version)
        return {"verdict": "conflict" if problems else "no known conflict", "problems": problems, "notes": notes, "missing": missing,
                "links": {r["id"]: link(r) for r in rows}}

    def generate(self, rid, values=None, version="detailed"):
        """Fill a prompt. The agent version adds working rules for tools and proof."""
        r = self.resources.get(rid)
        if not r or not r.get("prompt"):
            return None
        body = r["short_prompt"] if version == "short" and r.get("short_prompt") else r["prompt"]
        text, _ = fill(body, values)
        open_names = sorted(set(re.findall(r"\{\{\s*([a-z][a-z0-9_]*)\s*\}\}", body)) - {k for k, v in (values or {}).items() if v not in (None, "")})
        if version == "agent":
            text = text.rstrip() + "\n\nWorking rules:\n- Read the existing project first and keep its conventions.\n" + "".join("- %s\n" % c for c in r.get("constraints") or []) \
                + "- Ask before you spend money, publish, delete or install.\n- Check the result: " + " ".join(r.get("checks") or []) \
                + "\n- Stop after two failed repairs and report what is unverified."
        return {"id": rid, "name": r["name"], "version": version if version != "short" or r.get("short_prompt") else "detailed", "prompt": text.rstrip(), "missing": {k: (r.get("variables") or {}).get(k, "") for k in open_names},
                "output": r.get("output"), "checks": r.get("checks"), "failure_cases": r.get("failure_cases"), "follow_ups": r.get("follow_ups")}


def say_it(wish, use, words):
    """One prompt to paste. The person's own words stay first."""
    start = wish[:1].upper() + wish[1:].rstrip(" .")
    if use == "picture":
        return start + ". " + " ".join(w["say"] for w in words)
    return start + ".\n\nUse these techniques:\n" + "\n".join("- %s: %s" % (w["name"], w["say"]) for w in words) + \
        "\n\nThe wish itself comes first. Look at the project and use what it already offers. Leave out what does not suit it, and say why. Add one at a time, show the result, and check that it still runs smoothly."


def link(r):
    if r.get("url"):
        return r["url"]
    if r.get("repo"):
        return "https://github.com/" + r["repo"]
    sources = r.get("sources") or []
    return sources[0]["url"] if sources else None


def limitations(r):
    out = list(r.get("limitations") or [])
    out += ["Avoid when: " + a for a in (r.get("avoid_when") or [])[:2]]
    if r.get("status") == "archived":
        out.insert(0, "Archived upstream")
    if r.get("gated"):
        out.append("Access is gated on the Hub")
    if str(r.get("license", "unknown")).lower() in ("unknown", "other"):
        out.append("License needs a manual check")
    return out


def brief(hit):
    line = "%s [%s] %s: %s" % (hit["id"], hit["type"], hit["name"], hit["summary"])
    if hit.get("limitations"):
        line += " Note: " + hit["limitations"][0] + "."
    return line


def fit(items, budget, render=brief):
    """Keep whole items until the estimated token budget is reached. Always keeps the first."""
    limit = BUDGETS.get(budget, budget if isinstance(budget, int) else BUDGETS["balanced"])
    used, kept = 0, []
    for item in items:
        cost = estimate_tokens(render(item))
        if kept and used + cost > limit:
            break
        kept.append(item)
        used += cost
    return kept, used


def fill(body, values):
    """Fill {{name}} variables. Returns the text and the names that are still open."""
    values = {k: str(v) for k, v in (values or {}).items() if v not in (None, "")}
    text = re.sub(r"\{\{\s*([a-z][a-z0-9_]*)\s*\}\}", lambda m: values.get(m.group(1), m.group(0)), body)
    return text, sorted(set(re.findall(r"\{\{\s*([a-z][a-z0-9_]*)\s*\}\}", body)) - set(values))
