"""Keep facts current. `refresh` updates machine-read evidence, `check` tests links and quotes.

Neither changes anything a person wrote. Differences are reported for review.
"""
import datetime
import html
import json
import re
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from threading import Semaphore
from urllib.parse import quote, urlsplit

from . import net

QUERY = "nameWithOwner isArchived isFork pushedAt primaryLanguage{name} licenseInfo{spdxId} latestRelease{tagName publishedAt}"


def today():
    return datetime.datetime.now(datetime.timezone.utc).date().isoformat()


def github_facts(repos, token):
    """Read many repositories with few requests. Needs a token because the endpoint does."""
    out, errors = {}, {}
    repos = sorted(repos)
    for i in range(0, len(repos), 60):
        batch = repos[i:i + 60]
        body = "query{" + " ".join('r%d:repository(owner:%s,name:%s){%s}' % ((n,) + tuple(json.dumps(x) for x in r.split("/", 1)) + (QUERY,)) for n, r in enumerate(batch)) + "}"
        data = json.loads(net.fetch("https://api.github.com/graphql", data=json.dumps({"query": body}).encode(), token=token, timeout=40)[2])
        if not data.get("data"):
            raise net.NetError("GitHub did not answer the query: %s" % str(data.get("message") or data.get("errors"))[:200])
        for n, r in enumerate(batch):
            d = data["data"].get("r%d" % n)
            if not d:
                errors[r] = "not found"
                continue
            out[r] = d
    return out, errors


def merge_github(old, d):
    """New evidence in the stored shape. Keeps the old record's keys so the diff stays small."""
    lic, rel = (d.get("licenseInfo") or {}).get("spdxId"), d.get("latestRelease") or {}
    new = dict(old, name=d["nameWithOwner"], license="other" if lic == "NOASSERTION" else lic or "unknown", archived=bool(d.get("isArchived")), last_push=(d.get("pushedAt") or "")[:10], checked=today())
    for key, value in (("language", (d.get("primaryLanguage") or {}).get("name")), ("release", rel.get("tagName"))):
        if value:
            new[key] = value
        else:
            new.pop(key, None)
    return new


# Only these fields. The full answer lists every file and can be many megabytes.
HUB_FIELDS = "?" + "&".join("expand[]=" + f for f in ("cardData", "tags", "gated", "sha", "lastModified"))


def hub_license(d):
    """The most exact name. Cards often say 'other' and give the real name in license_name."""
    card = d.get("cardData") if isinstance(d.get("cardData"), dict) else {}
    named = card.get("license") or [t.split(":", 1)[1] for t in d.get("tags") or [] if t.startswith("license:")]
    names = [str(x) for x in (named if isinstance(named, list) else [named])]
    if names == ["other"] and card.get("license_name"):
        names = [str(card["license_name"])]
    return ", ".join(names)[:80] or "unknown"


def hub_facts(items):
    def one(item):
        hub_id, kind = item
        try:
            return hub_id, net.get_json("https://huggingface.co/api/%s/%s%s" % (kind, quote(hub_id), HUB_FIELDS)), None
        except net.NetError as e:
            return hub_id, None, str(e)
    with ThreadPoolExecutor(6) as pool:
        return list(pool.map(one, items))


def merge_hub(old, d):
    new = dict(old, license=hub_license(d), gated=d.get("gated") or False, last_modified=(d.get("lastModified") or "")[:10], checked=today())
    if d.get("sha"):
        new["revision"] = d["sha"]
    return new


WATCH = ("name", "license", "archived", "gated")


