# Changelog

## Unreleased (0.1.0)

### Added

- One registry with a schema, validation and trust levels for all kinds of entries
- Projects, models, datasets, techniques, terms, prompts, skills, harnesses, setups, workflows, collections and migration guides
- The `tomo` command, a local read-only MCP server and a rewritten TOMO skill
- Scout, which turns links and files into drafts for review
- Project inspection for outdated patterns, and the Revim adapter
- A new offline explorer
- A search benchmark with held-out questions
- Licenses: Apache-2.0 for code, CC BY 4.0 for content. Artwork is reserved
- Tests, issue forms, automation and documentation

- 64 projects for saving tokens, searching code and making animation with code
- 15 techniques, 8 terms and 11 research papers about cost and context
- 60 agent harnesses and related tools, with collections for coding agents, several agents at once, personal agents and better harnesses
- 62 projects that most apps need: payments, shops, email, notifications, background jobs, search, live features, editors, forms, content, maps, translation, documents, native apps and releases, with three collections
- 79 projects for specialist areas: electronics and smart home, robots and drones, 3D parts and printing, forecasting, maps and satellites, biology and chemistry, medical images and blockchain, with a collection for each
- 15 workflows for common goals, such as a booking site, online store, photo recognition app, dashboard, chat, mobile app and smart device
- A [blind test](docs/usefulness.md) of advice with and without TOMO. TOMO lost 11 to 6, with 3 ties
- A [test of finished work](docs/usefulness.md) with and without TOMO plans. It found no clear difference
- Test sets for everyday goals, including one written by a separate AI agent, and for questions outside TOMO
- A guide to [fewer tokens](docs/tokens.md) and a check for [bought stars](docs/stars.md)

- The [harness](docs/harness.md): `tomo harness compose`, `check` and `compare`, and two server tools. It turns a request into one method, a few helpers, permissions and checks
- `tomo translate`, which turns a look in everyday words into the professional words, with a prompt to paste. It knows graphics, lighting, camera, animation and website looks. In a [blind test](docs/usefulness.md) it found the right word for 49 of 60 new wishes. The prompts did not lead to better pictures
- 242 professional terms for these areas, with everyday descriptions, and 31 looks
- 94 techniques and 55 projects for fields that had few entries: business, marketing, education, productivity, statistics, security, sound, writing and game balance
- 33 techniques, 17 projects and one model for requests that still found nothing useful, such as a slow month-end close, moving platforms or porting an old analysis
- `tomo connect`, which prints how to connect Scrapling and OpenBB. It installs nothing
- A harness for improving instructions, based on the published method of Harness²
- A page that [compares TOMO](docs/landscape.md) with other projects

### Fixed

- An entry that promises what you asked for, such as "practice without a timer", is no longer rejected for naming the thing you avoid
- An entry of type research paper, asset or integration no longer breaks `tomo build`
- Typing the exact name of an entry now shows it first
- Results that share only a few words with the question are now called weak, and TOMO says when it has no clear match
- "Booking" is no longer read as "book", and spelling guesses are stricter
- A plan now follows a fitting workflow and leaves out loose matches
- A distance such as "within 5 km" no longer matches version numbers in names
- "Speech to text" and "text to speech" no longer give the same results

- A tool named directly is offered even when it is filed under another field, and a tool written in Rust or Go is no longer refused for Python or JavaScript projects
- Short words are no longer read as similar ones, such as "rent" as "rest"

### Changed

- README lists moved to generated pages in `directory/`
- `catalog.json`, `repos.json` and `harnesses.json` were replaced by `registry/`. See [the migration notes](docs/migration.md)
- Prompts use `{{project}}` instead of `[brief]`
