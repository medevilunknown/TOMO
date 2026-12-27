---
name: test-suite-cleanup
description: Repair slow, flaky or redundant tests while keeping their unique coverage. Use when tests fail at random, take too long, or nobody trusts the suite.
metadata:
  source: TOMO
  version: "1.0"
license: CC-BY-4.0
---

# Test suite cleanup

## Inputs
Test history if there is any, the commands that run the suite, and a normal run time.

## Steps
1. Collect duration and result per test over several runs of the same revision. A test that both passes and fails on one revision is flaky.
2. Sort by lost time: failures times the time people spend on them.
3. For each flaky test find the cause: shared state, real time, order, network or an unfinished wait.
4. Repair the cause. Do not add retries or longer waits as the final fix.
5. For slow tests, move the check to a lower level or share expensive setup safely.
6. For tests that look redundant, break the code on purpose. If another test also fails for the same reason, propose removal and let a person decide.
7. Run the suite repeatedly in random order.

## Rules
- Never delete a test only because it is slow or failing.
- Keep a list of quarantined tests with an owner and a date.

## Output
A table with test, problem, cause, action and proof, plus total time before and after.

## Stop
Stop when a test cannot be made stable after two attempts, and report why.

## Examples
- A login test that fails at midnight gets a fixed clock.
- Not for this skill: writing tests for a new feature.
