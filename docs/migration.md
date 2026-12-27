# Migration from the first version

## What was there

The first version held 65 recipes, 16 projects and 8 playbooks in three JSON files, a search script, two skills, an offline page and a README with a written list of links.

| Finding | What changed |
|---|---|
| Three formats without shared rules | One schema for every kind of entry |
| No field said whether something was checked | Every entry has a trust status, and claims of checking need evidence |
| Licenses were not recorded | Read from GitHub and Hugging Face, or marked unknown |
| Many entries had the same generic instructions | Techniques now have a problem, steps and checks of their own |
| Some recipes linked to the front page of the Godot manual, which supports no claim | They link to the exact page, or to none |
| README lists and data could drift apart | Pages and counts are generated |

## Where things are now

| Old | New |
|---|---|
| `skills/tomo/catalog.json` | `registry/techniques/`, `terms/`, `prompts/` and `setups/` |
| `skills/tomo/repos.json` | `registry/projects/` |
| `skills/tomo/harnesses.json` | `registry/harnesses/harnesses.yaml` |
| `page.tpl` | `src/tomo/web/explorer.html` |
| Links in the README | [directory/projects/](../directory/projects/README.md) |

All 65 recipes, 16 projects and 8 playbooks are still here with their prompts, checks and search words. A [test](../tests/test_migration.py) compares them with the original files, which are kept in `tests/fixtures/legacy/`.

## If you used the old version

- `python3 skills/tomo/tomo.py search`, `repos`, `harnesses` and `draft` still work.
- `python3 export.py` still writes `Explorer.html`, and `python3 tests.py` still runs the tests.
- If your own script read the JSON files, use `tomo export` or read `skills/tomo/index/resources.jsonl`.
- Prompts use `{{project}}` where they used `[brief]`.
