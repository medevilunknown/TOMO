"""The coding benchmark must score correctly. No test here calls an AI."""
import importlib.util
import json
import pathlib
import sys
import tempfile
import unittest

from .base import ROOT

spec = importlib.util.spec_from_file_location("coding_eval", str(ROOT / "evals" / "coding" / "run.py"))
ev = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ev)


@unittest.skipIf(sys.platform == "win32", "the benchmark needs macOS or Linux")
class Grading(unittest.TestCase):
    def grade(self, body):
        old = ev.CASES
        with tempfile.TemporaryDirectory() as t:
            ev.CASES = pathlib.Path(t)
            try:
                (ev.CASES / "x" / "files").mkdir(parents=True)
                (ev.CASES / "x" / "check.py").write_text(body)
                return ev.grade("x", ev.CASES / "x" / "files")
            finally:
                ev.CASES = old

    def test_weighted_score(self):
        g = self.grade("print('noise')\nprint('{\"checks\":[{\"name\":\"a\",\"passed\":true,\"weight\":3},{\"name\":\"b\",\"passed\":false}]}')")
        self.assertEqual((g["score"], g["checks"]), (0.75, {"a": True, "b": False}))

    def test_dead_grader_scores_zero_and_says_so(self):
        g = self.grade("raise SystemExit('boom')")
        self.assertEqual(g["score"], 0)
        self.assertIn("boom", g["grader_error"])


class Rules(unittest.TestCase):
    def test_verdict(self):
        self.assertEqual(ev.verdict(0.10, 0.02, 0.2), "helps")
        self.assertEqual(ev.verdict(0.10, -0.01, 0.2), "no clear difference")
        self.assertEqual(ev.verdict(0.03, 0.01, 0.05), "no clear difference")
        self.assertEqual(ev.verdict(-0.10, -0.2, -0.01), "harms")

    def test_every_case_counts_the_same(self):
        rows = [("a", "none", 0), ("a", "loop", 1), ("b", "none", 1), ("b", "loop", 1), ("b", "loop", 1), ("b", "none", 1)]
        d = ev.difference([{"case": c, "arm": m, "score": s} for c, m, s in rows], "loop", "none")
        self.assertEqual(d[0], 0.5)

    def test_nothing_runs_without_yes(self):
        with tempfile.TemporaryDirectory() as t:
            out = pathlib.Path(t) / "out"
            old, sys.argv = sys.argv, ["run.py", "run", "--out", str(out)]
            try:
                self.assertEqual(ev.main(), 0)
            finally:
                sys.argv = old
            self.assertFalse(out.exists())

    def test_private_skills_stay_out(self):
        self.assertEqual(ev.skip_private("/x/personal", ["mine", "current-practice"]), {"mine"})

    def test_cases_are_complete(self):
        for name in ev.case_names():
            case = ev.CASES / name
            for part in ("prompt.md", "files", "reference", "naive", "meta.json"):
                self.assertTrue((case / part).exists(), "%s needs %s" % (name, part))
            self.assertTrue(json.loads((case / "meta.json").read_text(encoding="utf8"))["sources"])
