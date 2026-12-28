import json
import shutil
import subprocess
import sys
import unittest

from .base import INDEX, ROOT
from tomo.engine import BUDGETS, Index, estimate_tokens, fill, fit, brief

CASES = json.loads((ROOT / "evals" / "queries.json").read_text(encoding="utf8"))


class Search(unittest.TestCase):
    def test_required_queries(self):
        for group in ("required", "multilingual", "goals"):
            for query, good in CASES[group]:
                with self.subTest(query):
                    self.assertTrue(set(good) & {h["id"] for h in INDEX.search(query, limit=5)})

    def test_nonsense_gives_nothing(self):
        for q in CASES["nothing"] + ["", "   ", "!!!"]:
            self.assertEqual(INDEX.search(q), [], q)

    def test_benchmark_floor(self):
        r = json.loads(subprocess.run([sys.executable, str(ROOT / "evals" / "run.py"), "--json"], capture_output=True, text=True, encoding="utf8").stdout)
        self.assertGreaterEqual(r["held_out"]["success_at_5"], 0.7)
        self.assertGreaterEqual(r["goals_independent"]["success_at_5"], 0.75)
        self.assertLessEqual(len(r["off_topic_answered"]), 3)
        self.assertLess(r["p95_ms"], 100)
        self.assertEqual(r["labels_not_in_registry"], [])

    def test_results_explain_themselves(self):
        for h in INDEX.search("my attacks feel weak"):
            self.assertTrue(h["why"])
            self.assertIn(h["confidence"], ("exact", "strong", "partial", "weak"))
        self.assertTrue(any("read" in n for n in INDEX.search("anmation libary")[0]["notes"]))

    def test_filters(self):
        self.assertTrue(all(h["type"] == "model" for h in INDEX.search("coding", types=("model",))))
        self.assertTrue(all("mit" in h["license"].lower() for h in INDEX.search("react animation", license="MIT")))
        self.assertTrue(all(h["category"] != "gaming" for h in INDEX.search("attacks feel weak", limit=20, exclude_categories=("gaming",))))
        self.assertTrue(all(INDEX.resources[h["id"]]["offline"] for h in INDEX.search("coding", limit=20, offline=True)))

    def test_deterministic(self):
        again = Index.load(ROOT / "skills" / "tomo" / "index")
        for q, _ in CASES["required"]:
            self.assertEqual([h["id"] for h in INDEX.search(q)], [h["id"] for h in again.search(q)])

    def test_hostile_input(self):
        for q in ("(" * 5000, "a" * 100000, "'; drop table --", "../../etc/passwd", "\x00\x01", "🦣🐯", "{{x}}"):
            INDEX.search(q)

    def test_budgets(self):
        hits = INDEX.search("react", limit=40)
        kept, used = fit(hits, "minimal")
        self.assertLess(len(kept), len(hits))
        self.assertLessEqual(used, BUDGETS["minimal"])
        self.assertEqual(used, sum(estimate_tokens(brief(h)) for h in kept))

    def test_exact_name_comes_first(self):
        for name, rid in (("agent harness", "ai-agents.agents.agent-harness"), ("Pi", "project.pi"), ("react", "project.react")):
            self.assertEqual(INDEX.search(name)[0]["id"], rid)

    def test_word_order_in_speech_queries(self):
        listen, speak = {"project.whisper", "project.whisper-cpp", "project.faster-whisper"}, {"project.kokoro", "project.piper1-gpl", "model.kokoro-82m"}
        for queries, good, bad in ((("speech to text", "stt", "voice to text"), listen, speak), (("text to speech", "tts", "text to voice"), speak, listen)):
            for q in queries:
                with self.subTest(q):
                    found = {h["id"] for h in INDEX.search(q, limit=5)}
                    self.assertTrue(found & good, found)
                    self.assertFalse(found & bad, found)

    def test_distance_is_not_a_version_number(self):
        for q in ("find shops within 5 km", "stores within 5km", "restaurants within 10 miles", "places 2.5 kilometres away", "shops near me"):
            with self.subTest(q):
                self.assertEqual(INDEX.search(q)[0]["id"], "project.postgis")
        self.assertIn("5", INDEX.parse("gpt 5")[0])

    def test_weak_matches_say_so(self):
        for q in CASES["off_topic"]:
            with self.subTest(q):
                self.assertNotIn("exact", {h["confidence"] for h in INDEX.search(q)})
        self.assertNotIn("project.book-to-skill", {h["id"] for h in INDEX.search("appointment booking")})
        self.assertEqual({h["confidence"] for h in INDEX.search("my knee hurts when I run")} - {"weak"}, set())

    def test_plan_for_something_else_stays_small(self):
        empty = [q for q in CASES["off_topic"] if not INDEX.plan(q)]
        self.assertGreaterEqual(len(empty), 0.8 * len(CASES["off_topic"]))

    def test_workflow_leads_the_plan(self):
        plan = INDEX.plan("Build a booking site for a small dental clinic with reminders by SMS")
        self.assertEqual([h["id"] for h in plan["approach"]], ["workflow.booking-site"])
        self.assertIn("project.cal-diy", [h["id"] for h in plan["projects"]])
        self.assertNotIn("term.normal-map", [h["id"] for h in plan["techniques"]])

    def test_fill(self):
        self.assertEqual(fill("Make {{a}} for {{ b }}", {"a": "x {{b}}"}), ("Make x {{b}} for {{ b }}", ["b"]))

    def test_final_scenarios(self):
        for goal, need in (("Create a multiplayer mobile game", {"workflow.multiplayer-mobile-game"}), ("Create a cinematic product commercial", {"workflow.product-commercial"}), ("Improve my existing codebase", {"workflow.improve-codebase"})):
            plan = INDEX.plan(goal)
            self.assertTrue(need & {h["id"] for h in plan["approach"]}, goal)
            self.assertGreaterEqual(len(plan), 4, goal)


