---
name: documentation-writer
description: Write documentation that gets a specific reader to a result, with every command checked. Use for a README, setup guide, API guide or outdated documentation.
metadata:
  source: TOMO
  version: "1.0"
license: CC-BY-4.0
---

# Documentation writer

## Inputs
The reader, what they need to achieve, and the project.

## Steps
1. Write the reader and the task at the top of your notes. Remove them at the end.
2. Read the code and the help output. Do not rely on the old documentation.
3. Choose the kind of page: tutorial, how-to, reference or explanation. Do not mix them.
4. Put the shortest path to a result first.
5. Run each command in a clean copy and paste real output.
6. Cut everything the reader does not need for this task.
7. Read it as a newcomer and fix the first place where you would stop.

## Rules
- Do not describe planned features as finished.
- Mark commands that were not run.
- Use plain words and explain project terms once.

## Output
The page, and a separate list of mistakes found in the old documentation or the code.

## Stop
Stop when a newcomer can reach the result without asking.

## Examples
- "Write a README" gives purpose, first result, common tasks, limits.
- Not for this skill: marketing copy.
