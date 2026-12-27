"""Recommend an AI setup for a goal and this computer. Hardware facts stay on the computer."""
import os
import platform
import shutil
import subprocess


def _run(*command):
    """Run one fixed, read-only system command."""
    if not shutil.which(command[0]):
        return ""
    try:
        return subprocess.run(command, capture_output=True, text=True, timeout=5).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ""


def detect():
    system = {"Darwin": "macos", "Linux": "linux", "Windows": "windows"}.get(platform.system(), "unknown")
    out = {"os": system, "arch": platform.machine().lower(), "ram_gb": None, "gpu": None, "vram_gb": None}
    try:
        if system == "macos":
            out["ram_gb"] = round(int(_run("sysctl", "-n", "hw.memsize") or 0) / 2**30) or None
            out["gpu"] = "apple" if out["arch"] == "arm64" else None
        elif system == "linux":
            out["ram_gb"] = round(os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 2**30)
        elif system == "windows":
            import ctypes

            class Status(ctypes.Structure):
                _fields_ = [("length", ctypes.c_ulong), ("load", ctypes.c_ulong)] + [(n, ctypes.c_ulonglong) for n in ("total", "avail", "tp", "ap", "tv", "av", "ae")]
            s = Status()
            s.length = ctypes.sizeof(Status)
            ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(s))
            out["ram_gb"] = round(s.total / 2**30)
    except (ValueError, OSError, AttributeError):
        pass
    memory = _run("nvidia-smi", "--query-gpu=memory.total", "--format=csv,noheader,nounits").splitlines()
    if memory and memory[0].strip().isdigit():
        out["gpu"], out["vram_gb"] = "nvidia", round(int(memory[0]) / 1024)
    return out


def fit(setup, computer):
    """Return (fits | unlikely | unknown, reasons)."""
    need, reasons, state = setup.get("hardware") or {}, [], "fits"
    if need.get("os") and computer.get("os") != "unknown":
        if not {computer["os"], "any"} & {o.lower() for o in need["os"]}:
            return "unlikely", ["Written for " + ", ".join(need["os"])]
        reasons.append("Supports " + computer["os"])
    for key, have, label in (("min_ram_gb", computer.get("ram_gb"), "memory"), ("min_vram_gb", computer.get("vram_gb"), "video memory")):
        want = need.get(key)
        if not want:
            continue
        if have is None and key == "min_vram_gb" and computer.get("gpu") == "apple":
            have = computer.get("ram_gb")
        if have is None:
            state = "unknown" if state == "fits" else state
            reasons.append("Needs %g GB %s. Yours could not be read" % (want, label))
        elif have < want:
            state = "unlikely"
            reasons.append("Needs %g GB %s, this computer has %g GB" % (want, label, have))
        else:
            reasons.append("%g GB %s is enough for the stated minimum of %g GB" % (have, label, want))
    return state, reasons


def recommend(index, goal, computer, budget=None, offline=False, limit=3):
    hits = {h["id"]: h for h in index.search(goal, limit=30, types=("setup",))} if goal else {}
    rows = []
    for r in index.resources.values():
        if r["type"] != "setup" or (offline and not r.get("offline")) or (budget and r.get("cost") not in (("free",) if budget == "free" else (budget, "free"))):
            continue
        if goal and r["id"] not in hits:
            continue
        state, reasons = fit(r, computer)
        rows.append(({"fits": 0, "unknown": 1, "unlikely": 2}[state], -hits.get(r["id"], {}).get("score", 0), r["id"], state, reasons))
    out = []
    for _, _, rid, state, reasons in sorted(rows)[:limit]:
        r = index.resources[rid]
        out.append({"id": rid, "name": r["name"], "summary": r["summary"], "fit": state, "reasons": reasons, "cost": r.get("cost"), "cost_note": r.get("cost_note"),
                    "required": r.get("required_software"), "install": r.get("install"), "verify": r.get("verify"), "remove": r.get("remove"),
                    "limitations": r.get("limitations"), "verification_status": r["verification_status"]})
    return out
