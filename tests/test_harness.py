"""The harness: from a plain request to a small plan and an honest result."""
import ast
import json
import shutil
import subprocess
import sys

from .base import INDEX, ROOT, HomeCase
from tomo import harness
from tomo.engine import BUDGETS, estimate_tokens
from tomo.mcp import Server


def every(p):
    return [i for items in p["selected"].values() for i in items]


SCENARIOS = {
    "Improve combat in my Unity game, hits feel weak": ("improve", "harness.game-development", "gaming.game-feel.hit-stop"),
    "Modernize my existing Flutter app": ("modernize", "harness.modernize", "guide.flutter-popscope"),
    "Design a polished UI for my dashboard": ("build", "harness.build", "design.layout.dashboard-hierarchy"),
    "Make a cinematic product video of a watch": ("create", "workflow.product-commercial", "creative.cinematography.storyboarding"),
    "Set up a local AI coding environment on my MacBook with 32 GB": ("setup", None, "project.mlx-lm"),
}


class Compose(HomeCase):
    def test_five_requests_from_start_to_finish(self):
        for request, (intent, method, helper) in SCENARIOS.items():
            with self.subTest(request):
                out = self.tmp / "plan.json"
                text = self.cli("harness", "compose", request, "--out", out).stdout
                p = json.loads(out.read_text(encoding="utf8"))
                self.assertEqual((p["understood"]["intent"], (p["method"] or {}).get("id")), (intent, method))
                self.assertIn(helper, [i["id"] for i in every(p)])
                self.assertTrue(all(i["id"] in INDEX.resources and i["reason"] and i["checked"] for i in every(p)))
                self.assertTrue(p["checks"])
                self.assertFalse(p["executed"])
                self.assertIn("Nothing was run or installed", text)
                proof = self.tmp / "evidence.json"
                proof.write_text("{}", encoding="utf8")
                self.assertIn("State: validating", self.cli("harness", "check", out, proof, code=1).stdout)
                proof.write_text(json.dumps({c["id"]: {"passed": True, "evidence": "Seen in the recorded run"} for c in p["checks"]}), encoding="utf8")
                self.assertIn("State: completed", self.cli("harness", "check", out, proof).stdout)

    def test_the_assistant_understands_better_than_the_rules(self):
        meaning = {"intent": "fix", "areas": ["development"], "terms": ["idempotency"], "avoid": []}
        p = harness.compose(INDEX, "it happened two times again", meaning=meaning)
        self.assertEqual(p["understood"]["intent"], "fix")
        self.assertTrue(any("idempoten" in (i["id"] + i["name"]).lower() for i in every(p)))

    def test_silence_when_nothing_fits(self):
        p = harness.compose(INDEX, "write a poem for my aunt", meaning={"intent": "create", "areas": [], "terms": ["elegy"]})
        self.assertEqual((p["state"], p["selected"]), ("no_match", {}))
        self.cli("harness", "compose", "qqq zzz xxx", code=1)

    def test_what_the_user_avoids_is_left_out(self):
        first = {"intent": "build", "areas": ["design"], "terms": ["react animation library", "motion"]}
        chosen = every(harness.compose(INDEX, "animate my React page", meaning=first))
        tool = next(i for i in chosen if i["id"].startswith("project."))
        p = harness.compose(INDEX, "animate my React page", meaning=dict(first, avoid=[tool["name"]]))
        self.assertNotIn(tool["id"], [i["id"] for i in every(p)])
        self.assertIn(tool["id"], [r["id"] for r in p["rejected"]])

    def test_a_library_must_fit_the_project(self):
        facts = harness.understand("add animation", [{"name": "Flutter"}])
        self.assertIn("javascript", harness.unfit(INDEX.resources["project.motion"], facts))
        self.assertIsNone(harness.unfit(INDEX.resources["project.motion"], harness.understand("add animation", [{"name": "React"}])))

    def test_helpers_never_conflict(self):
        for request in SCENARIOS:
            ids = [i["id"] for i in every(harness.compose(INDEX, request))]
            for a in ids:
                self.assertFalse(set(INDEX.resources[a].get("relations", {}).get("conflicts_with", [])) & set(ids))

    def test_outside_tools_need_permission(self):
        p = harness.compose(INDEX, "Make a cinematic product video of a watch")
        self.assertEqual(p["state"], "awaiting_permission")
        self.assertTrue(any(x.startswith("Install or connect") for x in p["permissions"]))

    def test_small_budget_keeps_method_and_checks(self):
        for request in SCENARIOS:
            small, big = (harness.compose(INDEX, request, budget=b) for b in ("minimal", "deep"))
            self.assertEqual((small["checks"], small["method"]), (big["checks"], big["method"]))
            self.assertLessEqual(small["estimated_tokens"], big["estimated_tokens"])
            self.assertLessEqual(estimate_tokens(small["instructions"]), BUDGETS["minimal"])

    def test_project_is_read_and_never_run(self):
        (self.tmp / "app").mkdir()
        (self.tmp / "app" / "package.json").write_text(json.dumps({"dependencies": {"react": "19.0.0", "motion": "12.0.0"}, "scripts": {"postinstall": "touch RAN"}}))
        (self.tmp / "app" / ".env").write_text("TOKEN=do-not-read-me")
        r = self.cli("harness", "compose", "improve the animation of my page", "--project", self.tmp / "app", "--json").stdout
        self.assertIn("React", json.loads(r)["understood"]["technologies"])
        self.assertNotIn("do-not-read-me", r)
        self.assertFalse(list(self.tmp.rglob("RAN")))
        self.assertNotIn("Traceback", self.cli("harness", "compose", "x", "--project", "/no/such/folder", code=2).stderr)


