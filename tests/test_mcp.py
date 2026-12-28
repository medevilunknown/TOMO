import io
import json
import subprocess
import sys
import unittest

from .base import INDEX, ROOT, HomeCase
from tomo.mcp import LEGACY, MODERN, TOOLS, Server, check, serve

META = {"io.modelcontextprotocol/protocolVersion": MODERN, "io.modelcontextprotocol/clientInfo": {"name": "test", "version": "1"}, "io.modelcontextprotocol/clientCapabilities": {}}
WANTED = "tomo_search tomo_get_resource tomo_find_skill tomo_find_repository tomo_find_tool tomo_find_model tomo_find_setup tomo_explain_term tomo_translate tomo_recommend_workflow tomo_get_harness tomo_compose_harness tomo_check_result tomo_get_related tomo_check_compatibility tomo_get_current_practice tomo_generate_prompt tomo_suggest_resources".split()
CALLS = {"tomo_search": {"query": "my attacks feel weak"}, "tomo_get_resource": {"id": "gaming.game-feel.hit-stop"}, "tomo_find_skill": {"query": "launch readiness"}, "tomo_find_repository": {"query": "3d browser"},
         "tomo_find_tool": {"query": "animation library react"}, "tomo_find_model": {"query": "offline coding"}, "tomo_find_setup": {"query": "offline coding macbook"}, "tomo_explain_term": {"term": "background stretches"},
         "tomo_recommend_workflow": {"goal": "create a multiplayer mobile game"}, "tomo_get_harness": {"task": "prepare my app for launch"},
         "tomo_compose_harness": {"request": "my hits feel weak", "intent": "improve", "areas": ["gaming"], "terms": ["hit stop"]}, "tomo_check_result": {"checks": [{"id": "c1", "text": "Tests pass"}], "evidence": {"c1": {"passed": True, "evidence": "12 tests passed"}}},
         "tomo_get_related": {"id": "project.motion"}, "tomo_translate": {"wish": "i want realistic graphics in my game"},
         "tomo_check_compatibility": {"ids": ["project.motion", "project.gsap"], "platform": "React"}, "tomo_get_current_practice": {"code": "color.withOpacity(0.5)"},
         "tomo_generate_prompt": {"id": "prompt.creative.product-key-frame", "values": {"product": "a clay mug"}}, "tomo_suggest_resources": {"task": "animated landing page", "using": ["GSAP"]}}


def ask(server, method, params=None, meta=META, mid=1):
    params = dict(params or {}, **({"_meta": meta} if meta else {}))
    return server.handle({"jsonrpc": "2.0", "id": mid, "method": method, "params": params})


