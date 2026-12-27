import json
import unittest

from .base import FIX, INDEX, HomeCase
from tomo import revim


class Adapter(HomeCase):
    """Uses two maps copied from the Revim repository (Apache-2.0)."""

    def test_real_maps(self):
        for name in ("social-app", "social"):
            out = revim.context(FIX / "revim" / (name + ".revim"), INDEX)
            self.assertEqual(out["contract"], "tomo.revim/1")
            self.assertGreater(out["summary"]["nodes"], 0)
            self.assertTrue(all(s["resource"] in INDEX.resources and s["reason"] for s in out["suggestions"]))

    def test_edits_only_add_notes(self):
        data = revim.load(FIX / "revim" / "social-app.revim")
        ids = {n["id"] for n in data["nodes"]}
        edits = revim.edits(revim.suggest(data, INDEX))
        self.assertTrue(edits)
        self.assertTrue(all(set(e) == {"op", "id", "text"} and e["op"] == "annotate" and e["id"] in ids for e in edits))

    def test_other_versions_and_damage(self):
        for body in ("nope", "[]", '{"nodes": 1}', json.dumps({"formatVersion": "2.0", "nodes": []})):
            p = self.tmp / "architecture.revim"
            p.write_text(body)
            self.assertRaises(revim.RevimError, revim.load, self.tmp)
        p.write_text(json.dumps({"formatVersion": "1.3", "nodes": [None, {"id": "x", "kind": "external"}, {"kind": "data"}], "relationships": [3]}))
        revim.context(self.tmp, INDEX)
        p.unlink()
        self.assertRaisesRegex(revim.RevimError, "github.com/medevilunknown/revim", revim.load, self.tmp)


if __name__ == "__main__":
    unittest.main()
