# Checking popular projects

Many stars do not prove that a project is good, and stars can be bought. Before a fast-growing project enters TOMO, check three things.

## 1. Do the stars look real?

```sh
python3 tools/stars.py owner/name
```

This needs the GitHub program `gh`, signed in. It reads public data only and looks for three signs:

| Sign | Limit |
|---|---|
| The newest stars come from empty accounts | 60% or more, with at least 30 accounts |
| Very few forks | fewer than 1 per 100 stars |
| Almost no issues or pull requests | fewer than 1 per 200 stars, from 1,000 stars. Not used when a project has turned issues off |

Two or more signs are reported as suspicious. One sign means look closer. Collections of skills often have few issues for harmless reasons.

The limits come from comparing eight long-established projects with seven obvious star farms. Brand-new accounts alone prove nothing: they gave up to 42% of the newest stars at trusted projects.

**What it cannot do:** GitHub no longer shows who starred a project. Only the newest stars can be sampled, and a careful buyer can pass this check. It is a reason to look closer, not proof against anyone.

## 2. Does it work?

- Its own automatic tests pass on the main branch.
- People download it from npm or PyPI. The package must link back to the same repository.
- Bugs are reported, answered and closed.
- It had a release or a change recently.
- Its README does not say that it has ended. Projects with tens of thousands of stars do shut down.

Try a tool yourself only when that is safe: no network, no access to your files and no install scripts. Only then may an entry be marked `tested`.

## 3. Is it useful here?

- It solves a problem that no listed project solves better.
- Its license is known, and limits are written in the entry.
- Claims by the author are called claims.
- It does not get around usage limits, payments or safety rules of another service.

## Last check

On 2026-12-27 about 100 projects were checked this way. A few were left out because their numbers did not fit together. Others were left out because they were not useful here. New projects say when they were created.
