"""TOMO Scout: turn a link, file or note into a reviewed-by-a-person draft.

Everything that comes in is untrusted text. Scout never runs it, never follows
instructions in it and never publishes. The result is a draft in TOMO_HOME/drafts.
"""
import hashlib
import json
import re
import shutil
import subprocess
import time
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import parse_qs, quote, urlsplit

from . import net
from .config import home
from .engine import WORD, tokens
from .registry import SECRETS, SUSPICIOUS

REPO = re.compile(r"github\.com/([A-Za-z0-9][\w.-]*)/([\w.-]+)")
NOT_REPOS = {"topics", "features", "sponsors", "orgs", "marketplace", "settings", "about", "login", "collections", "apps", "search", "user-attachments"}
TEXT_FILES = {".txt", ".md", ".markdown", ".rst", ".srt", ".vtt", ".html", ".htm"}
IMAGES = {".png", ".jpg", ".jpeg", ".webp"}
VIDEOS = {".mp4", ".mov", ".webm", ".mkv"}
CATEGORY_WORDS = {
    "gaming": "game engine godot unity unreal gameplay sprite npc shader", "creative": "video image photo film camera animation illustration music audio diffusion",
    "design": "ui css design interface component typography color accessibility", "ai-agents": "llm agent prompt mcp rag embedding inference model token skill",
    "data-research": "data dataset statistics chart notebook analysis paper", "security": "security vulnerability secret encryption authentication",
    "business": "crm invoice business customer sales", "marketing": "seo marketing campaign newsletter", "education": "learn course teach student flashcard",
    "productivity": "notes calendar task automation workflow", "development": "library framework api cli compiler database server test build code developer"}


class ScoutError(Exception):
    pass