class Protocol(unittest.TestCase):
    def setUp(self):
        self.s = Server(INDEX)

    def test_modern(self):
        d = ask(self.s, "server/discover")["result"]
        self.assertEqual((d["resultType"], d["supportedVersions"]), ("complete", [MODERN]))
        listed = ask(self.s, "tools/list")["result"]
        self.assertEqual([t["name"] for t in listed["tools"]], WANTED)
        self.assertTrue(all(t["annotations"]["readOnlyHint"] for t in listed["tools"]))
        self.assertIn("ttlMs", listed)
        bad = ask(self.s, "tools/list", meta={"io.modelcontextprotocol/protocolVersion": "1999-01-01"})
        self.assertEqual((bad["error"]["code"], bad["error"]["data"]["requested"]), (-32022, "1999-01-01"))
        self.assertEqual(ask(self.s, "ping")["error"]["code"], -32601)

    def test_legacy(self):
        for v in LEGACY:
            s = Server(INDEX)
            r = ask(s, "initialize", {"protocolVersion": v, "capabilities": {}, "clientInfo": {}}, None)["result"]
            self.assertEqual(r["protocolVersion"], v)
            self.assertIsNone(s.handle({"jsonrpc": "2.0", "method": "notifications/initialized"}))
            self.assertEqual(ask(s, "ping", None, None)["result"], {})
            self.assertNotIn("resultType", ask(s, "tools/list", None, None)["result"])

    def test_needs_a_version(self):
        self.assertIn("error", ask(self.s, "tools/list", None, None))

    def test_every_tool(self):
        self.assertEqual(set(CALLS), set(TOOLS))
        for name, args in CALLS.items():
            with self.subTest(name):
                r = ask(self.s, "tools/call", {"name": name, "arguments": args})["result"]
                self.assertFalse(r["isError"], r["content"])
                self.assertEqual(json.loads(r["content"][0]["text"]), r["structuredContent"])
                self.assertTrue(r["structuredContent"].get("results", True), "empty answer")

    def test_bad_input_is_a_tool_error(self):
        for name, args in (("tomo_search", {}), ("tomo_search", {"query": "x" * 601}), ("tomo_search", {"query": "ok", "path": "/etc"}), ("tomo_search", {"query": "hello", "limit": True}), ("tomo_search", {"query": "hello", "limit": 999}),
                           ("tomo_get_resource", {"id": "../../etc/passwd"}), ("tomo_get_harness", {}), ("tomo_generate_prompt", {"id": "project.revim"}), ("tomo_check_compatibility", {"ids": []}), ("tomo_search", {"query": "hello", "types": ["virus"]}),
                           ("tomo_generate_prompt", {"id": "prompt.creative.product-key-frame", "values": {"product": 5}}), ("tomo_search", [])):
            with self.subTest(args):
                self.assertTrue(ask(self.s, "tools/call", {"name": name, "arguments": args} if args != [] else {"name": name, "arguments": [1]})["result"]["isError"])
        self.assertEqual(ask(self.s, "tools/call", {"name": "shell"})["error"]["code"], -32602)

    def test_disabled_categories_stay_hidden(self):
        s = Server(INDEX, exclude_categories=("gaming",))
        self.assertTrue(all(not r["id"].startswith("gaming.") for r in s.call("tomo_search", {"query": "attacks feel weak", "limit": 20})["structuredContent"]["results"]))
        self.assertTrue(s.call("tomo_get_resource", {"id": "gaming.game-feel.hit-stop"})["isError"])
        self.assertTrue(all(r["category"] != "gaming" for r in (INDEX.resources[x["id"]] for x in s.call("tomo_get_related", {"id": "project.motion", "depth": 3, "limit": 20})["structuredContent"]["results"])))
        out = s.call("tomo_explain_term", {"term": "hit stop"})
        self.assertTrue(out["isError"] or not out["structuredContent"]["id"].startswith("gaming."))

    def test_budget(self):
        size = lambda b: len(self.s.call("tomo_search", {"query": "react", "limit": 20, "budget": b})["content"][0]["text"])
        self.assertLess(size("minimal"), size("deep"))
        self.assertLess(size("minimal"), 2600)

    def test_stream_survives_garbage(self):
        lines = [b"not json", b"[]", b"5", b'{"jsonrpc":"2.0"}', b"\xff\xfe", b"[" * 60000, b'{"jsonrpc":"2.0","id":null,"method":"x"}', b"x" * 1100000, json.dumps({"jsonrpc": "2.0", "id": 7, "method": "server/discover", "params": {"_meta": META}}).encode()]
        out = io.BytesIO()
        serve(self.s, io.BytesIO(b"\n".join(lines) + b"\n"), out)
        replies = [json.loads(x) for x in out.getvalue().splitlines()]
        self.assertEqual(replies[-1]["id"], 7)
        self.assertTrue(all("error" in r for r in replies[:-1]))

    def test_check(self):
        self.assertIsNone(check({"a": 1}, {"type": "object", "properties": {"a": {"type": "integer"}}}))
        self.assertIn("unknown", check({"b": 1}, {"type": "object", "properties": {}, "additionalProperties": False}))

    def test_reads_only_the_index(self):
        source = (ROOT / "src" / "tomo" / "mcp.py").read_text(encoding="utf8")
        for word in ("subprocess", "urllib", "socket", "open(", "os.environ", "eval(", "exec("):
            self.assertNotIn(word, source)


class Process(HomeCase):
    def test_both_entry_points(self):
        msg = (json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"_meta": META, "name": "tomo_search", "arguments": {"query": "paer fisal rahe hai"}}}) + "\n").encode()
        for command in ([sys.executable, "-m", "tomo", "mcp", "serve"], [sys.executable, str(ROOT / "skills" / "tomo" / "tomo.py"), "mcp"]):
            r = subprocess.run(command, input=msg, capture_output=True, env=self.env, cwd=self.tmp, timeout=30)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(json.loads(r.stdout)["result"]["structuredContent"]["results"][0]["id"], "gaming.game-feel.foot-planting")


try:
    import mcp as sdk
    SDK = hasattr(sdk, "ClientSession")
except ImportError:
    SDK = False


@unittest.skipUnless(SDK, "needs the official SDK: python -m pip install mcp")
class OfficialClient(HomeCase):
    def test_official_client(self):
        import asyncio
        from mcp import ClientSession, StdioServerParameters
        from mcp.client.stdio import stdio_client

        async def talk():
            async with stdio_client(StdioServerParameters(command=sys.executable, args=["-m", "tomo", "mcp", "serve"], env=self.env)) as (r, w):
                async with ClientSession(r, w) as session:
                    await session.initialize()
                    tools = await session.list_tools()
                    names = [t.name for t in tools.tools]
                    results = [await session.call_tool(n, a) for n, a in CALLS.items()]
                    return names, results
        names, results = asyncio.run(asyncio.wait_for(talk(), 60))
        self.assertEqual(names, WANTED)
        self.assertFalse(any(getattr(r, "isError", getattr(r, "is_error", False)) for r in results))
