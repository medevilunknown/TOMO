---
name: project-handover
description: Prepare a project so another person or team can run and change it. Use when someone leaves, a client takes over, or knowledge lives in one head.
metadata:
  source: TOMO
  version: "1.0"
license: CC-BY-4.0
---

# Project handover

## Inputs
The project, who takes over and the date.

## Steps
1. List everything needed to run it: code, accounts, domains, schedules, certificates and payments.
2. Record who owns each account and how access is transferred. Never write secrets into the document.
3. Explain the normal week: releases, checks, common requests.
4. Write down the three most likely emergencies and what to do in each.
5. Record decisions that look strange, with their reasons.
6. Let the new person make and release one small change using only the document. Fix what was missing.

## Rules
- Secrets move through a password manager.
- Remove old access only after the new owner confirms theirs.

## Output
One document with run, release, repair, contacts, decisions and open problems, plus a checklist of transferred access.

## Stop
Stop when the new person has completed a release alone.

## Examples
- A freelancer hands a shop to its owner.
- Not for this skill: explaining code to a visitor.
