---
name: codebase-explainer
description: Explain an unfamiliar codebase through its entry points, main parts and one real request. Use when someone joins a project, inherits code, or wants to understand what an AI built.
metadata:
  source: TOMO
  version: "1.0"
license: CC-BY-4.0
---

# Codebase explainer

## Inputs
A project folder and what the reader wants to do with it.

## Steps
1. Read the readme, manifests and scripts. Run `tomo inspect` for a summary if it is available.
2. If `architecture.revim` exists, use the map for parts and connections. Otherwise build a short list from folders and imports.
3. Follow one real action from the screen or command to the data and back. Name files and functions.
4. List the parts: what each owns, what it needs and where its tests are.
5. Point out surprises: generated code, unused parts, and documentation that disagrees with the code.
6. Suggest one safe first change that teaches the structure.

## Rules
- Separate what the code shows from what you infer.
- Explain project words the first time you use them.
- Read only.

## Output
Half a page of overview, one traced action with file links, a table of parts and a first change.

## Stop
Stop when the reader can say where their change belongs.

## Examples
- "I inherited this Django app" gives models, one request and the settings that matter.
- Not for this skill: finding one bug.
