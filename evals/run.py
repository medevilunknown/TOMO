"""Measure search quality and cost. python3 evals/run.py [--json]"""
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from tomo.engine import Index, brief, estimate_tokens  # noqa: E402

SETS = ("required", "multilingual", "held_out", "goals", "goals_held_out", "goals_independent")
FOLDER = ROOT / "skills" / "tomo" / "index"


def score(index, cases, k=5):
    top = found = reciprocal = precision = tokens = 0
    missed = []
    for query, good in cases:
        ids = [h["id"] for h in index.search(query, limit=k)]
        ranks = [i for i, x in enumerate(ids) if x in good]
        top += bool(ranks and ranks[0] == 0)
        found += bool(ranks)
        reciprocal += 1 / (ranks[0] + 1) if ranks else 0
        precision += len(ranks) / len(ids) if ids else 0
        tokens += sum(estimate_tokens(brief(h)) for h in index.search(query, limit=k))
        if not ranks:
            missed.append({"query": query, "got": ids[:3]})
    n = len(cases)
    return {"queries": n, "top_1": round(top / n, 3), "success_at_5": round(found / n, 3), "mrr": round(reciprocal / n, 3), "precision_of_results": round(precision / n, 3), "tokens_per_answer": round(tokens / n), "missed": missed}


def run():
    data = json.loads((ROOT / "evals" / "queries.json").read_text(encoding="utf8"))
    start = time.perf_counter()
    index = Index.load(FOLDER)
    load = time.perf_counter() - start
    unknown = sorted({i for s in SETS for _, good in data[s] for i in good if i not in index.resources})
    out = {s: score(index, data[s]) for s in SETS}
    queries = [q for s in out for q, _ in data[s]]
    times = []
    for _ in range(5):
        for q in queries:
            t = time.perf_counter()
            index.search(q)
            times.append((time.perf_counter() - t) * 1000)
    times.sort()
    out.update(off_topic=len(data["off_topic"]), off_topic_answered=[q for q in data["off_topic"] if any(h["confidence"] != "weak" for h in index.search(q))],
               false_answers=[q for q in data["nothing"] if index.search(q)], entries=len(index.resources), index_bytes=sum(p.stat().st_size for p in FOLDER.iterdir()),
               load_ms=round(load * 1000, 1), median_ms=round(times[len(times) // 2], 2), p95_ms=round(times[int(len(times) * .95)], 2), labels_not_in_registry=unknown)
    return out


if __name__ == "__main__":
    result = run()
    if "--json" in sys.argv:
        print(json.dumps(result, indent=1, ensure_ascii=False))
    else:
        for s in SETS:
            r = result[s]
            print("%-17s %2d queries  top result useful %.0f%%  useful in first five %.0f%%  MRR %.2f  about %d tokens" % (s, r["queries"], 100 * r["top_1"], 100 * r["success_at_5"], r["mrr"], r["tokens_per_answer"]))
            for m in r["missed"]:
                print("                  missed: %s -> %s" % (m["query"], ", ".join(m["got"]) or "nothing"))
        print("%(entries)d entries, load %(load_ms)s ms, median search %(median_ms)s ms, 95th percentile %(p95_ms)s ms, answers to nonsense: %(false_answers)s" % result)
        print("%d of %d off-topic questions got an answer that looks useful: %s" % (len(result["off_topic_answered"]), result["off_topic"], ", ".join(result["off_topic_answered"]) or "none"))
        if result["labels_not_in_registry"]:
            print("Labels that do not exist:", ", ".join(result["labels_not_in_registry"]))
