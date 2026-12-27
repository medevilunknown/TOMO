---
name: security-basics-review
description: Review your own project for common security mistakes in access rules, secrets, dependencies and settings. Use before a release or when asked whether an app is safe. Defensive and read-only.
metadata:
  source: TOMO
  version: "1.0"
license: CC-BY-4.0
---

# Security basics review

## Inputs
A project you own or may review, its framework and versions, and the kinds of data it holds.

## Steps
1. List sensitive data and who may read or change it.
2. For each server action find the line that checks this user's right to this record.
3. Look for secrets in code, history, logs and browser bundles. Report the place, never the value.
4. Check sign-in, sessions, password reset and attempt limits against the framework's own guide.
5. Check that input reaches queries, pages, files and commands safely.
6. Scan dependencies for known advisories and check which ones are really used.
7. Check settings: debug mode, storage access, allowed origins, backups and error messages.

## Rules
- Work from code, settings and local tests. Do not probe live systems.
- Link a current official guide, such as the OWASP Cheat Sheets, for each repair.
- If a real key was exposed, replacing it comes first.

## Output
Findings by harm, each with evidence, repair and a test. Then a list of what was not reviewed. This is not a certificate.

## Stop
Stop and tell the owner at once if there are signs of a real break-in.

## Examples
- An export route without an ownership check gets a filter and a refusal test.
- Not for this skill: testing someone else's system.
