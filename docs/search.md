# Search quality

Run the benchmark yourself:

```sh
python3 evals/run.py
```

The queries and the answers that count as useful are in [evals/queries.json](../evals/queries.json).

## Results on 2026-12-27

| Set | Queries | Useful answer first | Useful answer in the first five |
|---|---:|---:|---:|
| Examples from the project brief | 19 | 95% | 100% |
| Hinglish and misspelled | 4 | 100% | 100% |
| Held out | 30 | **70%** | **77%** |

The held-out set is the honest number. Those queries were written to sound like real people, and no phrases were added to the registry to make them pass. The first two sets were used while building search, so expect them to look better than daily use. All sets are small and were written by the project, not collected from users.

A search takes about 1 ms on an Apple M2 laptop, plus about 40 ms once to load the index. An answer costs about 110 tokens. Those are estimates based on text length. Meaningless input returns nothing.

## Known misses

| Someone types | What is wrong |
|---|---|
| enemies walk straight into walls | Finds animation and AI terms, not the navigation project that is listed |
| viewers scroll away after two seconds | Finds pacing, not the opening hook |
| how do I know if my new prompt is better than the old one | Finds a migration prompt, not evaluation |
| customers were charged twice when the network was slow | Does not find idempotency |
| people sign up once and never return | Does not find retention |
| how much should I charge for my app | Does not find pricing |
| convert old react class components | Finds React, but there is no guide for this |

Search compares words and known phrases. It does not understand meaning the way a language model does. An assistant can compensate by trying other words, and TOMO's skill tells it to.

If you hit a miss, [tell us what you typed](https://github.com/medevilunknown/TOMO/issues/new/choose). To fix one, add the phrase to the entry's `aliases`. When a held-out query is fixed that way, move it to another set and write a new one, so that the number stays honest.
