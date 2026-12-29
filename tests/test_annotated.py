"""Run with python -m unittest tests.test_annotated in a checkout."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from tomo import harness, registry, skills
from evals.annotated import benchmark

PARENT = ROOT / "skills/tomo"
CHILD = PARENT / "personal/annotated-codebase"


class Annotated(unittest.TestCase):
    def test_contract(self):
        self.assertEqual(registry.check_skill(CHILD), [])
        text = (CHILD / "SKILL.md").read_text(encoding="utf8")
        fields, body = registry.front_matter(text)
        self.assertEqual(fields["metadata"]["contract"], "tomo.lesson/1")
        self.assertRegex(fields["metadata"]["version"], r"^\d+\.\d+\.\d+$")
        self.assertIn("personal/annotated-codebase/SKILL.md", (PARENT / "SKILL.md").read_text(encoding="utf8"))
        for role in ("beginner","founder","developer","architect","maintainer","debugger","teacher"):
            self.assertIn("| " + role + " |", body)
        sample = (CHILD / "illustration.md").read_text(encoding="utf8").split("```json")[1].split("```")[0]
        self.assertEqual(json.loads(sample)["format"], fields["metadata"]["contract"])

    def test_distribution(self):
        files = skills.contents(PARENT)
        for name in ("SKILL.md", "examples.md", "domains.md", "illustration.md"):
            self.assertIn("personal/annotated-codebase/" + name, files)
        with tempfile.TemporaryDirectory() as directory, patch.object(skills, "log"):
            with patch.object(skills, "find", return_value=("local", CHILD, None)):
                plan = skills.install("annotated-codebase", None, directory)
                self.assertFalse(Path(plan["to"]).exists())
                installed = skills.install("annotated-codebase", None, directory, apply=True)
                self.assertEqual(registry.check_skill(installed["to"]), [])

    def test_real_example(self):
        checks = [{"id":"a","text":"Tests"}]
        for report, expected in [({}, "validating"), ({"b":{"passed":True}}, "validating"),
                                 ({"a":{"passed":True,"evidence":"1234567 "}}, "validating"),
                                 ({"a":{"passed":True,"evidence":"12345678"}}, "completed"),
                                 ({"a":{"passed":False}}, "failed")]:
            self.assertEqual(harness.check(checks, report)["state"], expected)
        self.assertEqual(harness.check([], {})["state"], "validating")

    def test_paired_scoring(self):
        plan = benchmark.tasks()
        self.assertEqual(len({case["id"] for case in benchmark.CASES}), 13)
        self.assertEqual(len(plan), 52)
        self.assertEqual(plan, benchmark.tasks())
        rows = []
        for q in plan:
            rows.append(dict(id=q["id"], model="fixture", claims=2, correct=1,
                             covered=3 if q["arm"]=="guided" else 0,
                             transfer=None, verdict="unknown"))
        result = benchmark.score(plan, rows)["fixture"]
        self.assertEqual(result["ordinary"]["accuracy"], .5)
        self.assertEqual(result["guided"]["consistency"], 1)
        self.assertEqual(result["guided_minus_ordinary"]["completeness"], 1)
        self.assertIsNone(result["guided_minus_ordinary"]["understanding"])
        for bad in (rows[:-1], rows+rows[:1], [dict(rows[0], correct=3)] + rows[1:]):
            with self.assertRaises(ValueError):
                benchmark.score(plan, bad)
