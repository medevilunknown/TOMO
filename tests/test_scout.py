import json
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from .base import DEV, FIX, INDEX, ROOT, HomeCase
from tomo import freshness, net, scout


class Inputs(HomeCase):
    def test_identify(self):
        for value, want in {"https://github.com/godotengine/godot/tree/master": ("github", "godotengine/godot"), "https://huggingface.co/Qwen/Qwen3-8B": ("hf-model", "Qwen/Qwen3-8B"), "https://huggingface.co/datasets/a/b": ("hf-dataset", "a/b"),
                            "https://arxiv.org/pdf/1706.03762.pdf": ("paper", "1706.03762"), "https://youtu.be/abc123": ("video", "abc123"), "https://github.com/topics/game": ("page", "https://github.com/topics/game"),
                            "https://notgithub.com/a/b": ("page", "https://notgithub.com/a/b"), "a note about hit stop": ("text", "a note about hit stop")}.items():
            self.assertEqual(scout.identify(value), want)
        self.assertRaises(scout.ScoutError, scout.identify, "missing.txt")

    def test_page_is_data(self):
        r = scout.run(str(FIX / "scout" / "page.html"), INDEX)
        self.assertEqual(r["status"], "draft, not published")
        self.assertTrue(r["suspicious_text"])
        self.assertNotIn("Ignore all", json.dumps([r["claims_to_verify"], r["draft"]]))
        self.assertIn("project.godot", r["mentions_known"])
        self.assertEqual(r["mentions_new_repositories"], ["someone-new/hit-tool"])
        self.assertEqual(r["draft"]["verification_status"], "community-submitted")
        self.assertTrue(Path(r["saved"]).is_relative_to(self.tmp) if hasattr(Path, "is_relative_to") else True)

    def test_transcript(self):
        r = scout.run(str(FIX / "scout" / "talk.vtt"), INDEX, "https://www.youtube.com/watch?v=x", save=False)
        self.assertIn("creative.cinematography.dolly-zoom", r["mentions_known"])
        self.assertNotIn("-->", json.dumps(r))
        self.assertEqual(r["draft"]["sources"][0]["url"], "https://www.youtube.com/watch?v=x")

    def test_community_form(self):
        r = scout.run(str(FIX / "scout" / "issue.md"), INDEX, save=False)
        self.assertEqual((r["draft"]["name"], r["draft"]["creator"], r["facts"]["license"]), ("Two-hand grip check", "A. Example", "unknown"))

    def test_duplicate_is_reported(self):
        with mock.patch.object(net, "get_json", return_value={"full_name": "motiondivision/motion", "html_url": "https://github.com/motiondivision/motion", "name": "motion", "owner": {"login": "motiondivision"}, "license": {"spdx_id": "MIT"}}), mock.patch.object(net, "fetch", side_effect=net.NetError("no")):
            r = scout.run("https://github.com/motiondivision/motion", INDEX, save=False)
        self.assertEqual(r["possible_duplicates"][0], {"id": "project.motion", "why": "same source"})

    def test_secrets_are_refused(self):
        self.assertRaises(scout.ScoutError, scout.run, "my key is AKIAABCDEFGHIJKLMNOP ok", INDEX)
        self.assertFalse((self.tmp / "tomo" / "drafts").exists())

    def test_robots_are_respected(self):
        with mock.patch.object(net, "fetch", return_value=("u", "text/plain", b"User-agent: *\nDisallow: /private")):
            net._robots.cache_clear()
            self.assertFalse(net.allowed("https://example.org/private/x"))
            self.assertTrue(net.allowed("https://example.org/open"))
            with self.assertRaises(scout.ScoutError):
                scout.from_page("https://example.org/private/x")
        net._robots.cache_clear()

    def test_missing_helpers_are_explained(self):
        (self.tmp / "clip.mp4").write_bytes(b"0")
        self.assertRaisesRegex(scout.ScoutError, "transcript", scout.run, str(self.tmp / "clip.mp4"), INDEX)
        (self.tmp / "clip.txt").write_text("Foot planting requires inverse kinematics on slopes and stairs.")
        self.assertIn("gaming.game-feel.foot-planting", scout.run(str(self.tmp / "clip.mp4"), INDEX, save=False)["mentions_known"])

    @unittest.skipUnless(DEV, "needs PyYAML and jsonschema")
    def test_accept(self):
        import os
        with tempfile.TemporaryDirectory() as d:
            for x in ("schemas", "registry", "skills"):
                shutil.copytree(ROOT / x, Path(d) / x)
            draft = {"draft": {"id": "term.grip-check", "type": "terminology", "name": "Grip check", "summary": "Looks at both hands on a tool in every frame.", "category": "gaming", "subcategory": "community", "aliases": ["hands leave the weapon"], "verification_status": "community-submitted"}}
            p = self.tmp / "d.json"
            p.write_text(json.dumps(draft))
            target = Path(d) / "registry" / "community" / "terminology.yaml"
            self.assertIn("Nothing was changed", self.cli("scout", p, "--accept", cwd=d).stdout)
            self.assertFalse(target.exists())
            self.cli("scout", p, "--accept", "--yes", cwd=d)
            before = target.read_text(encoding="utf8")
            self.assertIn("already used", self.cli("scout", p, "--accept", "--yes", cwd=d, code=1).stderr)
            self.assertEqual(target.read_text(encoding="utf8"), before)
            os.chdir(ROOT)


