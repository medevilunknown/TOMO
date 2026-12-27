---
name: launch-readiness
description: Decide with evidence whether an application is ready for a major launch. Use before a release, public launch or traffic spike, or when someone asks if their app is production ready.
metadata:
  source: TOMO
  version: "1.0"
license: CC-BY-4.0
---

# Launch readiness

## Inputs
The critical user journeys, the hosting and release process, and the expected peak. Total users and users at the same moment are different numbers. Ask for the second.

## Steps
1. List three to five journeys that must work, such as sign up, pay and recover an account.
2. For each, check slow networks, repeated taps, expired sessions and restarts in a test environment.
3. Check that a failure would be noticed: who is told, how, and within how many minutes.
4. Practise a rollback and a restore. Write down how long each took.
5. Review access rules, secrets, dependency advisories, accessibility and support contacts.
6. Rank findings as blocker, fix soon or accept. Give each an owner.

## Rules
- Mark everything you could not test as untested. Do not guess capacity.
- Ask before any load test and never test production without written approval.

## Output
A decision of go, go with conditions or no-go. Then blockers with steps to reproduce, rollback triggers with numbers, and untested areas.

## Stop
Stop when every critical journey has evidence or a named gap.

## Examples
- "We launch on Friday" gives a ranked list and a rollback rehearsal.
- Not for this skill: planning the marketing campaign.
