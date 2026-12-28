# Progress

Last updated on 2026-12-27. This page lists only what exists and what was actually checked.

## Completed

| Part | State |
|---|---|
| Registry | One schema, validation, trust levels and separate upstream facts. Current counts are in the [README](../README.md) |
| Old content | All recipes, projects and playbooks kept. See [the migration](migration.md) |
| Search | Plain descriptions, misspellings, Hinglish, filters, explanations and plans for broad goals |
| `tomo` command | Every command in [the guide](cli.md) |
| MCP server | 17 read-only tools |
| Harness | Plans from a request, a check that needs evidence, comparison, and printed connections for Scrapling and OpenBB. See [the harness](harness.md) |
| Skills | TOMO's own skills, plus creating, checking, copying and removing private ones |
| Scout | Links, papers, pages, transcripts, notes and issue forms become drafts |
| Project inspection | Versions, outdated patterns and Revim maps |
| Explorer | Offline page with search, filters, comparison, bookmarks and connections |
| Upkeep | `refresh` and `check`, and a weekly report workflow |
| Community | Twelve issue forms, a pull request template and contributor documents |

## Checked

| What | Result |
|---|---|
| All tests, macOS on Apple M2, Python 3.12 with extra packages | Passed |
| All tests that need no packages, macOS, Python 3.9.6 | Passed |
| GitHub Actions: Linux and Windows with Python 3.9 and 3.14, macOS with 3.14 | Passed |
| Installed package in a clean Python 3.9 environment | Search, doctor and explorer export work |
| Official MCP Python SDK 2.4.1 as the client | Connects with the old and new handshake |
| Live `refresh` | 531 projects and models read, no differences. The GitHub request went through the `gh` program |
| Live `check` | 102 addresses, 94 fine, including every quote. 8 refused automated reading: 7 pages of the Godot manual and blender.org |
| Live Scout | GitHub, Hugging Face, arXiv, a web page and YouTube |
| Revim, commit 1863762 | Suggestions applied to a real map, which stayed valid |
| Explorer in a headless browser | Desktop and phone width, light and dark, no errors |
| Workflow files | No findings from actionlint |
| Harness, 60 unseen requests | When the assistant chooses: 54 of 59 helpers useful, none wrong. 35 of 48 requests got a useful one. See [the harness](harness.md) |
| Scrapling 0.5.4 and OpenBB MCP 2.0.1, macOS | Each answered an MCP client and listed its tools. No website was opened and no data was requested |
| Translator, 60 unseen wishes | 37 firm and right, 11 offered as a question, 6 firm and wrong. Its prompts did not improve pictures. See [the test](usefulness.md) |
| Search benchmark | Held-out questions: 60% useful first, 77% in the first five. See [search quality](search.md) |

## Not checked

- Codex, Cursor, VS Code and Claude Code connecting to the server. Only the printed settings were compared with their documentation
- Scrapling and OpenBB inside a real assistant, and on Windows or Linux
- Translator prompts in image tools, video tools and game engines
- Whether harness plans help with work that is hard for the model. On 24 written tasks they made [no measurable difference](usefulness.md)
- The [coding benchmark](../evals/coding/protocol.md) is incomplete. 25 of 48 runs finished before a usage limit, and they show no clear difference with TOMO
- PDF files and screenshots in Scout
- The weekly report and website workflows on GitHub
- `refresh` with a real `TOMO_GITHUB_TOKEN`

## Known limits

- Many techniques, terms and prompts are "unverified". They are written from general knowledge and nobody has recorded a test.
- No entry is marked "tested" yet.
- Marketing, education, productivity and business have fewer entries than the other fields, and most of their techniques are unverified. An AI fact check of the 127 newest techniques found problems in 42, which were corrected. No expert has read them.
- Search compares words. It misses some everyday descriptions.
- `inspect` finds outdated patterns by their text, so a person must confirm each one.
- Hardware advice comes from published requirements, not from measurements.

## Remaining

The owner needs to enable private vulnerability reporting and decide whether to publish the website. Everything else is in the [roadmap](../ROADMAP.md).

Design decisions are recorded in [the architecture](architecture.md).
