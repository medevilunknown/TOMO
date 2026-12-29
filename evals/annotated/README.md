# Does the explanation help?

Status — protocol and scorer tested. No independent model or reader results yet. A passing software test is not evidence that the skill improves explanations.

Run `python evals/annotated/benchmark.py study` in a checkout. This writes 52 prompt files and a private assignment key. There are 13 public diagnostic cases, two conditions and two repeats by default. Use --repeats 5 for a larger pilot. The guided arm prepends the skill body. It measures the core instructions alone, without optional files, tools or retrieval. Both arms have identical source excerpts, audiences and word limits.

1. For each available model give only the text of one qNNN.txt at a time to a fresh session. Disable inherited project context. Hold model version, temperature, token cap and tool access fixed across arms. Record these settings, revision, date, seed, latency and output with each ID. Count a refusal as a response. Log transport errors separately and retry both sides of affected pairs before analysis.
2. Keep the key with the coordinator. Give two reviewers only the anonymized answer, excerpt, case ID and three reference facts. Resolve disagreements before scoring. Treat each distinct factual assertion or diagram edge once. Unsupported assertions count against accuracy. A diagram implying a call from an import is incorrect. Record the number of correct statements, total claims, and how many reference facts the response got right. A blank answer gets zero accuracy and coverage.
3. Before reading results, set a shared vocabulary for each case's main verdict (for example established, contradicted, insufficient evidence, omitted). Use the same labels across models. Consistency is the proportion of repeat pairs with matching labels within a case. A consistently wrong answer can score highly on this metric.
4. Randomly assign comparable readers to conditions. Never show one reader both explanations for the same case. Hide the explanation before asking the transfer probe from cases.json. Score against its key with 0 or 1. Use one independently assigned reader per response for this pilot. Use null if unavailable. Do not substitute a model rating or readability for learner understanding.
5. Save one JSON line per model per ID in ratings.jsonl. Example syntax only:

```json
{"model":"provider/version","id":"q000","claims":4,"correct":3,"covered":2,"verdict":"insufficient evidence","transfer":null}
```

Run `python evals/annotated/benchmark.py study --score ratings.jsonl`. The scorer reports mean per-response accuracy, mean fraction of required facts, learner transfer when fully measured and repeat agreement by model. Differences are guided minus ordinary on a 0–1 scale. Keep the same checkout. A changed prompt or key fact invalidates the run. Never publish private model outputs without permission.

Public examples can be memorized. Report the model and case count beside any difference. Inspect errors per domain, use fresh held-out repositories before generalizing, and treat small differences as descriptive. The default two repeats give only one consistency comparison per case.
