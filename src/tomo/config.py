"""Settings and the local activity log. Everything stays in one folder that the user controls."""
import json
import os
import time
from pathlib import Path

DEFAULTS = {"budget": "balanced", "offline": False, "disabled_categories": [], "disabled_types": [],
            "integrations": {"github": True, "huggingface": True, "revim": True}}


class ConfigError(Exception):
    pass


def home():
    """TOMO_HOME, or ~/.config/tomo. Created only when something is written."""
    return Path(os.environ.get("TOMO_HOME") or Path.home() / ".config" / "tomo").expanduser()


def load(path=None):
    path = Path(path) if path else home() / "config.json"
    out = json.loads(json.dumps(DEFAULTS))
    if path.is_file():
        try:
            data = json.loads(path.read_text(encoding="utf8"))
        except ValueError as e:
            raise ConfigError("%s is not valid JSON: %s" % (path, e))
        if not isinstance(data, dict):
            raise ConfigError("%s must hold a JSON object" % path)
        for key, value in data.items():
            if key not in DEFAULTS or type(value) is not type(DEFAULTS[key]):
                raise ConfigError("%s: unknown or wrongly typed setting '%s'" % (path, key))
            if key == "integrations":
                out[key].update(value)
            else:
                out[key] = value
    return out


def save(settings, path=None):
    path = Path(path) if path else home() / "config.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(settings, indent=2, sort_keys=True) + "\n", encoding="utf8")
    return path


def log(action, **details):
    """Record a change that TOMO made on this computer. Nothing is sent anywhere."""
    folder = home()
    folder.mkdir(parents=True, exist_ok=True)
    row = dict({"at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "action": action}, **details)
    with open(folder / "log.jsonl", "a", encoding="utf8") as fh:
        fh.write(json.dumps(row, ensure_ascii=False) + "\n")
