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

Through the [MCP server](mcp.md), the assistant uses `tomo_compose_harness` and later `tomo_check_result`. It must say what it understood: the kind of work, the field and a few professional terms. This matters, because an assistant reads a request much better than the word rules that the terminal uses.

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

A separate AI agent wrote 60 requests. TOMO's rules were frozen before they were scored on them, once.

| | Word rules, as in the terminal | Meaning from an assistant |
|---|---:|---:|
| Right kind of work | 26 of 48 | 47 of 48 |
| Right field | 40 of 48 | 48 of 48 |
| Understood what to avoid | 6 of 16 | 12 of 16 |
| Offered a plan | 7 of 48 | 28 of 48 |
| Stayed silent outside its fields | 12 of 12 | 12 of 12 |

Most of the gain comes from the assistant, not from TOMO. Another AI agent then judged the 28 plans, without knowing how TOMO works:

| Helpers | Count |
|---|---:|
| Useful | 22 of 49 |
| Related, but no real help | 17 of 49 |
| Wrong | 10 of 49 |

19 of the 28 plans had at least one useful helper and 8 had a wrong one. All 25 plans with a method had a fitting one. The usual mistake is the right field but the wrong problem, such as combat advice for a jump. The plan now tells the assistant to drop helpers that do not fit. That line was added after the judging, and its effect was not measured.

Limits of this test: every writer and judge was an AI, there was one judge, and the agent that wrote the requests could see this repository's rules for agents. Whether these plans lead to better work was not tested. An earlier [test of advice](usefulness.md) went against TOMO.

Repeat it with `python3 evals/harness/run.py --misses`. The requests and verdicts are in [evals/harness](../evals/harness). Do not tune the rules on the second set.
