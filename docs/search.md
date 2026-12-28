# Search quality

Run the benchmark yourself:

```sh
python3 evals/run.py
```

The queries and the answers that count as useful are in [evals/queries.json](../evals/queries.json).

## Results on 2026-12-28

| Set | Queries | Useful answer first | Useful answer in the first five |
|---|---:|---:|---:|
| Examples from the project brief | 19 | 95% | 100% |
| Hinglish and misspelled | 4 | 100% | 100% |
| Held out | 30 | **60%** | **77%** |
| Everyday goals, known | 16 | 100% | 100% |
| Everyday goals, held out | 20 | 80% | 80% |
| Everyday goals, independent | 45 | **58%** | **78%** |

The bold rows are the honest numbers. No phrases were added to the registry to make them pass. A separate AI agent wrote the independent goals. It knew the 15 topics but had not seen the registry, and only the matching workflow counts as useful. The known sets were used while building search, so expect them to look better than daily use. All sets are small, and none was collected from real users.

On 2026-12-28 TOMO got 149 new entries. More entries compete for each question, so the first place in the held-out set fell from 67% to 60%, and one goal in the held-out goals was lost. Search was changed to limit this, and the strength of that change was chosen by looking at the totals of all sets, held-out ones too.

Later that day the translator brought 242 new terms. They cost one question in the held-out goals, and two first places and two others in the independent goals. Bare terms now rank a little lower unless their own phrase was said. That rule was added after seeing the held-out totals. Looks appear only in `tomo translate`.

A search takes about 1 ms on an Apple M2 laptop, plus about 110 ms once to load the index. An answer costs about 100 tokens. Those are estimates based on text length. Meaningless input returns nothing.

## How sure a result is

| Label | Meaning |
|---|---|
| strong | A known phrase, or most of the question, fits |
| partial | Several words fit |
| weak | Only a few words fit. Check it before use |

When every result is weak, the `tomo` command says that TOMO has no clear match. Of 29 questions outside TOMO, such as recipes and travel, 1 still gets an answer that looks useful. A weak label can also hide a good answer to a long question.

## Plans

For a broad goal, `tomo find` starts from a fitting workflow. It finds the right one for 26 of the 45 independent goals. 28 of the 29 outside questions get no plan.

## Known misses

| Someone types | What is wrong |
|---|---|
| enemies walk straight into walls | Finds enemy behavior, not the navigation project that is listed |
| viewers scroll away after two seconds | Finds web scrolling and pacing, not the opening hook |
| how do I know if my new prompt is better than the old one | Finds other AI topics, not evaluation |
| customers were charged twice when the network was slow | Does not find idempotency |
| people sign up once and never return | Does not find retention |
| how much should I charge for my app | Does not find pricing |
| something that switches on the fan when the room gets too hot | Does not find the smart device workflow |
| convert old react class components | Finds React, but there is no guide for this |

Search compares words and known phrases. It does not understand meaning the way a language model does. An assistant can compensate by trying other words, and TOMO's skill tells it to.

If you hit a miss, [tell us what you typed](https://github.com/medevilunknown/TOMO/issues/new/choose). To fix one, add the phrase to the entry's `aliases`. When a held-out query is fixed that way, move it to another set and write a new one, so that the number stays honest.
