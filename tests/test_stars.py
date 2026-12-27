import importlib.util
import unittest

from .base import ROOT

spec = importlib.util.spec_from_file_location("stars", ROOT / "tools" / "stars.py")
stars = importlib.util.module_from_spec(spec)
spec.loader.exec_module(stars)

NORMAL = {"stars": 20000, "sample": 90, "empty": 25, "forks_per_100_stars": 5.0, "issues_and_prs": 2000}


class Stars(unittest.TestCase):
    def signs(self, **changes):
        return len(stars.judge(dict(NORMAL, **changes)))

    def test_normal_project_has_no_signs(self):
        self.assertEqual(self.signs(), 0)

    def test_each_sign(self):
        self.assertEqual(self.signs(empty=65), 1)
        self.assertEqual(self.signs(forks_per_100_stars=0.2), 1)
        self.assertEqual(self.signs(issues_and_prs=5), 1)
        self.assertEqual(self.signs(issues_and_prs=0, issues_on=False), 0)
        self.assertEqual(self.signs(empty=90, forks_per_100_stars=0.0, issues_and_prs=0), 3)

    def test_small_samples_and_small_projects_are_not_judged(self):
        self.assertEqual(self.signs(empty=100, sample=5), 0)
        self.assertEqual(self.signs(empty=None, sample=0), 0)
        self.assertEqual(self.signs(stars=60, issues_and_prs=0), 0)
