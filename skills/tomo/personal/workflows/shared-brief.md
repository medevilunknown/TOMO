# Give collaborators one shared brief

Use with `harness.multi-agent-coordination`. One assistant can perform the roles sequentially. A shared Markdown file is enough.

> For {{deliverable}}, assign owners for writing, production and review. Give each requirement an ID. Connect every output to the current revision and return only unresolved decisions to me.

## Copy this into a project note

| Field | Example |
|---|---|
| Brief and revision | Lamp demo v2, 12 seconds, warm light only |
| Approved inputs | Lamp photos A and B, product facts v2 |
| Writer | L2 v2 — show the touch control dimming the lamp |
| Producer | S3 v1, 5–8 seconds, linked to L2 v1 |
| Reviewer | Blocked. S3 shows a colour change, which no longer matches L2 |
| Next owner | Producer revises S3 using L2 v2 |
| Approval | Pending human review |

## Handoff rules

- Writers publish a revision before dependent work starts. Producers read the referenced line and record which version they used.
- On a change, mark dependent shots stale. Keep unaffected work. If a linked line is missing, request it instead of guessing.
- Reviewers name the mismatch, expected change and artifact ID. Allow one corrective pass, then surface any remaining disagreement.
- Check that all current lines have evidence, every shot points to an approved line and timings fit. Keep release separate from review.

Test by changing L2 while S3 is in review. S3 must become stale and approval must wait. If tools cannot share state, include the latest brief in each handoff. Never forward private context to another service without approval.

Inspiration — @dlee.pov, group-chat reel, approximately 0:08–0:49. The example is a simulated review record.
