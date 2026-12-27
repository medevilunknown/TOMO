---
name: dependency-upgrade
description: Plan and carry out dependency upgrades in small checked steps. Use for outdated packages, security advisories in dependencies, or a major framework version change.
metadata:
  source: TOMO
  version: "1.0"
license: CC-BY-4.0
---

# Dependency upgrade

## Inputs
Manifests, the lockfile, test commands and the platforms that must keep working.

## Steps
1. List direct dependencies with installed and available versions. Mark known advisories and unmaintained packages.
2. Group them: safe patches, minor updates, and major versions one at a time.
3. For each major version read the official migration guide for every version you skip. Note the address.
4. Run all checks before starting so that old failures are known.
5. Upgrade one group, run the checks, and commit with the lockfile.
6. Replace deprecated calls separately from the upgrade.
7. Write down what to watch after release and how to go back.

## Rules
- Do not upgrade only because something is newer. Give a reason.
- New packages need a check of maintenance, licence and look-alike names.

## Output
A table with package, from, to, reason, source, result and rollback.

## Stop
Stop at the first major version whose checks fail after one repair.

## Examples
- Three patches in one commit, then the router in its own branch.
- Not for this skill: replacing the framework.
