"""Nothing from the first release may be lost."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from .base import FIX, INDEX, ROOT

OLD = {n: json.loads((FIX / "legacy" / (n + ".json")).read_text(encoding="utf8")) for n in ("catalog", "repos", "harnesses")}

def script():
    import importlib.util
    spec = importlib.util.spec_from_file_location("tomo_script", ROOT / "skills" / "tomo" / "tomo.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Migration(unittest.TestCase):
    def test_every_recipe_is_kept(self):
        by_name = {}
        for r in INDEX.resources.values():
            by_name.setdefault(r["name"], []).append(r)
        self.assertEqual(len(OLD["catalog"]), 65)
        for old in OLD["catalog"]:
            with self.subTest(old["term"]):
                prompt = old["prompt"].replace("[brief]", "{{project}}").strip()
                match = [r for r in by_name.get(old["term"], []) if (r.get("prompt") or "").strip() == prompt]
                self.assertEqual(len(match), 1, "prompt text changed or lost")
                r = match[0]
                self.assertIn(old["check"], r["checks"])
                # The old Godot recipes linked to the documentation's front page, which supports nothing. They now link to the exact page or to none.
                if old["reference"] != "https://docs.godotengine.org/":
                    self.assertIn(old["reference"], [s["url"] for s in r["sources"]])
                self.assertIn(old["meaning"], " ".join([r["summary"]] + (r.get("optional_software") or [])))
                have = " ".join(r["aliases"] + [r["name"]]).lower()
                for word in old["aliases"].lower().replace(",", " ").split():
                    self.assertIn(word, have)

    def test_every_repository_is_kept(self):
        repos = {r["repo"].lower() for r in INDEX.resources.values() if r.get("repo")}
        for old in OLD["repos"]:
            self.assertIn(old["term"].lower(), repos)

    def test_every_harness_keeps_its_steps_and_stop(self):
        now = script().harnesses()
        for key, old in OLD["harnesses"].items():
            with self.subTest(key):
                text = json.dumps(now[key], ensure_ascii=False).lower()
                for step in old["steps"]:
                    self.assertIn(step.lower().rstrip("."), text)


class OldCommands(unittest.TestCase):
    def test_old_searches_still_answer(self):
        tomo = script()
        for q, term in [("hits feel weak", "Combat game feel"), ("flaky tests", "Test suite triage"), ("10x performance", "Runtime profiling"), ("macbook m2", "MacBook Air M2 coding"),
                        ("legacy code", "Version-aware coding"), ("mend syntax", "Emerging language support"), ("feet sliding", "Foot planting"), ("pair phisal", "Foot planting"),
                        ("background stretches", "Dolly zoom"), ("plastic face", "Skin microtexture"), ("supabase rls", "Pre-release review"), ("button bounce", "Spring interaction"),
                        ("hf datasets", "Dataset discovery"), ("agent harness", "Agent harness")]:
            with self.subTest(q):
                self.assertIn(term, [r["term"] for r in tomo.search(q)])
        self.assertEqual(tomo.search("3D browser", "repos")[0]["term"], "mrdoob/three.js")
        self.assertEqual(tomo.search("xyz999"), [])

    def test_old_fields_and_draft(self):
        tomo = script()
        self.assertLessEqual({"term", "aliases", "niche", "meaning", "prompt", "check", "reference"}, set(tomo.search("dolly zoom")[0]))
        with tempfile.TemporaryDirectory() as d:
            tomo.base = Path(d)
            self.assertTrue((Path(tomo.draft("shot-review")) / "SKILL.md").exists())
            for bad in ("shot-review", "../outside", "a--b"):
                self.assertRaises((FileExistsError, ValueError), tomo.draft, bad)

    def test_skill_folder_works_alone(self):
        import shutil
        with tempfile.TemporaryDirectory() as d:
            shutil.copytree(ROOT / "skills" / "tomo", Path(d) / "tomo", ignore=shutil.ignore_patterns("__pycache__", "drafts"))
            for args in (["search", "hits feel weak"], ["harnesses"], ["plan", "launch an app"], ["get", "project.revim"], ["repos", "3D browser"]):
                r = subprocess.run([sys.executable, "-I", str(Path(d) / "tomo" / "tomo.py"), *args], capture_output=True, text=True, encoding="utf8", cwd=d)
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertTrue(json.loads(r.stdout))
