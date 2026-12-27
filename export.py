"""Write Explorer.html, the offline page. Same as: tomo export --format explorer --out Explorer.html"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))
from tomo.engine import Index  # noqa: E402
from tomo.explorer import page  # noqa: E402

index = Index.load(ROOT / "skills" / "tomo" / "index")
(ROOT / "Explorer.html").write_text(page(list(index.resources.values()), index.words), encoding="utf8")
print("Wrote Explorer.html with %d entries. Open it in a browser." % len(index.resources))