class Translate(unittest.TestCase):
    def names(self, *a, **k):
        return [w["name"] for w in INDEX.translate(*a, **k)["words"]]

    def test_a_look_becomes_words_and_a_prompt(self):
        out = INDEX.translate("i want realistic graphics in my game")
        self.assertEqual(out["for"], "build")
        self.assertIn("Global illumination", [w["name"] for w in out["words"]])
        self.assertLessEqual(len(out["words"]), 8)
        self.assertTrue(out["prompt"].startswith("I want realistic graphics in my game"))
        for w in out["words"]:
            self.assertIn(w["say"], out["prompt"])

    def test_one_effect_and_known_terms(self):
        self.assertEqual(self.names("jagged edges on my 3d model")[0], "Anti-aliasing")
        self.assertEqual(self.names("make it nicer", terms=["global illumination"])[0], "Global illumination")

    def test_no_prompt_without_a_clear_match(self):
        out = INDEX.translate("a messy desk of a wizard who never cleans, with potion bottles, open books and a sleeping owl")
        self.assertTrue(out is None or (not out["sure"] and out["prompt"] is None and not out["words"] and out["maybe"]))

    def test_picture_and_build_say_different_things(self):
        self.assertEqual(INDEX.translate("a photo with a blurry background")["for"], "picture")
        a, b = (INDEX.translate("realistic graphics", use)["prompt"] for use in ("picture", "build"))
        self.assertNotEqual(a, b)
        self.assertNotIn("Use these techniques", a)

    def test_no_words_for_other_subjects(self):
        for wish in ("how do i do my taxes", "", "make it", "xyz999 qqqzzz"):
            self.assertIsNone(INDEX.translate(wish), wish)

    def test_looks_are_complete_and_stay_out_of_search(self):
        looks = [r for r in INDEX.resources.values() if r["subcategory"] == "look"]
        self.assertGreater(len(looks), 20)
        for r in looks:
            for i in r["items"]:
                self.assertTrue(INDEX.resources[i].get("say"), i)
            self.assertNotIn(r["id"], [h["id"] for h in INDEX.search(r["name"], limit=10)])


@unittest.skipUnless(shutil.which("node"), "needs Node.js")
class Explorer(unittest.TestCase):
    def test_browser_search_equals_python(self):
        from tomo.explorer import constants
        queries = [q for g in ("required", "multilingual", "held_out", "goals", "goals_held_out", "goals_independent") for q, _ in CASES[g]] + CASES["nothing"] + CASES["off_topic"] + ["supabase rls", "c++ library", "project.revim", "find shops within 5 km", "Stores within 2,5KM", "10 miles away", "shops near me", "gpt 5"]
        code = "const f=require(process.argv[1]);let s='';process.stdin.on('data',d=>s+=d).on('end',()=>{const d=JSON.parse(s),t=f(d.rows,d.syn,d.c);console.log(JSON.stringify(d.q.map(q=>t.search(q,5).map(h=>[h.row.id,h.confidence]))))})"
        data = json.dumps({"rows": list(INDEX.resources.values()), "syn": INDEX.words, "c": constants(), "q": queries})
        r = subprocess.run(["node", "-e", code, str(ROOT / "src" / "tomo" / "web" / "search.js")], input=data, capture_output=True, text=True, encoding="utf8")
        self.assertEqual(r.returncode, 0, r.stderr)
        for q, ids in zip(queries, json.loads(r.stdout)):
            with self.subTest(q):
                self.assertEqual(ids, [[h["id"], h["confidence"]] for h in INDEX.search(q, limit=5)])

    def test_browser_translate_equals_python(self):
        from tomo.explorer import constants
        wishes = [q for g in ("required", "goals", "held_out") for q, _ in CASES[g]] + CASES["off_topic"] + ["i want realistic graphics in my game", "a photo with a blurry background", "trees suddenly pop in when i walk closer, very ugly", "neon lights", "", "make it", "café über nacht"]
        code = "const f=require(process.argv[1]);let s='';process.stdin.on('data',d=>s+=d).on('end',()=>{const d=JSON.parse(s),t=f(d.rows,d.syn,d.c);console.log(JSON.stringify(d.q.map(q=>{const r=t.translate(q);return r&&[r.sure,r.use,r.words,r.maybe]})))})"
        data = json.dumps({"rows": list(INDEX.resources.values()), "syn": INDEX.words, "c": constants(), "q": wishes})
        r = subprocess.run(["node", "-e", code, str(ROOT / "src" / "tomo" / "web" / "search.js")], input=data, capture_output=True, text=True, encoding="utf8")
        self.assertEqual(r.returncode, 0, r.stderr)
        for q, got in zip(wishes, json.loads(r.stdout)):
            with self.subTest(q):
                want = INDEX.translate(q)
                self.assertEqual(got, want and [want["sure"], want["for"], [w["id"] for w in want["words"]], [w["id"] for w in want["maybe"]]])

    def test_page_is_self_contained_and_escaped(self):
        from tomo.explorer import page
        evil = dict(INDEX.resources["term.churn"], name="</script><img src=x onerror=alert(1)>")
        text = page([evil], {})
        self.assertNotIn("</script><img", text)
        self.assertNotRegex(text, r"IMG_[A-Z_]+_|/\*[A-Z]+\*/")
        self.assertNotRegex(text, r"(src|href)=\"https?://")
        self.assertNotIn("innerHTML", text)
