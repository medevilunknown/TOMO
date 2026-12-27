---
name: build-loop
description: Take a coding request from a vague wish to finished, checked work. Use before building a feature, fixing a bug, hardening a service or getting a project ready for release, especially when the request is short or unclear. Not for one-line edits or questions.
metadata:
  source: TOMO
  version: "0.1"
license: CC-BY-4.0
---

# Build loop

Understand, look up, build, attack, review. Short requests hide most of the work. This loop finds it before the user does.

## Inputs
The request and the project. Ask a question only if two readings would lead to different work and the project does not settle it.

## Steps
1. **Understand.** Read the README, contributor rules, docs, changelog and existing tests before the code. Write a short list of what "done" means. Take each point from the request, from a rule in the project, or from what any user would expect. Note the source.
2. **Get a starting point.** Run the tests. For a bug, reproduce it and explain the cause with evidence before you change anything. A likely story in a log is not evidence.
3. **Look up, only if needed.** When you must choose a tool, face a symptom you cannot name, or use something that changes quickly, search TOMO once in plain words. Drop weak matches. Prefer what the project already uses.
4. **Build.** Make the smallest change that covers the whole list. Follow the project's own style and layers.
5. **Attack it.** Run the program, not only the tests, and try what fits:
   - wrong, empty, huge and unusual input
   - the same action twice, and at the same moment
   - a stop halfway, then a restart
   - someone without permission
   - every other place that shares the cause or uses the changed code
6. **Prove it.** Add tests for what you changed. Check that a test for a bug fails on the old code.
7. **Review with fresh eyes.** Read the whole difference against the list from step 1. Update the docs, examples and changelog that are now wrong. Go back to step 4 for any gap, at most three times.

## Rules
- Do not weaken a test or a check to make it pass.
- Do not add packages, services or features that nothing on the list needs.
- Keep existing behaviour that nobody asked you to change.
- Say "not tested" for anything you did not run.

## Output
What changed, how each point on the list was checked, and what is still open.

## Stop
Stop when every point is checked, or after three rounds. Then report what is left.

## Examples
- "Get this ready for launch" becomes a list from the project's own release rules, then one check for each.
- Not for this skill: renaming a variable or explaining a function.