class Check(HomeCase):
    CHECKS = [{"id": "c1", "text": "Tests pass"}, {"id": "c2", "text": "Page opens"}]

    def state(self, **evidence):
        return harness.check(self.CHECKS, evidence)["state"]

    def test_only_evidence_counts(self):
        good = {"passed": True, "evidence": "12 tests passed"}
        self.assertEqual(self.state(), "validating")
        self.assertEqual(self.state(c1=good), "validating")
        self.assertEqual(self.state(c1=good, c2={"passed": True}), "validating")
        self.assertEqual(self.state(c1=good, c2={"passed": "yes", "evidence": "it opened fine"}), "validating")
        self.assertEqual(self.state(c1=good, c2={"passed": False}), "failed")
        self.assertEqual(self.state(c1=good, c2=good), "completed")
        self.assertEqual(harness.check(self.CHECKS, {"c9": good})["unknown"], ["c9"])

    def test_bad_files_get_a_clear_message(self):
        (self.tmp / "a.json").write_text("[]")
        self.assertNotIn("Traceback", self.cli("harness", "check", "a.json", "a.json", code=2).stderr)


class Connect(HomeCase):
    def test_prints_and_changes_nothing(self):
        for name in ("scrapling", "openbb"):
            for host in ("claude-code", "codex", "cursor", "vscode", "json"):
                d = self.data("connect", name, "--host", host)
                self.assertFalse(d["applied"])
                self.assertTrue(d["permissions"] and d["docs"] and d["tested"])
        self.assertEqual([p.name for p in self.tmp.iterdir() if p.name != "Library"], [])

    def test_no_connection_is_claimed_without_one(self):
        self.assertIn("no tested connection", self.cli("connect", "harness2", code=1).stderr)
        for r in INDEX.resources.values():
            i = r.get("integration")
            if i:
                self.assertEqual(i["level"] == "configuration", bool(i.get("command")), r["id"])

    def test_compare(self):
        out = self.data("harness", "compare", "project.superpowers", "project.spec-kit")
        self.assertIn("planning", out["overlap"])


class Everywhere(HomeCase):
    def call(self, **more):
        a = dict({"request": "my game hits feel weak", "intent": "improve", "areas": ["gaming"], "terms": ["hit stop"]}, **more)
        meta = {"io.modelcontextprotocol/protocolVersion": "2026-07-28", "io.modelcontextprotocol/clientCapabilities": {}, "io.modelcontextprotocol/clientInfo": {"name": "t", "version": "1"}}
        return Server(INDEX).handle({"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "tomo_compose_harness", "arguments": a, "_meta": meta}})["result"]

    def test_the_assistant_chooses_before_there_is_a_plan(self):
        first = self.call()["structuredContent"]
        self.assertEqual(first["state"], "choose")
        self.assertNotIn("checks", first)
        self.assertIn("gaming.game-feel.hit-stop", [c["id"] for c in first["candidates"]])
        self.assertLessEqual(len(first["candidates"]), 8)
        plan = self.call(helpers=["gaming.game-feel.hit-stop"])["structuredContent"]
        self.assertEqual(plan["state"], "ready")
        self.assertIn("gaming.game-feel.hit-stop", plan["instructions"])
        others = [c["id"] for c in first["candidates"] if c["id"] != "gaming.game-feel.hit-stop"]
        self.assertFalse([i for i in others if i in plan["instructions"]], "TOMO added a helper that nobody chose")

    def test_choosing_nothing_or_something_unknown(self):
        self.assertEqual(self.call(helpers=[])["structuredContent"]["state"], "no_match")
        self.assertTrue(self.call(helpers=["no.such.entry"])["isError"])

    def test_a_choice_cannot_break_what_the_user_asked(self):
        p = harness.compose(INDEX, "animate my page", meaning={"intent": "build", "areas": ["design"], "terms": ["motion"], "avoid": ["GSAP"]}, keep=["project.gsap", "design.interaction.spring-interaction"])
        self.assertEqual([i["id"] for i in every(p)], ["design.interaction.spring-interaction"])
        self.assertEqual([r["id"] for r in p["rejected"]], ["project.gsap"])

    def test_copied_skill_folder_works_alone(self):
        shutil.copytree(ROOT / "skills" / "tomo", self.tmp / "copy")
        r = subprocess.run([sys.executable, "tomo.py", "compose", "my game hits feel weak"], cwd=self.tmp / "copy", capture_output=True, text=True, encoding="utf8", env={k: v for k, v in self.env.items() if k != "PYTHONPATH"})
        self.assertIn("Done only when", r.stdout, r.stderr)

    def test_an_entry_that_promises_the_wish_is_not_rejected(self):
        entry = {"name": "Calm practice", "summary": "Short practice.", "type": "technique", "aliases": ["practice without a timer"]}
        facts = {"avoid": ["timer"], "offline": False, "free": False, "technologies": []}
        self.assertIsNone(harness.unfit(entry, facts))
        self.assertIn("timer", harness.unfit(dict(entry, summary="Practice against a timer."), facts))

    def test_harness_code_cannot_act(self):
        tree = ast.parse((ROOT / "src" / "tomo" / "harness.py").read_text(encoding="utf8"))
        used = {n.name for x in ast.walk(tree) if isinstance(x, ast.Import) for n in x.names} | {x.module for x in ast.walk(tree) if isinstance(x, ast.ImportFrom)}
        self.assertEqual(used, {"hashlib", "json", "re", "engine"})
        self.assertFalse({x.func.id for x in ast.walk(tree) if isinstance(x, ast.Call) and isinstance(x.func, ast.Name)} & {"open", "exec", "eval", "__import__"})
