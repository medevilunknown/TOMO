import json
import unittest
import zipfile
from concurrent.futures import ThreadPoolExecutor

from .base import DEV, FIX, HomeCase


class Cli(HomeCase):
    def test_reading_commands(self):
        commands = (["search", "my attacks feel weak"], ["find", "create a multiplayer mobile game"], ["repos", "search", "3d browser"], ["repos", "3d browser"], ["get", "project.revim"], ["related", "project.motion"], ["explain", "dolly zoom"], ["translate", "realistic graphics"], ["translate", "glowing neon lights", "--for", "picture"],
                     ["suggest", "animated landing page"], ["current", "flutter"], ["prompt", "prompt.creative.product-key-frame", "--set", "product=mug", "--version", "agent"], ["skill", "list"], ["skills", "search", "launch"], ["skill", "inspect", "research-brief"],
                     ["harness", "list"], ["harness", "show", "debug"], ["harness", "compose", "my game hits feel weak"], ["connect"], ["connect", "scrapling"], ["setup", "recommend", "offline coding", "--ram", "16", "--os", "macos"], ["setup", "list"], ["model", "search", "offline coding"], ["graph", "project.revim"], ["graph", "project.revim", "--format", "mermaid"],
                     ["stats"], ["doctor"], ["mcp", "config", "--host", "vscode"], ["compat", "project.motion", "project.gsap"], ["completion", "zsh"], ["export", "--type", "harness"], ["config"])
        with ThreadPoolExecutor(4) as pool:
            plain = list(pool.map(lambda args: self.cli(*args).stdout, commands))
            as_json = list(pool.map(lambda args: self.cli(*args, "--json").stdout if args[0] != "completion" else "{}", commands))
        for args, text, data in zip(commands, plain, as_json):
            with self.subTest(args):
                self.assertTrue(text.strip())
                json.loads(data)
        # Apple's own Python creates ~/Library when it starts.
        self.assertEqual([p.name for p in self.tmp.iterdir() if p.name != "Library"], [], "a reading command wrote a file")

    def test_errors_are_helpful(self):
        self.assertIn("gaming.game-feel.hit-stop", self.cli("get", "hit-stop", code=1).stderr)
        self.assertIn("other words", self.cli("search", "xyz999 qqqzzz", code=1).stdout)
        self.assertIn("error", self.data("get", "nope", code=1))
        self.assertNotIn("Traceback", self.cli("inspect", "/no/such/folder", code=2).stderr)
        self.assertNotIn("Traceback", self.cli("current", "--file", "missing.py", code=1).stderr)
        self.cli("search", code=2)
        self.cli("nonsense", code=2)
        self.assertIn("--help", self.cli(code=0).stdout)

    def test_offline_blocks_the_network(self):
        for args in (["model", "search", "coding", "--live"], ["scout", "https://github.com/godotengine/godot"], ["check"]):
            self.assertIn("offline", self.cli(*args, "--offline", code=1).stderr)

    def test_settings(self):
        self.cli("init")
        self.assertIn("already", self.cli("init").stdout)
        self.cli("config", "disabled_categories", '["gaming"]')
        self.assertFalse([h for h in self.data("search", "attacks feel weak", code=None) if h["category"] == "gaming"])
        self.cli("config", "integrations.revim", "false")
        self.cli("config", "budget", "enormous", code=2)
        self.cli("config", "unknown", "1", code=2)
        (self.tmp / "tomo" / "config.json").write_text("{broken")
        self.assertIn("not valid JSON", self.cli("search", "hit stop", code=1).stderr)

    def test_setup_fit(self):
        small = self.data("setup", "recommend", "offline coding", "--ram", "4", "--os", "macos")["setups"]
        self.assertTrue(all(s["fit"] != "fits" or not any("GB" in r for r in s["reasons"]) for s in small))

    def test_export_does_not_overwrite(self):
        out = self.tmp / "page.html"
        self.cli("export", "--format", "explorer", "--out", out)
        self.cli("export", "--format", "json", "--out", out, code=1)
        self.assertIn("<!doctype html>", out.read_text(encoding="utf8"))


