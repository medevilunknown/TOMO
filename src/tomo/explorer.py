"""Build the offline explorer: one HTML file with every entry, no server and no tracking."""
import base64
import json
from pathlib import Path

from .engine import BUILD, CLEAR, FIELDS, GUESS, KIND_WORDS, PICTURE, STOP_STEMS

WEB = Path(__file__).resolve().parent / "web"


def constants():
    return {"fields": FIELDS, "stop": sorted(STOP_STEMS), "kinds": KIND_WORDS, "clear": CLEAR, "guess": GUESS, "picture": PICTURE.pattern, "build": BUILD.pattern}


def page(rows, synonyms):
    # "<" is escaped so that no entry can close the script element.
    safe = lambda value: json.dumps(value, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
    text = (WEB / "explorer.html").read_text(encoding="utf8")
    parts = {"/*SEARCH*/": (WEB / "search.js").read_text(encoding="utf8"), "/*CONSTANTS*/null": safe(constants()), "/*SYNONYMS*/null": safe(synonyms)}
    for f in sorted(WEB.glob("*.webp")) + sorted(WEB.glob("*.png")):
        parts["IMG_" + f.stem.upper().replace("-", "_") + "_"] = "data:image/%s;base64,%s" % (f.suffix[1:], base64.b64encode(f.read_bytes()).decode())
    for key, value in parts.items():
        text = text.replace(key, value)
    return text.replace("/*ROWS*/null", safe(rows))
