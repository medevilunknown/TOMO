"""Look at a project folder: technologies, versions and outdated patterns. Reads files, runs nothing."""
import json
import os
import re
from pathlib import Path

from .engine import link

SKIP = {".git", "node_modules", "vendor", "dist", "build", "target", ".venv", "venv", "__pycache__", ".next", ".dart_tool",
        "Pods", ".gradle", "Library", ".godot", "coverage", ".tox", "site-packages", "bin", "obj"}
PRIVATE = re.compile(r"^\.env|\.(pem|key|p12|pfx|keystore|jks)$|credential|secret|id_rsa", re.I)
SOURCES = {"Python": (".py",), "JavaScript": (".js", ".jsx", ".mjs", ".cjs", ".ts", ".tsx", ".vue", ".svelte"), "React": (".js", ".jsx", ".tsx"),
           "Next.js": (".js", ".jsx", ".ts", ".tsx"), "Flutter": (".dart",), "Go": (".go",), "Rust": (".rs",), "Godot": (".gd",), "Unity": (".cs",),
           "C#": (".cs",), "PHP": (".php",), "GitHub Actions": (".yml", ".yaml"), "SQLAlchemy": (".py",), "Tailwind CSS": (".css", ".pcss")}
LANGUAGE = {".py": "Python", ".js": "JavaScript", ".jsx": "JavaScript", ".mjs": "JavaScript", ".ts": "TypeScript", ".tsx": "TypeScript", ".dart": "Dart",
            ".go": "Go", ".rs": "Rust", ".gd": "GDScript", ".cs": "C#", ".php": "PHP", ".rb": "Ruby", ".java": "Java", ".kt": "Kotlin", ".swift": "Swift",
            ".vue": "Vue", ".svelte": "Svelte", ".c": "C", ".cpp": "C++", ".css": "CSS", ".sql": "SQL"}
MAX_FILES, MAX_SIZE = 5000, 400_000


def files(root):
    count = 0
    for folder, dirs, names in os.walk(root, followlinks=False):
        dirs[:] = sorted(d for d in dirs if d not in SKIP and (not d.startswith(".") or d == ".github"))
        for name in sorted(names):
            path = Path(folder) / name
            if PRIVATE.search(name) or path.is_symlink():
                continue
            count += 1
            if count > MAX_FILES:
                return
            yield path


def text(path, limit=MAX_SIZE):
    try:
        return path.read_text(encoding="utf8", errors="replace") if path.stat().st_size <= limit else ""
    except OSError:
        return ""


def manifests(root):
    """Return ({package: version text}, [technology facts]) from the manifests in the project's top folders."""
    packages, tech = {}, []

    def add(name, version, source):
        if not any(t["name"] == name for t in tech):
            tech.append({"name": name, "version": version or "unknown", "source": source})
    found = [root] + [p for p in sorted(root.iterdir()) if p.is_dir() and p.name not in SKIP and not p.name.startswith(".")]
    for folder in found[:40]:
        rel = (lambda p: p.relative_to(root).as_posix())
        p = folder / "package.json"
        if p.is_file():
            try:
                data = json.loads(text(p))
            except ValueError:
                data = {}
            for key in ("dependencies", "devDependencies"):
                deps = data.get(key) if isinstance(data, dict) else None
                packages.update({k: str(v) for k, v in deps.items()} if isinstance(deps, dict) else {})
            add("JavaScript", None, rel(p))
            for package, name in (("next", "Next.js"), ("react", "React"), ("vue", "Vue"), ("svelte", "Svelte"), ("react-native", "React Native"),
                                  ("typescript", "TypeScript"), ("tailwindcss", "Tailwind CSS"), ("three", "three.js"), ("eslint", "ESLint")):
                if package in packages:
                    add(name, packages[package], rel(p))
        p = folder / "pubspec.yaml"
        if p.is_file():
            body = text(p)
            m = re.search(r"^\s+sdk:\s*[\"']?([^\"'\n]+)", body, re.M)
            add("Dart", m.group(1).strip() if m else None, rel(p))
            if re.search(r"^\s+sdk:\s*flutter", body, re.M):
                m = re.search(r"^\s+flutter:\s*[\"']?([><=^\d][^\"'\n]*)", body, re.M)
                add("Flutter", m.group(1).strip() if m else None, rel(p))
            packages.update(dict(re.findall(r"^  ([a-z_0-9]+):\s*[\"']?([\^><=\d][^\s\"']*)", body, re.M)))
        for name in ("requirements.txt", "pyproject.toml", "setup.py", "Pipfile"):
            p = folder / name
            if p.is_file():
                body = text(p)
                m = re.search(r"requires-python\s*=\s*[\"']([^\"']+)", body)
                add("Python", m.group(1) if m else None, rel(p))
                packages.update({a.lower(): b or "unknown" for a, b in re.findall(r"^\s*[\"']?([A-Za-z][\w.-]+)(?:\[[^\]]*\])?\s*((?:[=~<>!]=?|\^)[^\"',;#\n]+)?[\"']?,?\s*(?:#.*)?$", body, re.M)
                                 if name != "setup.py" and a.lower() not in ("python", "name", "version")})
        for name, label, pattern in (("go.mod", "Go", r"^go\s+(\S+)"), ("Cargo.toml", "Rust", r"^edition\s*=\s*\"(\d+)\""), ("composer.json", "PHP", r"\"php\":\s*\"([^\"]+)"),
                                     ("Gemfile", "Ruby", r"^ruby\s+[\"']([^\"']+)"), ("project.godot", "Godot", r"config/features=PackedStringArray\(\"([\d.]+)"),
                                     ("pom.xml", "Java", r"<maven.compiler.(?:release|source)>([^<]+)"), ("build.gradle", "Gradle", r"compileSdk\D+(\d+)"),
                                     ("build.gradle.kts", "Gradle", r"compileSdk\D+(\d+)"), ("Package.swift", "Swift", r"swift-tools-version:\s*([\d.]+)")):
            p = folder / name
            if p.is_file():
                m = re.search(pattern, text(p), re.M)
                add(label, m.group(1) if m else None, rel(p))
        p = folder / "ProjectVersion.txt"
        if p.is_file():
            m = re.search(r"m_EditorVersion:\s*(\S+)", text(p))
            add("Unity", m.group(1) if m else None, rel(p))
        for p in sorted(folder.glob("*.csproj"))[:1]:
            m = re.search(r"<TargetFrameworks?>([^<]+)", text(p))
            add("C#", m.group(1) if m else None, rel(p))
    if (root / ".github" / "workflows").is_dir():
        add("GitHub Actions", None, ".github/workflows")
    if "sqlalchemy" in packages:
        add("SQLAlchemy", packages["sqlalchemy"], "Python requirements")
    return packages, tech


