---
name: database-performance
description: Find out why database access is slow and fix it with evidence from query plans. Use for slow queries, high database load, missing indexes or N+1 queries.
metadata:
  source: TOMO
  version: "1.0"
license: CC-BY-4.0
---

# Database performance

## Inputs
The slow page or query, a safe copy with realistic data, and the database version.

## Steps
1. Find the queries that cost most in total: time per run multiplied by how often they run.
2. Count queries per request. Many similar ones point to an N+1 problem in the code.
3. Read the plan with real timings from the copy. Compare estimated and real row counts.
4. Choose the smallest fix: fewer calls, a better filter, an index or a changed query.
5. Check that the results are identical and measure writes as well as reads.
6. Write down how to create the index without blocking, for this database version, with a source.

## Rules
- Do not run changes or heavy queries on production.
- Do not add an index for each query. Look for one that serves several.

## Output
Query, cause, change, plan before and after, effect on writes, and how to undo it.

## Stop
Stop when the target time is met or the next step needs a schema change.

## Examples
- A list that loads 200 users one by one becomes a single query.
- Not for this skill: choosing a database.
