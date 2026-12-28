# Design and test one mobile flow

Use with `harness.design` and `harness.launch-readiness`.

> Take {{task}} through three passes. Use the installed component library, map its states to the brand and test the complete flow. Return a component map, a state table and evidence for each check.

## 1. Library

Inspect the actual framework version and existing components. Select the smallest set that handles the task. For a reminder editor, use a labelled time picker, switch, save button and inline error. Specify focus order, keyboard dismissal, back behaviour and how edits survive interruption.

## 2. Brand

Map semantic roles to existing tokens for surface, text, accent, error, spacing, type and motion. Compare the same action on web and mobile. Preserve platform behaviour while matching wording and visual hierarchy. If no tokens exist, mark proposals separately.

## 3. Verification

| Try | Expected outcome |
|---|---|
| Open with no reminders | An obvious way to create the first one |
| Save twice while pending | One reminder and one confirmation |
| Deny notification access | Explain the limitation and preserve the draft |
| Lose connectivity during save | Show retry without duplicating data |
| Enlarge text and enable reduced motion | Primary action stays reachable and status remains clear |
| Reopen after saving | The selected time persists |

Record build, device, OS, observed result and screenshot or test log. Mark skipped cases untested. Block a release recommendation if the core task fails.

Inspiration — @seanaiux, mobile design reel, approximately 0:16–0:54. This is an original worksheet. The creator’s private skill files were unavailable.
