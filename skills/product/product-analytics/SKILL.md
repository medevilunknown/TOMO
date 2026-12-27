---
name: product-analytics
description: Define a few trustworthy product events and answer one product question with them. Use for analytics setup, tracking plans, funnels, activation or retention questions.
metadata:
  source: TOMO
  version: "1.0"
license: CC-BY-4.0
---

# Product analytics

## Inputs
A decision that depends on data, the product and its privacy rules.

## Steps
1. Write the decision and what result would change it.
2. Define the few events needed. Give each a name, an exact trigger, properties and an owner.
3. Leave out personal data. If something is needed, note why, for how long and with what consent.
4. Test events with a new account, a slow connection and a repeated tap.
5. Compare counts with a second source, such as the database.
6. Answer the question with counts and percentages, and show group size.
7. Say what the data cannot show.

## Rules
- No event without a question.
- Groups that joined recently are not complete. Keep them separate.
- A link between two numbers is not proof of cause.

## Output
A tracking table, one answered question with its uncertainty and a next step.

## Stop
Stop when the decision can be made.

## Examples
- "Do people who invite a friend stay longer?" gives a cohort table and a warning about self-selection.
- Not for this skill: advertising reports.
