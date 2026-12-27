---
name: technical-debt
description: Rank technical debt by the cost it causes and pick the next repair. Use when code is hard to change, everything seems to need a rewrite, or a team must choose what to clean up.
metadata:
  source: TOMO
  version: "1.0"
license: CC-BY-4.0
---

# Technical debt

## Inputs
The repository, its history, and two or three changes that were harder than expected.

## Steps
1. Ask what recent work was slowed down, and by which code.
2. Use version history to find files that change often and also break often.
3. For each candidate write the cost in plain words: time lost, faults caused or features blocked.
4. Estimate the repair in days as a range, and its risk.
5. Prefer repairs that make the next planned feature easier.
6. Split the top item into steps that each leave the project working.

## Rules
- Ugly code that nobody touches is not a priority.
- A full rewrite needs evidence that smaller steps cannot work.
- Say which numbers are measured and which are opinions.

## Output
At most five items with cost, repair, risk and first step. Then a list of things to leave alone, with reasons.

## Stop
Stop at the ranking unless you were asked to repair.

## Examples
- "Our billing code scares everyone" leads to tests around billing, then one extraction.
- Not for this skill: formatting or naming preferences.