def refresh(root, rows, write=False):
    """Return a report of upstream changes. With write=True also store the new evidence."""
    token = net.github_token()
    if not token:
        raise net.NetError("Set TOMO_GITHUB_TOKEN to a token without any scopes. GitHub's GraphQL endpoint requires one.")
    folder, report = root / "registry" / "evidence", {"changes": [], "missing": [], "checked": 0}
    gh, hf = (json.loads((folder / (n + ".json")).read_text(encoding="utf8")) for n in ("github", "huggingface"))
    found, errors = github_facts({r["repo"] for r in rows if r.get("repo")}, token)
    new_gh = {k: merge_github(gh.get(k, {}), d) for k, d in found.items()}
    items = [(r["hub_id"], "datasets" if r["type"] == "dataset" else "models") for r in rows if r.get("hub_id")]
    new_hf = {}
    for hub_id, d, error in hub_facts(items):
        if error:
            errors[hub_id] = error
        else:
            new_hf[hub_id] = merge_hub(hf.get(hub_id, {}), d)
    for old, new in ((gh, new_gh), (hf, new_hf)):
        for key, facts in sorted(new.items()):
            for field in WATCH:
                if key in old and old[key].get(field) != facts.get(field):
                    report["changes"].append({"resource": key, "field": field, "before": old[key].get(field), "after": facts.get(field)})
    report["missing"] = [{"resource": k, "reason": v} for k, v in sorted(errors.items())]
    report["checked"] = len(new_gh) + len(new_hf)
    if write:
        for name, old, new in (("github", gh, new_gh), ("huggingface", hf, new_hf)):
            # Keep the last known facts for anything that could not be read.
            merged = dict({k: v for k, v in old.items() if k in errors}, **new)
            (folder / (name + ".json")).write_text(json.dumps(merged, indent=1, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf8")
    return report


def squeeze(text):
    return re.sub(r"[\W_]+", "", text.lower())


def page_text(raw):
    raw = re.sub(r"(?is)<(script|style)\b.*?</\1>", " ", raw)
    return html.unescape(re.sub(r"<[^>]+>", " ", raw))


def links(rows):
    """Every human-chosen address with the entries that use it and the quotes that must be on it."""
    out = {}
    for r in rows:
        for s in r.get("sources") or []:
            item = out.setdefault(s["url"], {"ids": [], "quotes": []})
            item["ids"].append(r["id"])
            if s.get("quote"):
                item["quotes"].append((r["id"], s["quote"]))
        if r.get("url") and not r.get("repo") and not r.get("hub_id"):
            out.setdefault(r["url"], {"ids": [], "quotes": []})["ids"].append(r["id"])
    return out


def check(rows, workers=8):
    """Open every source once. Separate broken links from sites that refuse automated readers."""
    todo = links(rows)
    turns = defaultdict(lambda: Semaphore(2))  # be polite: at most two requests to one site at a time
    for url in todo:
        turns[urlsplit(url).netloc]

    def polite(pair):
        with turns[urlsplit(pair[0]).netloc]:
            return one(pair)

    def one(pair):
        url, item = pair
        out = {"url": url, "ids": item["ids"], "state": "ok", "detail": ""}
        try:
            final, _, body = net.fetch(url, limit=12_000_000, timeout=25)
            if urlsplit(final)._replace(fragment="", query="").geturl().rstrip("/") != urlsplit(url)._replace(fragment="", query="").geturl().rstrip("/"):
                out["detail"] = "now at " + final
            if item["quotes"]:
                text = squeeze(page_text(body.decode("utf8", "replace")))
                lost = [i for i, q in item["quotes"] if squeeze(q) not in text]
                if lost:
                    out.update(state="quote missing", detail="The quoted text is no longer on the page for " + ", ".join(lost))
        except net.NetError as e:
            out.update(state="broken" if e.status in (404, 410) else "could not check", detail=str(e))
        return out
    with ThreadPoolExecutor(workers) as pool:
        return sorted(pool.map(polite, todo.items()), key=lambda o: (o["state"] == "ok", o["url"]))


def stale(rows, days=180):
    limit = (datetime.date.fromisoformat(today()) - datetime.timedelta(days=days)).isoformat()
    return [{"id": r["id"], "last_verified": r["last_verified"]} for r in rows if r.get("last_verified") and r["last_verified"] < limit]


def report_markdown(refreshed, checked, old):
    out = "# Registry maintenance report\n\n%s. A person decides what to change. Nothing in `registry/` was edited except machine-read evidence.\n\n" % today()
    if refreshed:
        out += "## Upstream changes\n\n" + ("".join("- `%s`: %s changed from `%s` to `%s`\n" % (c["resource"], c["field"], c["before"], c["after"]) for c in refreshed["changes"]) or "None.\n")
        out += "\n## Not found upstream\n\n" + ("".join("- `%s`: %s\n" % (m["resource"], m["reason"]) for m in refreshed["missing"]) or "None.\n")
    if checked is not None:
        bad = [c for c in checked if c["state"] != "ok"]
        out += "\n## Links and quotes\n\n%d addresses opened, %d need a look.\n\n" % (len(checked), len(bad))
        out += "".join("- **%s** %s (%s) used by %s\n" % (c["state"], c["url"], c["detail"], ", ".join("`%s`" % i for i in c["ids"][:4])) for c in bad)
    if old is not None:
        out += "\n## Not verified for 180 days\n\n" + ("".join("- `%s`: %s\n" % (o["id"], o["last_verified"]) for o in old[:60]) or "None.\n")
    return out
