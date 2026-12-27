"""Live, read-only search of the public Hugging Face Hub. Never downloads weights."""
from urllib.parse import urlencode

from . import net

PAGES = {"hub": "https://huggingface.co", "models": "https://huggingface.co/models", "datasets": "https://huggingface.co/datasets",
         "spaces": "https://huggingface.co/spaces", "docs": "https://huggingface.co/docs", "papers": "https://huggingface.co/papers"}


def search(query, kind="models", limit=5):
    rows = net.get_json("https://huggingface.co/api/%s?%s" % (kind, urlencode({"search": query, "limit": min(int(limit), 20), "sort": "downloads", "full": "true"})))
    out = []
    for r in rows:
        tags = r.get("tags") or []
        out.append({"id": r["id"], "url": "https://huggingface.co/%s%s" % ("" if kind == "models" else kind + "/", r["id"]), "task": r.get("pipeline_tag"),
                    "license": next((t.split(":", 1)[1] for t in tags if t.startswith("license:")), "unknown"), "gated": bool(r.get("gated")),
                    "last_modified": (r.get("lastModified") or "")[:10], "source": "live Hub search, not reviewed by TOMO"})
    return out
