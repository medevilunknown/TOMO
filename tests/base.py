"""Shared helpers. The runtime tests need only Python; maintainer tests skip without PyYAML and jsonschema."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
FIX = ROOT / "tests" / "fixtures"
from tomo.engine import Index  # noqa: E402

INDEX = Index.load(ROOT / "skills" / "tomo" / "index")
try:
    import jsonschema  # noqa: F401
    import yaml  # noqa: F401
    DEV = True
except ImportError:
    DEV = False
dev = unittest.skipUnless(DEV, "needs PyYAML and jsonschema: python -m pip install -e '.[dev]'")


class HomeCase(unittest.TestCase):
    """Every test gets its own settings folder and home, so nothing on the computer changes."""

    def setUp(self):
        self._dir = tempfile.TemporaryDirectory()
        self.addCleanup(self._dir.cleanup)
        self.tmp = Path(self._dir.name).resolve()
        self.env = dict(os.environ, TOMO_HOME=str(self.tmp / "tomo"), HOME=str(self.tmp), USERPROFILE=str(self.tmp), PYTHONPATH=str(ROOT / "src"), PYTHONUTF8="1")
        old = {k: os.environ.get(k) for k in ("TOMO_HOME", "HOME", "USERPROFILE")}
        for k in old:
            os.environ[k] = self.env[k]
        self.addCleanup(lambda: [os.environ.__setitem__(k, v) if v is not None else os.environ.pop(k, None) for k, v in old.items()])

    def cli(self, *args, code=0, cwd=None):
        r = subprocess.run([sys.executable, "-m", "tomo", *map(str, args)], capture_output=True, text=True, encoding="utf8", env=self.env, cwd=cwd or self.tmp, timeout=60)
        if code is not None:
            self.assertEqual(r.returncode, code, r.stdout[-800:] + r.stderr[-800:])
        return r

    def data(self, *args, **kw):
        return json.loads(self.cli(*args, "--json", **kw).stdout)
