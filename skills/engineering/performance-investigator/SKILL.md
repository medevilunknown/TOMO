---
name: performance-investigator
description: Find and fix the largest measured performance cost in a project. Use when an app, page, script, build or query is slow, laggy or uses too much memory, or when someone asks to make it faster.
metadata:
  source: TOMO
  version: "1.0"
license: CC-BY-4.0
---

# Performance investigator

## Inputs
A repeatable workload, the device or environment that matters, and permission to run it. If there is no workload, help define one first.

## Steps
1. Write down one journey and the number that matters, such as time to open, frame time or peak memory.
2. Measure it at least five times in a release-like build. Record the median and the spread.
3. Profile it. Name the largest cost and quote the profiler lines that show it.
4. Propose one reversible change. State the expected gain as a range and what it could break.
5. Apply it in a branch and repeat the same measurement on the same machine.
6. Keep the change only if the gain is larger than the spread and the results are still correct.

## Rules
- Never report a gain you did not measure. Say "expected" until it is measured.
- Do not optimize a part that the profile does not show.
- Do not run load tests against shared or production systems without approval.

## Output
A table with workload, before, after, spread and side effects, then the next largest cost.

## Stop
Stop after two changes without a real gain and report what was ruled out.

## Examples
- "The orders page takes six seconds" leads to a trace, one query fix and a second trace.
- "Make it ten times faster" leads to a baseline first, and no promise.
- Not for this skill: choosing a framework for a new project.
