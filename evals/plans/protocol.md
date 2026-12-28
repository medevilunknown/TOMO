# Rules, fixed before any answer was written (2026-12-28)

**Question:** is finished work better when the AI gets a TOMO plan?

**Three ways, same request**
- `plain`: the request only.
- `generic`: the request and one fixed paragraph that says to plan, respect the limits and check the result. It has nothing from TOMO. It shows whether any advice to plan would do the same.
- `tomo`: the request, the plan from `tomo_compose_harness` and the full text of the helpers in it. The working model itself says what it understood and chooses the helpers, as a connected assistant does. When TOMO has nothing that fits, it says to work without it. Then the `plain` answer counts for `tomo` too, so the difference is zero.

**Tasks**
- 24 tasks from a new AI that sees neither TOMO nor this project, only the names of the fields. Each asks for finished work in one written answer and contains all needed facts.
- The same AI writes eight yes-or-no checks for each task, before any answer exists.
- No task or check is changed or dropped after the first answer. A check that turns out to be wrong stays and is reported.

**Runs:** Claude Haiku and Claude Sonnet do each task once in each way. No tools, no web.

**Judging**
- For each task, a judge sees all six answers in random order, without knowing the way or the model. It marks each check for each answer and puts the answers in order of use to the person.
- Claude Opus and Claude Sonnet judge separately, each with its own order. The score of an answer is the share of checks passed, averaged over both judges.

**Result**
- Main number: average difference in score between `tomo` and `plain` per task, over both models. The 90% interval comes from drawing the tasks again.
- "Better" needs at least 0.05 (on a scale from 0 to 1) and an interval above zero. "Worse" is the reverse. Anything else is "no clear difference".
- Also reported: `tomo` against `generic`, `generic` against `plain`, each model alone, only the tasks in which TOMO had a plan, how often the judges put each way first, agreement of the judges, and length.
- Only a call that the service refused, or that did not return readable data, is repeated. Repeats are counted.

**Second part, added after the plans were stored and before any verdict existed**
- TOMO gave a plan in only 15 of the 48 pairs of task and model. That limits what the first part can say about the plans themselves.
- So each of these 15 pairs is done two more times in each way, with the same prompts, and judged the same way with three answers at a time.
- Its result joins these repeats with the first answers: average difference per task, only pairs with a plan, with the same rule for "better" and "worse". The main number of the first part stays as it is.

**Limits:** all writers, workers and judges are Claude models. One answer for each way and model. Written work only, no work with files, tools or people. This can show a large effect, not a small one.
