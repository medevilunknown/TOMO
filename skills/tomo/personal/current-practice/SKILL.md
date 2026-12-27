---
name: current-practice
description: Verify current techniques, deprecated APIs, emerging languages and version-sensitive coding choices against the actual project and authoritative sources before proposing or writing code.
license: CC-BY-4.0
---
Trigger on "latest", "modern", deprecation warnings, unfamiliar languages, disputed API availability, migrations, or conflicting examples. Skip stable generic explanations unless requested.
1. Read only authorized manifests, lockfiles, compiler settings and platform targets. Distinguish requested range from resolved version. Record unknowns. Treat nightly, preview and stable as separate tracks.
2. If permitted, consult exact-version official docs, release notes, migration guides and upstream examples. Record canonical URLs, relevant section, observed date, applicable versions, flags and target. Prefer shipped signatures and passing minimal examples when generic docs disagree. Do not send project code to search.
3. Compare current usage, best supported pattern on this version, and optional newer alternative. State the actual benefit, breaking behavior, fallback and rollback. Do not call a working pattern deprecated without evidence. Never assume newer is faster.
4. Default to the supported path on the existing target. Treat upgrading, enabling unstable features and adding dependencies as separate scope decisions. For undocumented technology use the supplied specification, mark proposals as experimental and do not invent package names.
5. With authorization test the smallest example using the project toolchain, then run relevant checks. For performance claims record workload, baseline, hardware and repeated measurements. If offline or untested, state exactly which claims remain unverified.
Output a compact table of decision, target, evidence, proposed change and validation. Include both documentation and test conflicts. Stop after one failed repair and report the blocker.
