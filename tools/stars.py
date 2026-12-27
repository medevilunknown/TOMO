"""Look for signs of bought stars. python3 tools/stars.py owner/name [owner/name ...] [--json]

Needs the GitHub program `gh`, signed in. Reads public data only.

GitHub no longer lists who starred a project. Its public event feed still shows the newest stars, so
this samples those accounts and compares stars with other activity. Older stars cannot be checked.
No single number proves anything: real people also have empty accounts. The result is a reason to
look closer, never a verdict about a person.
"""
import json
import statistics
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

PAGES = 3  # of 100 events each, the most that GitHub keeps
ENOUGH = 30  # accounts. With fewer, the accounts are not judged
FACTS = """{owner{login} name stargazerCount forkCount createdAt pushedAt isArchived hasIssuesEnabled watchers{totalCount}
 issues{totalCount} pullRequests{totalCount} releases{totalCount} mentionableUsers{totalCount} licenseInfo{spdxId}}"""
USER = "{createdAt followers{totalCount} following{totalCount} repositories(ownerAffiliations:OWNER){totalCount} starredRepositories{totalCount}}"


def gh(*args, data=None):
    try:
        r = subprocess.run(["gh", "api", *args], input=data, capture_output=True, text=True, encoding="utf8", timeout=60)
    except subprocess.TimeoutExpired:
        raise RuntimeError("GitHub did not answer in a minute")
    try:
        return json.loads(r.stdout)
    except ValueError:
        raise RuntimeError((r.stderr or r.stdout).strip()[:200])


def graphql(query):
    return gh("graphql", "--input", "-", data=json.dumps({"query": query})).get("data") or {}


def day(text):
    return datetime.strptime(text[:10], "%Y-%m-%d")


def sample(repo):
    rows = {}
    for page in range(1, PAGES + 1):
        got = gh("repos/%s/events?per_page=100&page=%d" % (repo, page))
        if not isinstance(got, list):
            break
        rows.update({e["actor"]["login"]: e["created_at"] for e in got if e["type"] == "WatchEvent"})
        if len(got) < 100:
            break
    return [(at, login) for login, at in rows.items()]


def accounts(logins):
    out = {}
    for i in range(0, len(logins), 100):
        part = logins[i:i + 100]
        data = graphql("query{" + " ".join("u%d:user(login:%s)%s" % (n, json.dumps(x), USER) for n, x in enumerate(part)) + "}")
        out.update({x: data.get("u%d" % n) for n, x in enumerate(part)})
    return out


def judge(out):
    """Warning signs in the numbers of one project.

    Limits chosen by comparing eight long-established projects with seven obvious star farms. A quarter of the
    newest accounts are empty in both groups, and up to 42% are brand new at trusted projects, so only
    extreme values count. Missing forks and missing conversation separate the groups much better.
    """
    signs = []
    if out["sample"] >= ENOUGH and out["empty"] >= 60:
        signs.append("most newest stars come from empty accounts")
    if out["forks_per_100_stars"] < 1:
        signs.append("very few forks")
    # A project can turn issues off. Then the count says nothing.
    if out.get("issues_on", True) and out["stars"] >= 1000 and out["issues_and_prs"] < out["stars"] / 200:
        signs.append("almost no issues or pull requests")
    return signs


def look(repo):
    owner, name = repo.split("/")
    r = graphql("query{r:repository(owner:%s,name:%s)%s}" % (json.dumps(owner), json.dumps(name), FACTS)).get("r")
    if not r:
        return {"repo": repo, "error": "not found"}
    stars, rows = r["stargazerCount"], sample(repo)
    users = accounts(sorted({u for _, u in rows}))
    seen = [(day(at), users[u]) for at, u in rows if users.get(u)]
    share = lambda test: round(100 * sum(map(test, seen)) / len(seen)) if seen else None
    count = lambda u, k: u[k]["totalCount"]
    out = {"repo": r["owner"]["login"] + "/" + r["name"], "stars": stars, "created": r["createdAt"][:10], "sample": len(seen),
           # Accounts that show no life of their own.
           "empty": share(lambda x: count(x[1], "followers") == 0 and count(x[1], "repositories") == 0),
           "new_accounts": share(lambda x: (x[0] - day(x[1]["createdAt"])).days <= 30),
           "one_star_only": share(lambda x: count(x[1], "starredRepositories") <= 2),
           "median_followers": statistics.median(count(u, "followers") for _, u in seen) if seen else None,
           "gone": len({u for _, u in rows}) - len([1 for u in users.values() if u]),
           # Real use leaves other traces.
           "forks_per_100_stars": round(100 * r["forkCount"] / max(stars, 1), 1), "watchers": r["watchers"]["totalCount"],
           "issues_and_prs": r["issues"]["totalCount"] + r["pullRequests"]["totalCount"], "people": r["mentionableUsers"]["totalCount"],
           "releases": r["releases"]["totalCount"], "last_push": r["pushedAt"][:10], "archived": r["isArchived"], "issues_on": r["hasIssuesEnabled"], "license": (r["licenseInfo"] or {}).get("spdxId")}
    signs = judge(out)
    out["signs"], out["reading"] = signs, "suspicious" if len(signs) >= 2 else "look closer" if signs else "no warning signs"
    return out


def safe(repo):
    try:
        return look(repo)
    except (RuntimeError, ValueError, KeyError, TypeError) as e:
        return {"repo": repo, "error": str(e)[:200]}


if __name__ == "__main__":
    names = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not names or any(n.count("/") != 1 for n in names):
        sys.exit(__doc__)
    with ThreadPoolExecutor(4) as pool:
        for row in pool.map(safe, names):
            if "--json" in sys.argv:
                print(json.dumps(row), flush=True)
            elif row.get("error"):
                print("%-42s %s" % (row["repo"], row["error"]))
            else:
                print("%(repo)-42s %(stars)7d stars | newest %(sample)d: empty %(empty)s%% new %(new_accounts)s%% one-star %(one_star_only)s%% followers %(median_followers)s | forks/100 %(forks_per_100_stars)s issues+PRs %(issues_and_prs)d people %(people)d | %(reading)s" % row
                      + (": " + ", ".join(row["signs"]) if row["signs"] else ""), flush=True)
