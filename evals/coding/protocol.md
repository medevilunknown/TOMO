# Rules, fixed before any scored run (2026-12-27)

**Question:** does an AI finish realistic coding work better with TOMO, and better still with the build loop?

**Setups**
- `none`: Claude Code without additions.
- `tomo`: the TOMO skill with its search.
- `loop`: the TOMO skill and `skills/engineering/build-loop`.

The request is the same in all three. It never mentions TOMO or a skill, so the AI must decide by itself to use one.

**Cases**
- Two separate AI agents wrote the requests, the starting projects and the hidden tests. They were told not to look at TOMO.
- The person who wrote the loop chose the six themes, but wrote the loop before seeing any case.
- Every hidden check names the sentence in the request or project that justifies it.
- `run.py verify` must show 1.00 for the reference solution and clearly less for the start and a hurried solution.

**Scoring**
- Only hidden tests decide. No AI judges. The score of a run is the weighted share of checks that pass.
- First run: Claude Sonnet, 6 cases, 3 setups, 3 repeats, 54 runs in random order.
- Main result: the average score difference per case, against `none`. The 90% interval comes from drawing the cases again.
- "Helps" needs a gain of at least 0.05 and an interval above zero. "Harms" is the reverse. Anything else is "no clear difference".
- Also reported: perfect runs, time, tokens, cost at list price, and how often a skill was used.

**Honesty**
- No case, run or score is dropped because of its result. A run that stops at its time or money limit is scored as it is.
- Only a run in which the AI service refused to work (login, usage limit, outage) is repeated. Such runs are counted.
- If a hidden check turns out to be wrong, all runs are scored again and the change is written down here.
- If the loop changes after a result, these cases can no longer prove that it helps. New cases are needed.

**Limits:** six small Python projects, one model and one assistant. This can show a large effect, not a small one.