class SyncAndSkills(HomeCase):
    def test_sync_life_cycle(self):
        dest = self.tmp / ".claude" / "skills" / "tomo"
        self.assertIn("Preview", self.cli("sync", "claude").stdout)
        self.assertFalse(dest.exists())
        self.cli("sync", "claude", "--yes", "--dry-run")
        self.assertFalse(dest.exists())
        self.cli("sync", "claude", "--yes")
        self.assertTrue((dest / "index" / "resources.jsonl").is_file())
        self.assertIn("Up to date", self.cli("sync", "claude", "--yes").stdout)
        self.cli("doctor")
        (dest / "SKILL.md").write_text("mine")
        self.assertIn("edited", self.cli("sync", "claude", "--yes", code=1).stderr)
        self.assertEqual((dest / "SKILL.md").read_text(), "mine")
        self.cli("doctor", code=1)
        self.cli("sync", "claude", "--remove")
        self.assertTrue(dest.exists())
        self.cli("sync", "claude", "--remove", "--yes")
        self.assertFalse(dest.exists())
        kept = list((self.tmp / "tomo" / "trash").glob("tomo-*/SKILL.md"))
        self.assertEqual(kept[0].read_text(), "mine")
        self.assertEqual([json.loads(x)["action"] for x in (self.tmp / "tomo" / "log.jsonl").read_text().splitlines()], ["skill-copy", "skill-disable"])

    def test_foreign_folders_are_left_alone(self):
        dest = self.tmp / ".agents" / "skills" / "tomo"
        dest.mkdir(parents=True)
        (dest / "SKILL.md").write_text("not from TOMO")
        for args in (["sync", "codex", "--yes"], ["sync", "codex", "--remove", "--yes"]):
            self.assertIn("not created by TOMO", self.cli(*args, code=1).stderr)
        self.assertEqual((dest / "SKILL.md").read_text(), "not from TOMO")

    def test_project_scope(self):
        self.cli("skill", "enable", "research-brief", "--project", "--yes")
        self.assertTrue((self.tmp / ".claude" / "skills" / "research-brief" / "SKILL.md").is_file())

    def test_personal_skill(self):
        made = self.cli("skill", "create", "shot-check").stdout
        self.assertIn("placeholder", made)
        self.cli("skill", "validate", "shot-check", code=1)
        self.cli("skill", "enable", "shot-check", "--yes", code=1)
        self.cli("skill", "remove", "shot-check", "--yes")
        self.cli("skill", "create", "shot-check", "--does", "Check hands and props between two shots", "--when", "a reel has cuts", "--input", "Two frames", "--step", "Compare the hands and note each difference with a time",
                 "--check", "Every difference has a time", "--output", "A list of differences", "--example", "Check my drill reel", "--not-for", "Colour grading")
        self.cli("skill", "validate", "shot-check")
        self.assertEqual([r["kind"] for r in self.data("skill", "list") if r["name"] == "shot-check"], ["personal"])
        self.cli("skill", "export", "shot-check", "--out", "a.zip")
        self.assertIn("shot-check/SKILL.md", zipfile.ZipFile(self.tmp / "a.zip").namelist())
        for bad in ("../x", "A", "a--b"):
            self.cli("skill", "create", bad, code=1)
        self.assertIn("password or key", self.cli("skill", "create", "leaky", "--does", "Use AKIAABCDEFGHIJKLMNOP now", "--when", "never", code=1).stderr)
        self.assertFalse((self.tmp / "tomo" / "skills" / "leaky").exists())


class Inspect(HomeCase):
    def test_project(self):
        out = self.data("inspect", FIX / "app")
        self.assertEqual({t["name"]: t["version"] for t in out["technologies"]}["Flutter"], ">=3.27.0")
        found = {h["guide"]: h for h in out["old_patterns"]}
        self.assertLessEqual({"guide.flutter-withopacity", "guide.react-create-root", "guide.actions-output"}, set(found))
        self.assertEqual(found["guide.flutter-withopacity"]["count"], 1, "comments must not count")
        self.assertEqual([k["installed"] for k in out["known_packages"] if k["id"] == "project.gsap"], ["3.12.0"])

    def test_private_files_are_not_read(self):
        (self.tmp / "p").mkdir()
        (self.tmp / "p" / "package.json").write_text("{}")
        (self.tmp / "p" / ".env").write_text("x.substr(1)")
        (self.tmp / "p" / "secrets.js").write_text("x.substr(1)")
        (self.tmp / "p" / "ok.js").write_text("x.substr(1)")
        self.assertEqual([h["places"] for h in self.data("inspect", self.tmp / "p")["old_patterns"]], [["ok.js:1"]])

    def test_broken_manifests(self):
        (self.tmp / "p").mkdir()
        for name, text in (("package.json", "[1,2"), ("pubspec.yaml", "::::"), ("requirements.txt", "\x00\xff"), ("architecture.revim", "[]")):
            (self.tmp / "p" / name).write_text(text)
        self.assertIn("error", self.data("inspect", self.tmp / "p")["revim"])


@unittest.skipUnless(DEV, "needs PyYAML and jsonschema")
class Maintainer(HomeCase):
    def test_validate(self):
        from .base import ROOT
        self.assertIn("valid", self.cli("validate", ROOT).stdout)
