"""Run every test: python3 tests.py. Parts run at the same time and need no packages; more tests run with '.[dev]'."""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
names = [p.stem for p in sorted((ROOT / "tests").glob("test_*.py")) if p.stem != "test_cli"]
names += ["test_cli." + c for c in re.findall(r"^class (\w+)", (ROOT / "tests" / "test_cli.py").read_text(encoding="utf8"), re.M)]  # the slow part, split
parts = {n: subprocess.Popen([sys.executable, "-m", "unittest", "tests." + n], cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf8", errors="replace")
         for n in names}
failed = []
for name, process in parts.items():
    out = process.communicate()[0]
    print("%-24s %s" % (name, " ".join(out.strip().splitlines()[-3:]).replace("-" * 70, "").strip()))
    if process.returncode:
        failed.append(name)
        print(out)
print("Failed: " + ", ".join(failed) if failed else "All parts passed")
sys.exit(bool(failed))
