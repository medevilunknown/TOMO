"""Documentation, issue forms and workflows must match the program."""
import argparse
import contextlib
import io
import re
import shlex
import unittest
from urllib.parse import unquote

from .base import DEV, ROOT, dev
from tomo import cli

PAGES = sorted(ROOT.glob("*.md")) + sorted((ROOT / "docs").glob("*.md")) + [ROOT / "skills/tomo/SKILL.md", ROOT / ".github/PULL_REQUEST_TEMPLATE.md"]


def anchors(path):
    text = path.read_text(encoding="utf8")
    found = set(re.findall(r'(?:id|name)="([^"]+)"', text))
    for title in re.findall(r"^#+ (.+)$", re.sub(r"^```.*?^```", "", text, flags=re.M | re.S), re.M):
        title = re.sub(r"\[([^\]]*)\]\([^)]*\)|`", r"\1", title)
        found.add(re.sub(r"[^\w\- ]", "", title.lower()).strip().replace(" ", "-"))
    return found


def commands():
    """Every `tomo ...` line or inline example in the documentation."""
    for page in PAGES:
        text = page.read_text(encoding="utf8")
        blocks = [line for block in re.findall(r"^ *```(?:sh|console)\n(.*?)^ *```", text, re.M | re.S) for line in block.splitlines()]
        for line in blocks + re.findall(r"`(tomo [^`]+)`", text):
            line = re.sub(r"\s+#.*", "", line.strip().lstrip("$ "))
            if line.startswith("tomo ") and "|" not in line:
                yield page.name, line.replace("<link or file>", "note").replace("<link>", "note")


class Docs(unittest.TestCase):
    def test_links_lead_somewhere(self):
        for page in PAGES:
            text = page.read_text(encoding="utf8")
            targets = re.findall(r"\]\(([^)\s]+)\)", text) + re.findall(r'(?:href|src)="([^"]+)"', text)
            for target in targets:
                if re.match(r"https?:|mailto:", target):
                    continue
                with self.subTest(page=page.name, target=target):
                    name, _, anchor = unquote(target).partition("#")
                    path = (page.parent / name).resolve() if name else page
                    self.assertTrue(path.exists(), "missing file")
                    if anchor:
                        self.assertIn(anchor, anchors(path), "missing heading")

    def test_documented_commands_exist(self):
        parser, seen = cli.parser(), 0
        names = next(a for a in parser._actions if isinstance(a, argparse._SubParsersAction)).choices
        for page, line in commands():
            with self.subTest(page=page, line=line):
                words = shlex.split(line)[1:]
                seen += 1
                if len(words) == 1 and not words[0].startswith("-"):  # the name of a command in a sentence
                    self.assertIn(words[0], names)
                    continue
                try:
                    with contextlib.redirect_stderr(io.StringIO()):
                        parser.parse_args(words)
                except SystemExit as e:
                    self.assertEqual(e.code, 0, "the command line is not accepted")
        self.assertGreater(seen, 40)

    def test_every_command_is_documented(self):
        sub = next(a for a in cli.parser()._actions if isinstance(a, argparse._SubParsersAction))
        text = (ROOT / "docs" / "cli.md").read_text(encoding="utf8")
        for name in {a.dest for a in sub._choices_actions}:
            self.assertIn("tomo " + name.split(" ")[0], text)

    def test_nobody_is_told_to_install_an_unclaimed_package(self):
        files = PAGES + sorted((ROOT / "src").rglob("*.py")) + sorted((ROOT / "registry").rglob("*.yaml"))
        for path in files:
            self.assertNotRegex(path.read_text(encoding="utf8"), r"(pip|pipx|uv|npm|npx)[^\n]{0,40} ['\"]?tomo-registry", path.name)

    def test_actions_are_pinned_and_limited(self):
        for path in (ROOT / ".github" / "workflows").glob("*.yml"):
            text = path.read_text(encoding="utf8")
            for use in re.findall(r"uses: (\S+)", text):
                self.assertRegex(use, r"@[0-9a-f]{40}$", path.name)
            self.assertIn("permissions:\n  contents: read", text)
            self.assertNotIn("pull_request_target", text)

    @dev
    def test_issue_forms(self):
        import yaml
        from tomo.scout import from_form
        forms = {p.name: yaml.safe_load(p.read_text(encoding="utf8")) for p in (ROOT / ".github" / "ISSUE_TEMPLATE").glob("[0-9]*.yml")}
        self.assertEqual(len(forms), 12)
        for name, form in forms.items():
            with self.subTest(name):
                self.assertTrue(form["name"] and form["description"])
                parts = [b for b in form["body"] if b["type"] != "markdown"]
                labels = [b["attributes"]["label"] for b in parts]
                self.assertEqual(len(labels), len(set(labels)))
                self.assertEqual(len({b["id"] for b in parts}), len(parts))
                if int(name[:2]) <= 7:  # submissions are read by Scout
                    got = from_form("\n\n".join("### %s\n\nanswer to %s" % (x, x) for x in labels))
                    self.assertEqual(got["title"], "answer to Name")
                    self.assertEqual(got["creator"], "answer to Creator")
                    self.assertEqual(got["facts"], {"url": "answer to Link", "license": "answer to License"})
                    self.assertEqual(got["aliases"], ["answer to What would someone type to find it?"])

    @dev
    def test_examples_are_valid_entries(self):
        import json
        import yaml
        from jsonschema import Draft202012Validator
        from tomo.registry import NEEDS
        schema = Draft202012Validator(json.loads((ROOT / "schemas" / "resource.schema.json").read_text(encoding="utf8")))
        for page in ("CONTRIBUTING.md", "docs/registry.md"):
            for block in re.findall(r"^```yaml\n(.*?)^```", (ROOT / page).read_text(encoding="utf8"), re.M | re.S):
                for entry in yaml.safe_load(block):
                    self.assertEqual([e.message for e in schema.iter_errors(entry)], [])
                    self.assertLessEqual(set(NEEDS.get(entry["type"], ())), set(entry))


if __name__ == "__main__":
    unittest.main()