class Page(HTMLParser):
    """Visible text, headings, links and description of a page. Scripts and styles are ignored."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title, self.description, self.headings, self.links, self.text = "", "", [], [], []
        self._skip, self._in = 0, None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in ("script", "style", "noscript", "template", "svg"):
            self._skip += 1
        elif tag in ("title", "h1", "h2", "h3"):
            self._in = tag
            if tag != "title":
                self.headings.append("")
        elif tag == "meta" and (a.get("name") or a.get("property") or "").lower() in ("description", "og:description"):
            self.description = self.description or (a.get("content") or "").strip()
        elif tag == "a" and a.get("href"):
            self.links.append(a["href"])
        if tag in ("p", "li", "br", "div", "h1", "h2", "h3", "tr"):
            self.text.append("\n")

    def handle_endtag(self, tag):
        if tag in ("script", "style", "noscript", "template", "svg"):
            self._skip = max(0, self._skip - 1)
        elif tag == self._in:
            self._in = None

    def handle_data(self, data):
        if self._skip:
            return
        if self._in == "title":
            self.title += data
        else:
            if self._in:
                self.headings[-1] += data
            self.text.append(re.sub(r"\s*\n\s*", " ", data))  # a line break in the source is not a new sentence


def clean(text):
    return re.sub(r"\n\s*\n+", "\n", re.sub(r"[ \t\r\f\v]+", " ", text)).strip()


def read_html(raw):
    p = Page()
    p.feed(raw)
    return {"title": clean(p.title), "description": clean(p.description), "headings": [clean(h) for h in p.headings if clean(h)][:30],
            "links": p.links[:500], "text": clean("".join(p.text))}


def identify(value):
    """What kind of input is this? Returns (kind, detail)."""
    if re.match(r"https?://", value):
        parts = urlsplit(value)
        host, path = (parts.hostname or "").lower(), parts.path.strip("/").split("/")
        host = host[4:] if host.startswith("www.") else host
        if host == "github.com" and len(path) >= 2 and path[0] not in NOT_REPOS:
            return "github", "/".join([path[0], re.sub(r"\.git$", "", path[1])])
        if host == "huggingface.co" and path[0] == "papers" and len(path) == 2:
            return "paper", path[1]
        if host == "huggingface.co" and path[0] in ("datasets", "spaces") and len(path) >= 3:
            return "hf-" + path[0][:-1], "/".join(path[1:3])
        if host == "huggingface.co" and len(path) >= 2 and path[0] not in ("docs", "blog", "learn", "models", "collections", "posts", "tasks", "join", "login"):
            return "hf-model", "/".join(path[:2])
        if host in ("arxiv.org", "export.arxiv.org") and len(path) >= 2:
            return "paper", re.sub(r"\.pdf$", "", "/".join(path[1:]))
        if host in ("youtube.com", "m.youtube.com", "youtu.be"):
            vid = path[0] if host == "youtu.be" else parse_qs(parts.query).get("v", [path[-1]])[0]
            return "video", vid
        return "page", value
    p = Path(value).expanduser()
    if p.is_file():
        ext = p.suffix.lower()
        return ("pdf" if ext == ".pdf" else "screenshot" if ext in IMAGES else "video-file" if ext in VIDEOS else "file" if ext in TEXT_FILES else "unsupported"), str(p)
    if "\n" in value or " " in value.strip():
        return "text", value
    raise ScoutError("Give a web address, an existing file or a quoted note. Not found: %s" % value[:80])


# -- extraction per input kind ----------------------------------------------------
def from_github(repo):
    if not re.fullmatch(r"[A-Za-z0-9][\w.-]*/[\w.-]+", repo):
        raise ScoutError("Not a repository name: %s" % repo[:80])
    token = net.github_token()
    d = net.get_json("https://api.github.com/repos/" + repo, token=token)
    text = ""
    try:
        text = net.fetch("https://raw.githubusercontent.com/%s/HEAD/README.md" % d["full_name"], limit=1_000_000)[2].decode("utf8", "replace")
    except net.NetError:
        pass
    lic = (d.get("license") or {}).get("spdx_id") or "unknown"
    facts = {"repo": d["full_name"], "url": d["html_url"], "license": "unknown" if lic == "NOASSERTION" else lic, "language": d.get("language"),
             "topics": d.get("topics") or [], "last_push": (d.get("pushed_at") or "")[:10], "archived": d.get("archived", False), "homepage": d.get("homepage") or None}
    return {"title": d["name"], "description": d.get("description") or "", "text": text, "facts": facts, "creator": d["owner"]["login"], "source": "GitHub API"}


def from_hub(kind, hub_id):
    path = {"hf-model": "models", "hf-dataset": "datasets", "hf-space": "spaces"}[kind]
    d = net.get_json("https://huggingface.co/api/%s/%s" % (path, quote(hub_id)))
    tags = d.get("tags") or []
    lic = next((t.split(":", 1)[1] for t in tags if t.startswith("license:")), "unknown")
    facts = {"hub_id": d.get("id", hub_id), "url": "https://huggingface.co/%s%s" % ("" if path == "models" else path + "/", hub_id), "license": lic, "gated": bool(d.get("gated")),
             "task": d.get("pipeline_tag"), "last_modified": (d.get("lastModified") or "")[:10], "parameters": (d.get("safetensors") or {}).get("total")}
    return {"title": hub_id.split("/")[-1], "description": "", "text": " ".join(tags), "facts": facts, "creator": hub_id.split("/")[0], "source": "Hugging Face API"}


def from_paper(pid):
    if not re.fullmatch(r"[\w./-]{4,40}", pid):
        raise ScoutError("Not a paper number: %s" % pid[:60])
    _, _, body = net.fetch("https://export.arxiv.org/api/query?max_results=1&id_list=" + quote(pid))
    text = body.decode("utf8", "replace")
    m = re.search(r"<entry>(.*?)</entry>", text, re.S)
    if not m or "<title>Error" in m.group(1):
        raise ScoutError("arXiv has no paper %s" % pid)
    pick = lambda tag: [clean(re.sub(r"<[^>]+>", " ", x)).replace("\n", " ") for x in re.findall(r"<%s[^>]*>(.*?)</%s>" % (tag, tag), m.group(1), re.S)]
    return {"title": pick("title")[0], "description": "", "text": pick("summary")[0], "creator": ", ".join(pick("name")[:4]), "source": "arXiv API",
            "facts": {"url": "https://arxiv.org/abs/" + pid, "license": "unknown", "published": pick("published")[0][:10]}}


def from_page(url):
    if not net.allowed(url):
        raise ScoutError("%s does not allow automated reading of this page (robots.txt). Paste the text you may use instead." % urlsplit(url).hostname)
    final, kind, body = net.fetch(url, accept="text/html,text/plain,application/pdf;q=0.5")
    if "pdf" in kind:
        return from_pdf(body, final)
    if not kind.startswith(("text/", "application/xhtml")):
        raise ScoutError("Scout reads text pages. This address answered with %s" % (kind or "an unknown type"))
    raw = body.decode("utf8", "replace")
    out = read_html(raw) if "html" in kind else {"title": final, "description": "", "text": clean(raw), "links": [], "headings": []}
    return dict(out, facts={"url": final, "license": "unknown"}, creator=None, source=urlsplit(final).hostname)


def from_pdf(data, where):
    try:
        import io

        from pypdf import PdfReader
    except ImportError:
        raise ScoutError("Reading PDF files needs one extra package: python -m pip install pypdf. Or paste the text.")
    try:
        reader = PdfReader(io.BytesIO(data))
        text = "\n".join((p.extract_text() or "") for p in reader.pages[:60])
        title = str((reader.metadata or {}).get("/Title") or "")
    except Exception as e:  # damaged files raise many different errors
        raise ScoutError("This PDF could not be read: %s" % type(e).__name__)
    if len(text.split()) < 20:
        raise ScoutError("This PDF holds no readable text. It may be a scan.")
    return {"title": title or Path(str(where)).stem, "description": "", "text": clean(text), "facts": {"url": where if str(where).startswith("http") else None, "license": "unknown"}, "creator": None, "source": "PDF"}


def from_video(vid):
    d = net.get_json("https://www.youtube.com/oembed?format=json&url=" + quote("https://www.youtube.com/watch?v=" + vid, safe=""))
    return {"title": d.get("title", ""), "description": "", "text": "", "creator": d.get("author_name"), "source": "YouTube oEmbed",
            "facts": {"url": "https://www.youtube.com/watch?v=" + vid, "license": "unknown"}, "missing": "Only the title and creator are public data. Add a transcript that you may use: tomo scout transcript.vtt --url <video>"}


def subtitles(text):
    """Remove numbers, times and repeats from .srt and .vtt files."""
    out = []
    for line in text.splitlines():
        line = re.sub(r"<[^>]+>", "", line).strip()
        if not line or line.isdigit() or "-->" in line or line.startswith(("WEBVTT", "NOTE", "Kind:", "Language:")) or (out and out[-1] == line):
            continue
        out.append(line)
    return " ".join(out)


def from_file(kind, name):
    p = Path(name)
    if p.stat().st_size > 20_000_000 and kind != "video-file":
        raise ScoutError("The file is larger than 20 MB")
    if kind == "pdf":
        return from_pdf(p.read_bytes(), p.name)
    if kind == "screenshot":
        if not shutil.which("tesseract"):
            raise ScoutError("Reading a screenshot needs the local program Tesseract. Or let your assistant read the image and pass its text: tomo scout \"the text\"")
        r = subprocess.run(["tesseract", str(p.resolve()), "stdout"], capture_output=True, text=True, timeout=60)
        if r.returncode or not r.stdout.strip():
            raise ScoutError("Tesseract found no text in this image")
        return {"title": p.stem, "description": "", "text": clean(r.stdout), "facts": {"url": None, "license": "unknown"}, "creator": None, "source": "Screenshot, read by Tesseract. Expect mistakes"}
    if kind == "video-file":
        side = next((p.with_suffix(e) for e in (".vtt", ".srt", ".txt") if p.with_suffix(e).is_file()), None)
        if not side:
            raise ScoutError("Scout does not listen to video. Put a transcript beside it with the same name (.vtt, .srt or .txt)")
        p = side
    if kind == "unsupported":
        raise ScoutError("Unsupported file type: %s" % p.suffix)
    raw = p.read_text(encoding="utf8", errors="replace")
    if p.suffix.lower() in (".html", ".htm"):
        return dict(read_html(raw), facts={"url": None, "license": "unknown"}, creator=None, source="Local page")
    form = from_form(raw)
    if form:
        return form
    text = subtitles(raw) if p.suffix.lower() in (".srt", ".vtt") else raw
    head = re.search(r"^#\s+(.+)$", text, re.M)
    return {"title": head.group(1).strip() if head else p.stem, "description": "", "text": clean(text), "facts": {"url": None, "license": "unknown"}, "creator": None, "source": "Local file"}


def from_form(raw):
    """A GitHub issue form: '### Question' followed by the answer."""
    parts = dict((k.strip().lower(), v.strip()) for k, v in re.findall(r"^### (.+?)\n+(.*?)(?=^### |\Z)", raw, re.M | re.S))
    if not {"name", "what does it help with?"} <= set(parts):
        return None
    get = lambda k: "" if parts.get(k, "") in ("", "_No response_") else parts[k]
    phrases = [w.strip(" -*\"'") for w in re.split(r"[\n,;]", get("what would someone type to find it?"))]
    return {"aliases": [w[:100] for w in phrases if len(w) > 2][:12], "title": get("name"), "description": get("what does it help with?"), "text": "\n".join(parts.values()), "creator": get("creator") or None, "source": "Community submission",
            "facts": {"url": get("link") or None, "license": get("license") or "unknown"}, "submission": True}


# -- understanding ----------------------------------------------------------------
def suggest_type(kind, got):
    if kind in ("hf-model", "hf-dataset"):
        return kind[3:]
    if kind == "paper":
        return "research-paper"
    words = set(tokens(" ".join([got["title"], got.get("description") or "", " ".join(got["facts"].get("topics", []))])))
    if kind == "github":
        for name, hints in (("mcp-server", {"mcp"}), ("framework", {"framework", "engin"}), ("library", {"library", "sdk", "component"}), ("tool", {"tool", "cli", "app", "editor", "server"})):
            if words & hints:
                return name
        return "repository"
    return "technique"


def suggest_category(text):
    have = tokens(text[:20000])
    scores = {c: sum(have.count(t) for t in set(tokens(w))) for c, w in CATEGORY_WORDS.items()}
    best = max(scores, key=scores.get)
    return best if scores[best] else "development"


def claims(text, limit=6):
    """Sentences that state something checkable. They are leads to verify, not facts."""
    out, text = [], re.sub(r"<[^>]{1,2000}>", " ", text[:200000])
    text = re.sub(r"(?<![\n.:])\n(?![\n#*>|\d-])", " ", re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", text))
    for s in re.split(r"(?<=[.!?])\s+|\n", text):
        s = s.strip(" -*#>|")
        if 40 <= len(s) <= 240 and re.search(r"\b(is|are|lets|allows|supports|provides|reduces|improves|requires|replaces|deprecated|faster|works)\b", s, re.I) and "```" not in s and not SUSPICIOUS.search(s):
            out.append(s)
        if len(out) == limit:
            break
    return out


def mentions(got, index, own):
    """Known resources and unknown repositories named in the text."""
    text = got["text"][:300000] + " " + " ".join(got.get("links", []))
    repos = {}
    for a, b in REPO.findall(text):
        b = re.sub(r"(\.git|[.])$", "", b)
        if a.lower() not in NOT_REPOS and b:
            repos.setdefault(("%s/%s" % (a, b)).lower(), "%s/%s" % (a, b))
    by_repo = {r["repo"].lower(): r["id"] for r in index.resources.values() if r.get("repo")}
    words = " " + " ".join(WORD.findall(text.lower())) + " "
    known = [by_repo[k] for k in repos if k in by_repo and by_repo[k] != own]
    for r in index.resources.values():
        if r["type"] in ("technique", "terminology", "library", "framework", "tool") and r["id"] not in known and r["id"] != own:
            n = " ".join(WORD.findall(r["name"].lower()))
            # Single common words match too easily, so ask for two words or a distinctive name.
            if (" " in n or r["type"] not in ("technique", "terminology")) and len(n) > 5 and " %s " % n in words:
                known.append(r["id"])
    return known[:15], [v for k, v in repos.items() if k not in by_repo][:15]


def duplicates(got, index):
    url = (got["facts"].get("url") or "").rstrip("/").lower()
    out = []
    for r in index.resources.values():
        same = (got["facts"].get("repo") and str(r.get("repo", "")).lower() == got["facts"]["repo"].lower()) or (got["facts"].get("hub_id") and r.get("hub_id") == got["facts"]["hub_id"]) \
            or (url and any(url == str(u).rstrip("/").lower() for u in [r.get("url")] + [s["url"] for s in r.get("sources") or []]))
        if same:
            out.append({"id": r["id"], "why": "same source"})
        elif " ".join(WORD.findall(r["name"].lower())) == " ".join(WORD.findall(got["title"].lower())):
            out.append({"id": r["id"], "why": "same name"})
    return out[:5]


def slug(text):
    return re.sub(r"-+", "-", re.sub(r"[^a-z0-9]+", "-", text.lower())).strip("-")[:48].strip("-") or "draft"


def run(value, index, url=None, save=True):
    """The whole pipeline. Returns the report; the draft inside it still needs a person."""
    kind, detail = identify(value)
    got = {"github": lambda: from_github(detail), "paper": lambda: from_paper(detail), "video": lambda: from_video(detail), "page": lambda: from_page(detail),
           "text": lambda: from_form(detail) or {"title": detail.strip().splitlines()[0][:80], "description": "", "text": clean(detail), "facts": {"url": None, "license": "unknown"}, "creator": None, "source": "Note"}}
    if kind.startswith("hf-"):
        data = from_hub(kind, detail)
    elif kind in got:
        data = got[kind]()
    else:
        data = from_file(kind, detail)
    if url:
        data["facts"]["url"] = net.check_url(url)
    whole = " ".join([data["title"], data.get("description") or "", data["text"]])
    if SECRETS.search(whole):
        raise ScoutError("The input contains something that looks like a password or key. Remove it first. Nothing was saved.")
    same = duplicates(data, index)
    known, unknown = mentions(data, index, same[0]["id"] if same else None)
    rtype = suggest_type(kind, data)
    category = suggest_category(whole)
    facts = {k: v for k, v in data["facts"].items() if v not in (None, "", [])}
    prefix = {"model": "model", "dataset": "dataset", "research-paper": "paper", "technique": category + ".community"}.get(rtype, "project")
    draft = {"id": "%s.%s" % (prefix, slug(data["title"])), "type": rtype, "name": data["title"][:80], "summary": (data.get("description") or "")[:200], "category": category,
             "subcategory": "community", "aliases": sorted(set(data.get("aliases") or [])), "verification_status": "community-submitted"}
    draft.update({k: facts[k] for k in ("repo", "hub_id", "license") if k in facts})
    if data.get("creator"):
        draft["creator"] = data["creator"][:200]
    if facts.get("url"):
        draft["url"] = facts["url"]
        if rtype in ("technique", "research-paper"):
            draft["sources"] = [{"url": facts["url"], "title": data["title"][:200]}]
    if known:
        draft["relations"] = {"related_to": known[:4]}
    todo = ["Write the summary in your own words" if not draft["summary"] else "Rewrite the summary in your own words", "Check the phrases in 'aliases'" if data.get("aliases") else "Add three phrases that people would really type to 'aliases'",
            "Confirm the type and category. They are guesses"]
    if facts.get("license", "unknown") == "unknown":
        todo.append("Find the license, or keep it as unknown")
    if rtype == "technique":
        todo += ["Add 'problem' and 'checks'. Techniques need them", "Say what you tested and on which version"]
    if same:
        todo.insert(0, "This may already exist: %s. Improve that entry instead" % same[0]["id"])
    flags = sorted({m.group(0)[:80] for m in SUSPICIOUS.finditer(whole)})
    report = {"format": "tomo.scout/1", "status": "draft, not published", "input": {"kind": kind, "source": data["source"], "sha256": hashlib.sha256(whole.encode("utf8")).hexdigest()[:16]},
              "read_at": time.strftime("%Y-%m-%d", time.gmtime()), "facts": facts, "claims_to_verify": claims(data["text"]), "mentions_known": known, "mentions_new_repositories": unknown,
              "possible_duplicates": same, "suspicious_text": flags, "review": todo, "draft": draft}
    if data.get("missing"):
        report["missing"] = data["missing"]
    if save:
        folder = home() / "drafts"
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / (slug(data["title"]) + ".json")
        n = 2
        while path.exists():
            path = folder / ("%s-%d.json" % (slug(data["title"]), n))
            n += 1
        path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
        report["saved"] = str(path)
    return report


def as_yaml(entry):
    """One entry as YAML. JSON values are valid YAML, so no extra package is needed."""
    lines = ["%s: %s" % (k, json.dumps(v, ensure_ascii=False)) for k, v in entry.items() if v not in (None, "", [], {})]
    return "- " + "\n  ".join(lines) + "\n"


def accept(path, root):
    """Add a reviewed draft to registry/community. The caller asks for confirmation and validates after."""
    data = json.loads(Path(path).read_text(encoding="utf8"))
    entry = data.get("draft", data)
    if not entry.get("summary") or not entry.get("aliases"):
        raise ScoutError("The draft still needs a summary and aliases. Open it, finish the 'review' list and try again.")
    target = root / "registry" / "community" / (entry["type"] + ".yaml")
    return target, as_yaml(entry)