def patterns(root, index, technologies):
    """Search for patterns that a migration guide covers. A match is a lead, not proof."""
    names = {t["name"] for t in technologies}
    rules = [(g, [re.compile(d) for d in g["detect"]], SOURCES.get(g["technology"], ())) for g in index.resources.values()
             if g["type"] == "migration-guide" and g.get("detect") and (g["technology"] in names or g["technology"] in ("JavaScript",))]
    hits, languages = {}, {}
    for path in files(root):
        ext = path.suffix.lower()
        if ext in LANGUAGE:
            languages[LANGUAGE[ext]] = languages.get(LANGUAGE[ext], 0) + 1
        wanted = [(g, rx) for g, rx, exts in rules if ext in exts and (g["technology"] != "GitHub Actions" or ".github" in path.parts)]
        if not wanted:
            continue
        for number, line in enumerate(text(path).splitlines(), 1):
            if len(line) > 2000 or line.lstrip().startswith(("//", "#", "*")):
                continue
            for g, rx in wanted:
                if any(r.search(line) for r in rx):
                    h = hits.setdefault(g["id"], {"guide": g["id"], "name": g["name"], "requires_version": g["requires_version"], "source": link(g), "count": 0, "places": []})
                    h["count"] += 1
                    if len(h["places"]) < 5:
                        h["places"].append("%s:%d" % (path.relative_to(root).as_posix(), number))
    return sorted(hits.values(), key=lambda h: -h["count"]), dict(sorted(languages.items(), key=lambda kv: -kv[1]))


def inspect(folder, index, use_revim=True):
    root = Path(folder).expanduser().resolve()
    if not root.is_dir():
        raise ValueError("Not a folder: %s" % root)
    packages, tech = manifests(root)
    old, languages = patterns(root, index, tech)
    known = []
    for r in index.resources.values():
        if r.get("repo") and r["type"] in ("library", "framework", "tool"):
            for name in {r["repo"].split("/")[1].lower(), r["name"].lower()}:
                if name in packages:
                    known.append({"id": r["id"], "name": r["name"], "installed": packages[name], "status": r["status"], "summary": r["summary"]})
                    break
    out = {"folder": root.name, "technologies": tech, "languages": languages, "packages": len(packages), "known_packages": known[:20], "old_patterns": old,
           "archived_dependencies": [k for k in known if k["status"] == "archived"], "limits": "Reads manifests and source text only. Lockfiles, private files and generated folders are skipped. Matches need a human check."}
    from . import revim
    if use_revim and (root / revim.FILE).is_file():
        try:
            out["revim"] = revim.context(root, index)
        except revim.RevimError as e:
            out["revim"] = {"error": str(e)}
    out["next"] = (["tomo current \"%s\"" % h["name"] for h in old[:2]] or ["tomo search \"%s\"" % (tech[0]["name"] if tech else "what you want to build")]) + ["tomo inspect needs no network and changed nothing"]
    return out
