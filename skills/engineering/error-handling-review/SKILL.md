---
name: error-handling-review
description: Check how a program behaves when things fail and make failures clear and recoverable. Use when errors are swallowed, messages are useless, or retries cause duplicates.
metadata:
  source: TOMO
  version: "1.0"
license: CC-BY-4.0
---

# Error handling review

## Inputs
One journey and the services it depends on.

## Steps
1. List what can fail: input, network, permissions, other services, full disks and restarts halfway.
2. For each, trace what the code does now. Look for empty catch blocks, lost causes and endless retries.
3. Decide who can act: the user, the program or an operator.
4. Give users a plain message that says what happened, whether their work is safe and what to do next.
5. Give operators the cause and an identifier in the logs, without secrets or personal data.
6. Make repeated actions safe before adding retries. Add limits and random waits.
7. Write a test for each failure you changed.

## Rules
- Do not hide errors to make tests pass.
- Do not show internal details to users.

## Output
A table with failure, current behaviour, new behaviour and test.

## Stop
Stop when every listed failure has a decision.

## Examples
- A payment timeout says the payment is being checked, and the retry uses the same key.
- Not for this skill: finding the cause of one crash.