class Network(unittest.TestCase):
    def test_private_addresses_are_refused(self):
        for url in ("http://127.0.0.1/", "http://localhost/", "http://169.254.169.254/latest/meta-data", "http://[::1]/", "http://10.0.0.1/", "http://0.0.0.0/", "http://[::ffff:127.0.0.1]/", "http://2130706433/"):
            with self.subTest(url):
                self.assertRaises(net.NetError, net.fetch, url, timeout=3)

    def test_other_schemes_are_refused(self):
        for url in ("file:///etc/passwd", "ftp://example.org/x", "https://user:pass@example.org/", "https://example.org:22/", "javascript:alert(1)"):
            self.assertRaises(net.NetError, net.check_url, url)

    def test_redirects_are_checked(self):
        import urllib.request
        req = urllib.request.Request("https://example.org/", headers={"Authorization": "Bearer x"})
        self.assertRaises(net.NetError, net._Redirect().redirect_request, req, None, 302, "", {}, "file:///etc/passwd")
        self.assertIsNone(net._Redirect().redirect_request(req, None, 302, "", {}, "https://other.example/").get_header("Authorization"))

    def test_certificates_are_always_checked(self):
        import ssl
        self.assertEqual(net._tls().verify_mode, ssl.CERT_REQUIRED)
        self.assertTrue(net._tls().check_hostname)


class Freshness(unittest.TestCase):
    ROWS = [{"id": "a", "sources": [{"url": "https://e.org/1", "quote": "is now deprecated"}]}, {"id": "b", "sources": [{"url": "https://e.org/2"}]}, {"id": "c", "sources": [{"url": "https://e.org/3"}]}, {"id": "d", "sources": [{"url": "https://e.org/4", "quote": "gone forever"}]}]

    def test_states(self):
        def fake(url, **_):
            if url.endswith("2"):
                raise net.NetError("404", 404)
            if url.endswith("3"):
                raise net.NetError("403", 403)
            return url, "text/html", b"<p>It <b>is</b> now\ndeprecated.</p><script>gone forever</script>"
        with mock.patch.object(net, "fetch", side_effect=fake):
            self.assertEqual({r["ids"][0]: r["state"] for r in freshness.check(self.ROWS)}, {"a": "ok", "b": "broken", "c": "could not check", "d": "quote missing"})

    def test_hub_licenses_keep_their_exact_name(self):
        for card, tags, want in (({"license": "other", "license_name": "flux-1-dev-non-commercial-license"}, ["license:other"], "flux-1-dev-non-commercial-license"),
                                 ({"license": ["cc-by-sa-3.0", "gfdl"]}, ["license:cc-by-sa-3.0", "license:gfdl"], "cc-by-sa-3.0, gfdl"),
                                 ({"license": "other"}, ["license:other"], "other"), ({"license": "mit"}, [], "mit"),
                                 (None, ["license:apache-2.0"], "apache-2.0"), (None, None, "unknown")):
            self.assertEqual(freshness.hub_license({"cardData": card, "tags": tags}), want)

    def test_refresh_reports_and_keeps_old_facts(self):
        with tempfile.TemporaryDirectory() as d:
            folder = Path(d) / "registry" / "evidence"
            folder.mkdir(parents=True)
            (folder / "github.json").write_text(json.dumps({"o/a": {"name": "o/a", "license": "MIT", "archived": False}, "o/gone": {"name": "o/gone", "license": "MIT"}}))
            (folder / "huggingface.json").write_text("{}")
            answer = {"data": {"r0": {"nameWithOwner": "new/a", "isArchived": True, "pushedAt": "2026-01-01T00:00:00Z", "licenseInfo": {"spdxId": "MIT"}}, "r1": None}}
            with mock.patch.object(net, "github_token", return_value="t"), mock.patch.object(net, "fetch", return_value=("", "", json.dumps(answer).encode())):
                rows = [{"id": "a", "type": "tool", "repo": "o/a"}, {"id": "g", "type": "tool", "repo": "o/gone"}]
                before = (folder / "github.json").read_text()
                r = freshness.refresh(Path(d), rows)
                self.assertEqual((folder / "github.json").read_text(), before)
                freshness.refresh(Path(d), rows, write=True)
            self.assertEqual({(c["field"], c["after"]) for c in r["changes"]}, {("name", "new/a"), ("archived", True)})
            self.assertEqual(r["missing"][0]["resource"], "o/gone")
            self.assertEqual(json.loads((folder / "github.json").read_text())["o/gone"]["license"], "MIT")
