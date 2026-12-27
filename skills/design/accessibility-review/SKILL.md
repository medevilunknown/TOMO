---
name: accessibility-review
description: Review an interface for people who use a keyboard, screen reader, zoom, captions or reduced motion, and suggest fixes. Use for accessibility or WCAG questions.
metadata:
  source: TOMO
  version: "1.0"
license: CC-BY-4.0
---

# Accessibility review

## Inputs
The main task, the pages or code, and the standard to meet if there is one.

## Steps
1. Complete the main task with only a keyboard. Note where focus is lost, trapped or invisible.
2. Check names, roles and states of controls. Prefer native elements over added attributes.
3. Measure text and control contrast.
4. Zoom to 200 and 400 percent and use long text.
5. Check forms: labels, errors in words, and help that stays visible.
6. Check motion, sound, captions and time limits.
7. Run an automated tool last. It finds only part of the problems.

## Rules
- Describe who is affected and how, not only the rule number.
- Do not claim conformance from an automated check.
- Say what was not tested with real assistive technology.

## Output
Findings in order of harm, each with place, person affected, fix and how to check it.

## Stop
Stop when the main task has been covered on each input method.

## Examples
- A menu made of plain blocks becomes a list of buttons with a visible focus.
- Not for this skill: legal advice.
