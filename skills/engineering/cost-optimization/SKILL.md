---
name: cost-optimization
description: Reduce hosting, storage and AI model costs without harming what matters. Use when a cloud or API bill grows or an AI feature is too expensive.
metadata:
  source: TOMO
  version: "1.0"
license: CC-BY-4.0
---

# Cost optimization

## Inputs
A bill or usage export, the main workloads and what must not get worse.

## Steps
1. Group cost by service and by customer action. Find the few items that make up most of it.
2. Work out the cost of one useful result, such as one order or one answered question.
3. Look for waste first: idle machines, forgotten storage, oversized logs and repeated calls.
4. For AI features measure tokens per task. Shorten context, cache fixed parts, and use a smaller model where tests show equal results.
5. For each idea give the saving as a range, the risk, the effort and how to undo it.
6. Set an alert and an owner so the cost does not return.

## Rules
- Use the numbers in the bill. Look up current prices and give the date.
- Never delete data or stop services without approval.

## Output
Current cost, cost per result, at most five changes in order, and an alert.

## Stop
Stop when the remaining ideas save less than the time they take.

## Examples
- A summary feature sends the whole history every time. Send the last summary and new messages.
- Not for this skill: choosing a price for customers.
