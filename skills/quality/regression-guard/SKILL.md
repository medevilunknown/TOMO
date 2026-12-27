---
name: regression-guard
description: Make sure a fixed or finished behaviour does not break again. Use after a bug fix, before a refactor, or when old problems keep coming back.
metadata:
  source: TOMO
  version: "1.0"
license: CC-BY-4.0
---

# Regression guard

## Inputs
The behaviour to protect, how it broke or could break, and the existing tests.

## Steps
1. Write the behaviour as one sentence a user would understand.
2. Find the lowest level at which a test can see it: function, service or whole journey.
3. Write the test and watch it fail against the broken version. Restore the fix and watch it pass.
4. Search for the same mistake elsewhere.
5. Ask why nothing caught it: missing test, missing type, missing alert or unclear rule. Improve that one thing.
6. Run the full checks.

## Rules
- A test that was never seen failing proves nothing.
- Test behaviour, not the way it is written.
- Do not freeze details that may change.

## Output
The test, proof of both results, other places found and the improved safeguard.

## Stop
Stop when the behaviour is protected at one good level. More copies add cost.

## Examples
- A discount applied twice gets a unit test for the total, not a screenshot.
- Not for this skill: raising a coverage number.
