# TOMO and Revim

[Revim](https://github.com/medevilunknown/revim) shows how your project works. TOMO suggests what could improve it. They are separate projects, and each works without the other.

| Question | Use |
|---|---|
| Where is login handled? What depends on this file? | Revim |
| What is this pattern called? Is there a better one? Which library fits? | TOMO |

## Use them together

1. Create the map with Revim. It writes `architecture.revim`.
2. Ask TOMO to read it:

   ```sh
   tomo inspect .
   ```

   The answer lists what the map contains and the resources that fit it, each with the part of the map it belongs to and the reason.

3. If you want the suggestions inside the map, write them to a file and read it before you apply it:

   ```sh
   tomo inspect . --revim-edits notes.json
   node path/to/revim/apps/vscode-extension/out/revim.cjs edit notes.json .
   ```

TOMO never changes the map itself. Revim applies the notes and checks the map afterwards.

## The contract

`tomo inspect --json` includes a `tomo.revim/1` section:

- **Input:** `architecture.revim`, format 1.x. TOMO reads node ids, kinds and package names.
- **Output:** suggestions with `node`, `resource`, `name`, `reason`, `status` and `url`.
- **Notes file:** `annotate` operations for `revim edit`, and nothing else.

A map with another major version is refused with an explanation. Turn the integration off with `tomo config integrations.revim false`.

Tested with a build of Revim from commit 1863762. The notes were applied, the map stayed valid, and the notes survived a new scan. Editor integration would need a change in Revim and does not exist yet.
