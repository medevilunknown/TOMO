# Architecture

## One source, several outputs

```mermaid
flowchart TD
  Y[registry/*.yaml] --> C[registry.py: compile and validate]
  V[registry/evidence/*.json] --> C
  C --> B[build.py]
  B --> D[directory/]
  B --> N[skills/tomo/index/]
  N --> G[engine.py: search, plan, relations]
  G --> H[harness.py: plans and evidence checks]
  H --> CLI
  H --> MCP
  H --> SK
  G --> CLI[cli.py]
  G --> MCP[mcp.py]
  G --> SK[skills/tomo/tomo.py]
  N --> EX[explorer.py: one HTML file]
```

| Path | Role |
|---|---|
| `registry/`, `schemas/` | The canonical content and its rules |
| `src/tomo/` | The program. It needs Python 3.9 and no packages to run |
| `skills/tomo/` | A folder that works alone: the skill, a small script and the compiled index |
| `skills/<area>/` | TOMO's own skills |
| `directory/`, `skills/tomo/index/` | Generated. Never edit these by hand |
| `tests/`, `tests.py`, `evals/` | Tests and the search benchmark |

`skills/tomo/engine.py`, `skills/tomo/harness.py` and `skills/tomo/mcp.py` are generated copies of the files in `src/tomo/`, so that the skill folder works after it is copied to another place. `tomo build` updates them, and a test fails when they differ.

## Decisions

**YAML for people, JSON for programs.** YAML is comfortable to review. Reading it needs a package, so only maintainers read it. Everyone else gets compiled JSON lines.

**Human judgement and machine facts are separate.** Summaries and advice are in YAML. Licenses, archive state and dates come from GitHub and Hugging Face and are kept in `registry/evidence/`. A refresh cannot overwrite what a person wrote.

**Search in memory instead of SQLite FTS5.** The original plan suggested FTS5. With about a thousand entries, loading takes about 40 ms and a search about 1 ms. FTS5 is not in every Python build, cannot explain why something matched and does not handle misspellings by itself. A plain index also works the same in the browser. It is worth another look when loading becomes slow, probably well above ten thousand entries.

**Explanations instead of a hidden score.** Every result says which words or phrases matched and what limits apply. Popularity is not part of the ranking.

**The assistant understands, TOMO supplies.** Word rules read real requests badly, and the assistant reads them well. So the server asks the assistant for the kind of work, the field and the professional terms. TOMO adds entries, limits, permissions and checks. The rules stay for the terminal. The numbers are in [the harness](harness.md).

**A read-only server.** The MCP server cannot reach files, the network or a shell. Actions that change something are only in the command, behind `--yes`.

**A small MCP implementation.** The official SDK needs Python 3.10 and several packages. The server needs a handful of methods, so it uses the standard library and is tested against the official SDK as a client.

**Skills copied, not linked.** `tomo sync` copies the folder and records what it copied. It refuses to replace files it does not recognize, and moves removed copies to a trash folder.

## Extend it

- **A new kind of resource:** add it to the schema and to `NEEDS` in `registry.py`, then to `FOLDERS` in `build.py`.
- **A new assistant:** add it to `HOSTS` in `cli.py`, or to the skill folders in `skills.py`.
- **A new Scout input:** add it to `identify` and write one `from_` function in `scout.py`.
- **A new skill area:** add the folder to `pyproject.toml` too. Folders are named one by one so that private skills never ship.
