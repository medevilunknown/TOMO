---
name: architecture-review
description: Review how a system is divided and where it will fail or resist change. Use for an architecture review, before a big feature, or when parts of a project depend on each other in confusing ways.
metadata:
  source: TOMO
  version: "1.0"
license: CC-BY-4.0
---

# Architecture review

## Inputs
The code, how it is deployed, the next changes planned and the limits that matter. A Revim map helps if one exists.

## Steps
1. Draw the main parts, their data and the calls between them. Mark what you read in code and what you assume.
2. Follow one important request from start to finish.
3. Test the design with three questions: what if this part is slow, what if it is gone, and what must change for the next planned feature?
4. Look for circular dependencies, data with two owners, and rules repeated in several places.
5. For each finding name the consequence, the smallest repair and a reason to wait.

## Rules
- Judge against the real size and goals. Do not recommend services, queues or layers for a problem nobody has.
- Read only. Do not change code.

## Output
A short diagram, at most six findings in order of harm, and the decisions that a person must make.

## Stop
Stop when the next finding would not change a decision.

## Examples
- A shop with one database and two apps that both write stock counts: one owner for stock.
- Not for this skill: reviewing a single pull request.
