"""Offline paired evaluation. Only prompts and synthetic excerpts go to the model."""
import argparse
import hashlib
import itertools
import json
import random
import statistics
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILL = HERE.parents[1] / "skills/tomo/personal/annotated-codebase"
CASES = json.loads((HERE / "cases.json").read_text(encoding="utf8"))


def tasks(repeats=2, seed=42):
    if repeats < 2:
        raise ValueError("Use at least two independent runs")
    guide = (SKILL / "SKILL.md").read_text(encoding="utf8").split("---\n", 2)[-1]
    rows = []
    for case, run, arm in itertools.product(CASES, range(repeats), ("ordinary", "guided")):
        request = "Explain to a %s in at most 180 words. %s\n%s" % (
            case["audience"], case["ask"], case["source"])
        prompt = request if arm == "ordinary" else guide + "\n\n" + request
        rows.append(dict(case=case["id"], run=run, arm=arm, prompt=prompt))
    random.Random(seed).shuffle(rows)
    for i, row in enumerate(rows):
        row["id"] = "q%03d" % i
    return rows


def score(schedule, ratings):
    by_id = {q["id"]: q for q in schedule}
    groups = {}
    for row in ratings:
        name = row["model"].strip()
        q = by_id[row["id"]]
        if not name or row["id"] in groups.setdefault(name, {}):
            raise ValueError("Missing model or duplicate rating")
        for key in ("claims", "correct", "covered"):
            if type(row[key]) is not int or row[key] < 0:
                raise ValueError(key)
        if row["correct"] > row["claims"] or row["covered"] > 3:
            raise ValueError("Invalid counts")
        if row["transfer"] is not None and (type(row["transfer"]) is not int or row["transfer"] not in (0, 1)):
            raise ValueError("Use 0, 1 or null for learner transfer")
        if not isinstance(row["verdict"], str) or not row["verdict"].strip():
            raise ValueError("Missing normalized conclusion")
        groups[name][q["id"]] = row
    if not groups:
        raise ValueError("No results")
    results = {}
    mean = statistics.mean
    for model, group in groups.items():
        if set(group) != set(by_id):
            raise ValueError("Incomplete paired schedule for " + model)
        result = {}
        for arm in ("ordinary", "guided"):
            rows = [row for key, row in group.items() if by_id[key]["arm"] == arm]
            agreement = []
            for case in CASES:
                labels = [r["verdict"] for r in rows if by_id[r["id"]]["case"] == case["id"]]
                agreement.extend(x == y for x, y in itertools.combinations(labels, 2))
            transfer = [r["transfer"] for r in rows]
            result[arm] = dict(accuracy=mean(r["correct"] / max(1, r["claims"]) for r in rows),
                               completeness=mean(r["covered"] / 3 for r in rows),
                               understanding=mean(transfer) if None not in transfer else None,
                               consistency=mean(agreement))
        result["guided_minus_ordinary"] = {
            k: None if v is None or result["ordinary"][k] is None else v - result["ordinary"][k]
            for k, v in result["guided"].items()}
        results[model] = result
    return results


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("--score", type=Path)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--repeats", type=int, default=2)
    args = parser.parse_args()
    folder = args.folder
    if args.score:
        key = json.loads((folder / "key.json").read_text(encoding="utf8"))
        plan = tasks(key["repeats"], key["seed"])
        if key["hash"] != fingerprint(plan):
            raise ValueError("Prompt version changed. Use the original commit.")
        ratings = [json.loads(line) for line in args.score.read_text(encoding="utf8").splitlines()]
        print(json.dumps(score(plan, ratings), indent=2))
        return
    plan = tasks(args.repeats, args.seed)
    folder.mkdir(parents=True, exist_ok=False)
    for row in plan:
        (folder / (row["id"] + ".txt")).write_text(row["prompt"], encoding="utf8")
    key = dict(seed=args.seed, repeats=args.repeats, hash=fingerprint(plan),
               pairs=[{k: v for k, v in r.items() if k != "prompt"} for r in plan])
    (folder / "key.json").write_text(json.dumps(key, indent=2), encoding="utf8")


def fingerprint(plan):
    return hashlib.sha256(json.dumps([CASES, plan], sort_keys=True).encode()).hexdigest()


if __name__ == "__main__":
    main()
