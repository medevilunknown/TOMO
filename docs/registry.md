# Registry format

Everything in TOMO comes from YAML files in `registry/`. People edit those files. The directory, search index and explorer are generated from them.

The complete list of fields is in [resource.schema.json](../schemas/resource.schema.json).

## Where entries live

| Folder | Holds |
|---|---|
| `projects/` | Tools, libraries, frameworks, repositories and MCP servers |
| `techniques/`, `terms/`, `prompts/` | One file per category |
| `hub/` | Hugging Face models and datasets |
| `skills/`, `harnesses/`, `setups/`, `workflows/`, `collections/`, `guides/` | One file each |
| `community/` | Accepted Scout drafts, created with the first one |
| `evidence/` | Facts read from GitHub and Hugging Face. Written by `tomo refresh`, never by hand |
| `search/` | Words that mean the same thing, for search |

## A complete entry

```yaml
- id: gaming.game-feel.example-landing-dust
  type: technique
  name: Landing dust
  summary: A small burst of dust shows that the character met the ground.
  category: gaming
  subcategory: game-feel
  aliases:
    - jump landing feels empty
    - character floats when it lands
  problem: The character touches the ground and nothing reacts.
  how:
    - Trigger it when the character changes from falling to grounded.
  checks:
    - It appears once for each landing.
  sources:
    - url: https://docs.godotengine.org/en/stable/classes/class_gpuparticles2d.html
      title: GPUParticles2D
  verification_status: unverified
```

**`aliases` matter most.** Write what someone would type before they know the name.

## Required fields

All entries need `id`, `type`, `name`, `summary` and `category`. Some types need more:

| Type | Also needs |
|---|---|
| prompt | `prompt`, `variables`, `objective`, `output`, `checks`, `failure_cases` |
| harness | `objective`, `stages`, `allowed`, `approval`, `done_when`, `stop_when`, `max_retries`, `context_budget` |
| setup | `goals`, `hardware`, `required_software`, `install`, `verify`, `remove`, `limitations`, `cost_note` |
| technique | `problem`, `checks` |
| collection | `items` |
| workflow | `stages`, `done_when` |
| migration-guide | `technology`, `previous`, `current`, `requires_version`, `risks`, `rollback`, `sources` |
| skill | `path` |

Terms and techniques can have `say`: how to ask for them, with `picture` for image and video tools and `build` for a game, app or website. `means` is a plain meaning, for entries whose summary is advice. `heard` holds sentences of people who do not know the word. Only `tomo translate` reads it. A **look** is a collection with the subcategory `look`. `tomo translate` joins the `say` lines of its items into one prompt, so every item needs `say`. Looks do not appear in ordinary search.

An `id` uses lower case letters, numbers, hyphens and dots, and never changes once it is published.

## Trust

| `verification_status` | Meaning | Evidence it needs |
|---|---|---|
| `unverified` | Nobody has recorded a check | None. This is the default |
| `community-submitted` | Someone sent it in | None |
| `source-verified` | The source exists and says so | Upstream facts, or a source with a `quote` and a `checked` date |
| `tested` | Someone tried it and wrote down how | `test_evidence` and `last_verified` |
| `needs-review` | It may be wrong or old | None |

`status` is separate: `active`, `deprecated` or `archived`. Projects that are archived on GitHub are marked automatically.

"Source-verified" does not mean that a project is safe or good. It means that the facts match the source.

## Connections

`relations` accepts `requires`, `depends_on`, `compatible_with`, `works_with`, `conflicts_with`, `alternative_to`, `replaces`, `improves`, `implements`, `used_by`, `inspired_by`, `related_to`, `introduced_in` and `deprecated_in`. Each holds a list of ids. Write a connection once. TOMO shows it from both sides.

## What validation refuses

- Missing or unknown fields, duplicate ids, names and projects
- Connections to entries that do not exist, circular requirements, and requirements that conflict
- Prompt variables that are undeclared or unused, and nearly identical prompts
- `source-verified` or `tested` without evidence
- Text that tries to steer an assistant, pipes a download into a shell or looks like a password

Run `tomo build`, then `tomo validate`. Validation also reports generated files that are out of date.
