# The harness

Describe a piece of work. TOMO answers with one method, a few helpers, the permissions to ask for and the checks that show it is done. Your assistant does the work. TOMO never runs, installs or connects anything.

## Use it

```sh
tomo harness compose "Improve combat in my Unity game, hits feel weak"
tomo harness compose "make this app faster" --project . --out plan.json
tomo harness check plan.json evidence.json
```

This is the real answer to the first command:

```text
Goal: Improve combat in my Unity game, hits feel weak
Kind of work: improve
Uses: Unity

Method: Game development (harness.game-development)
1. Loop: State the core loop and the one thing to improve
2. Feel: Pick the smallest set of techniques that fits
3. Prototype: Build with placeholder art
4. Budget: Measure frame time on the weakest device
5. Playtest: Watch people play without help
6. Decide: Keep, change or drop it

Helpers. They were matched by words, so drop any that does not fit. Load one with its id only when a step needs it:
- Combat game feel (gaming.game-feel.combat-game-feel): Compare the same 10-damage strike with feedback layers switched on individually.
- Hit stop (gaming.game-feel.hit-stop): A brief pause emphasizes contact.
- Game feel review (skill.game-feel-review): Review why a game action feels weak, stiff, floaty or unresponsive and choose the smallest set of fixes.

Ask the user before you:
- Buying assets
- Publishing builds

Done only when each check has evidence:
- [c1] Combat game feel: Compare blind clips. Health drops exactly 10 once. Input and collision timing match.
- [c2] Hit stop: Confirm one damage event and responsive input during the hold.
- [c3] Game development: The change is clearer or more fun to new players and fits the frame budget

Stop: Three versions fail to improve the test result.
Known limits: TOMO has not tested these helpers. No project was inspected, so versions and installed packages are unknown.

Why these helpers
  Combat game feel: Matches the phrase 'Combat game feel'. Checked: unverified
  Hit stop: name: hit. Checked: unverified
  Game feel review: name: game. Checked: unverified

Plan 1e803504a8a3, about 369 tokens. State: ready. Nothing was run or installed.
```

`--project` reads the versions and installed packages of your project. It skips private files and runs nothing.

The evidence file has one entry for each check:

```json
{"c1": {"passed": true, "evidence": "Recorded both versions, health drops 10 once"}}
```

The answer is `validating`, `failed` or `completed`. A pass without evidence stays open. TOMO judges only what was reported. It cannot see the work.

## With an assistant

Through the [MCP server](mcp.md), planning takes two calls of `tomo_compose_harness`:

1. The assistant says what it understood: the kind of work, the field and a few professional terms. TOMO shows up to eight candidates that respect what the user wants to avoid.
2. The assistant keeps the ones that fit, often none, and gets the plan. TOMO adds no helper that was not chosen.

Later, `tomo_check_result` decides from the evidence whether the work is done. The terminal has no assistant, so there TOMO picks by matching words. That is less accurate.

## Connect outside tools

```sh
tomo connect
tomo connect scrapling --host claude-code
```

This prints the installation steps, the settings and what the tool will be able to do. You run them yourself.

| Project | Level | What that means |
|---|---|---|
| Scrapling | Configuration | TOMO prints its settings. Version 0.5.4 answered an MCP client on macOS and listed 17 tools |
| OpenBB | Configuration | TOMO prints its settings. Version 2.0.1 answered an MCP client on macOS. TOMO's settings show 10 tools at first instead of 141, which saves context |
| Harness² | Recommendation | TOMO points to it. Its method inspired `harness.improve-instructions`. It is a research framework and cannot be plugged into a daily assistant |
| Superpowers, ECC, Spec Kit, OpenSpec, BMAD Method | Recommendation | TOMO names them as another way of working and compares them. It does not control them |

No website was opened and no market data was requested in these tests. Scrapling can get around bot protection. Use that only where you have permission.

## How good is it?

The first version picked helpers by matching words, even with an assistant. An independent AI judged 49 of them on 60 unseen requests: 22 useful, 17 neutral and 10 wrong. So the assistant now chooses.

Then a new AI without access to this project wrote 60 fresh requests. The code was frozen, and both ways ran on them once. A separate AI judged all helpers in one mixed list, without knowing which way had picked them:

| | TOMO picks by words | The assistant chooses |
|---|---:|---:|
| Useful helpers | 9 of 18 | 26 of 29 |
| Related, but no real help | 4 of 18 | 3 of 29 |
| Wrong helpers | 5 of 18 | 0 of 29 |
| Requests with a useful helper | 7 of 48 | 16 of 48 |
| Silent outside TOMO's fields | 12 of 12 | 12 of 12 |

Zero wrong in 29 does not mean that it is never wrong. TOMO still has nothing to offer for most requests: 29 of 48 got no helper.

The third set also showed that TOMO often misses less common technologies (8 of 31 recognized) and some of what people want to avoid (23 of 47). The score compares wording, so a rephrased wish counts as a miss. Name both clearly in the request.

Limits of this test: the writer, the assistant (Claude Sonnet) and the judge were all Claude models, there was one judge, and both columns used the assistant's understanding of the request. Whether these plans lead to better work was not tested. An earlier [test of advice](usefulness.md) went against TOMO.

Word rules alone, as in the terminal, understood the kind of work in 26 of 48 unseen requests and offered 7 plans. With an assistant it was 47 of 48.

Repeat the understanding scores with `python3 evals/harness/run.py --misses`. The requests and verdicts are in [evals/harness](../evals/harness). Do not tune the rules on the second or third set.
