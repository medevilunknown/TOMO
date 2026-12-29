<p align="center"><img src="assets/tomo.jpg" alt="TOMO, a tiger and a mammoth exploring together" width="100%"></p>

<h1 align="center">TOMO</h1>

<p align="center"><b>One repo. A world of knowledge.</b><br>
Connect TOMO once. Discover what your AI needs, when it needs it.</p>

<p align="center">
<a href="https://github.com/medevilunknown/TOMO/actions/workflows/ci.yml"><img src="https://github.com/medevilunknown/TOMO/actions/workflows/ci.yml/badge.svg" alt="Test status"></a>
<img src="https://img.shields.io/badge/python-3.9%2B-3b6fb6" alt="Python 3.9 or newer">
<img src="https://img.shields.io/badge/runtime_packages-none-2f7d4f" alt="No runtime packages">
</p>

<p align="center">
<a href="#quick-start">Quick start</a> ·
<a href="#connect-your-ai">Connect your AI</a> ·
<a href="directory/README.md">Browse everything</a> ·
<a href="CONTRIBUTING.md">Contribute</a>
</p>

You know what you want, but not what it is called. "My hammer attack looks weak" is a problem with **hit stop**, and an assistant that never hears that name gives you generic advice.

TOMO is a free, open directory that connects plain descriptions to the right technique, project, prompt, skill, model or setup. People can read it on GitHub. AI agents can search it from your computer, without an account or a network connection.

```console
$ tomo find "my hammer attack looks weak"
TECHNIQUES
  Hit stop: A brief pause emphasizes contact.
    gaming.game-feel.hit-stop
  Combat game feel: Compare the same 10-damage strike with feedback layers switched on individually.
    gaming.game-feel.combat-game-feel

PROMPTS
  Combat feel pass: Improve one attack with the smallest set of changes and prove it.
    prompt.gaming.combat-feel-pass
```

There are <!--total-->1774<!--/--> entries today. The most recent source check was on <!--checked-->2026-12-28<!--/-->. Every entry shows how far it has been checked.

## Quick start

**Just reading?** Open the [directory](directory/README.md). Nothing to install.

**On your computer**, with Git and Python 3.9 or newer:

```sh
git clone https://github.com/medevilunknown/TOMO.git
cd TOMO
python3 skills/tomo/tomo.py search "hits feel weak"
```

**The full `tomo` command**, from the same folder:

```sh
python3 -m pip install .
tomo find "my landing page looks generic"
tomo export --format explorer   # writes Explorer.html, a searchable page that works offline
```

TOMO is not on PyPI yet. If your system refuses `pip install`, use `pipx install .` or a virtual environment.

## Connect your AI

Choose one way. Both are local and read-only.

**As a skill**, for Claude Code or Codex. The first command shows what would be copied. The second does it.

```sh
tomo sync claude          # or: tomo sync codex
tomo sync claude --yes
```

**As an MCP server**, for Claude Code, Codex, Cursor or VS Code. This prints the exact command or settings for your computer:

```sh
tomo mcp config --host claude-code   # codex, cursor, vscode or json
```

**Any other assistant** that can open files: point it at [skills/tomo/SKILL.md](skills/tomo/SKILL.md).

Then ask in your own words:

- "My game attacks feel like they have no weight."
- "This page looks like every other AI website."
- "Which speech model understands Hindi and runs on my laptop?"
- "Is this React code out of date?"
- "I want to build a multiplayer mobile game. What do I need?"

More about [the MCP server](docs/mcp.md).

## Plan a piece of work

```sh
tomo harness compose "Improve combat in my Unity game, hits feel weak"
```

TOMO picks one method and a few helpers, lists what needs your permission and says how to check the result. It runs nothing itself. In the terminal it picks helpers by matching words, so read the plan before you follow it. A connected assistant chooses them itself, which is more accurate: 54 of 59 were useful in a [small blind test](docs/harness.md#how-good-is-it). See [the harness](docs/harness.md).

## Browse

**[Annotated Codebase](skills/tomo/personal/annotated-codebase/SKILL.md)** · Ask “What did my AI build? Walk me through one request as a beginner.” [Try the worked example](skills/tomo/personal/annotated-codebase/examples.md) or [contribute a correction](https://github.com/medevilunknown/TOMO/issues/new?template=annotated-codebase.yml).

**[AI film workshop](skills/tomo/personal/reel-continuity/workshop/README.md)** · Plan a six-second scene with blocking diagrams you draw, a downloadable shot sheet, reusable prompts and an 18-point review. [Suggest a workshop or file](https://github.com/medevilunknown/TOMO/issues/new?template=12-workshop.yml)

<img align="right" src="assets/characters/tiger-book.webp" alt="" width="150">

| By type | Entries |
|---|---:|
| [Projects](directory/projects/README.md): tools, libraries, frameworks | <!--n-projects-->787<!--/--> |
| [Techniques](directory/techniques/README.md): creative and development | <!--n-techniques-->284<!--/--> |
| [Terminology](directory/terminology/README.md): plain words to proper names | <!--n-terminology-->391<!--/--> |
| [Models](directory/models/README.md) from Hugging Face | <!--n-models-->52<!--/--> |
| [Datasets](directory/datasets/README.md) | <!--n-datasets-->31<!--/--> |
| [Prompts](directory/prompts/README.md) with variables and checks | <!--n-prompts-->36<!--/--> |
| [Skills](directory/skills/README.md) for assistants | <!--n-skills-->26<!--/--> |
| [Migration guides](directory/guides/README.md): old pattern to current one | <!--n-guides-->25<!--/--> |
| [Harnesses](directory/harnesses/README.md): plans with stop rules | <!--n-harnesses-->23<!--/--> |
| [AI setups](directory/setups/README.md): complete working environments | <!--n-setups-->21<!--/--> |
| [Workflows](directory/workflows/README.md) | <!--n-workflows-->23<!--/--> |

| By category | Entries | Start with |
|---|---:|---|
| Development | <!--c-development-->351<!--/--> | [Projects](directory/projects/development.md), [techniques](directory/techniques/development.md) |
| AI and agents | <!--c-ai-agents-->333<!--/--> | [Projects](directory/projects/ai-agents.md), [techniques](directory/techniques/ai-agents.md) |
| Gaming | <!--c-gaming-->234<!--/--> | [Projects](directory/projects/gaming.md), [techniques](directory/techniques/gaming.md) |
| Creative | <!--c-creative-->323<!--/--> | [Projects](directory/projects/creative.md), [techniques](directory/techniques/creative.md) |
| Design | <!--c-design-->178<!--/--> | [Projects](directory/projects/design.md), [techniques](directory/techniques/design.md) |
| Data and research | <!--c-data-research-->179<!--/--> | [Projects](directory/projects/data-research.md), [techniques](directory/techniques/data-research.md) |
| Security | <!--c-security-->46<!--/--> | [Projects](directory/projects/security.md), [techniques](directory/techniques/security.md) |
| Business | <!--c-business-->46<!--/--> | [Projects](directory/projects/business.md), [prompts](directory/prompts/business.md) |
| Productivity | <!--c-productivity-->40<!--/--> | [Projects](directory/projects/productivity.md), [prompts](directory/prompts/productivity.md) |
| Marketing | <!--c-marketing-->18<!--/--> | [Techniques](directory/techniques/marketing.md), [prompts](directory/prompts/marketing.md) |
| Education | <!--c-education-->26<!--/--> | [Techniques](directory/techniques/education.md), [prompts](directory/prompts/education.md) |

| If you are a | Start here |
|---|---|
| Game developer | [Game feel](directory/collections/README.md#collection-game-feel), [multiplayer](directory/collections/README.md#collection-multiplayer-games), [mobile performance](directory/collections/README.md#collection-mobile-game-performance) |
| Filmmaker or video creator | [AI filmmaking](directory/collections/README.md#collection-ai-filmmaking), [image realism](directory/collections/README.md#collection-image-realism) |
| Web or product designer | [Distinctive interfaces](directory/collections/README.md#collection-distinctive-interfaces), [web motion](directory/collections/README.md#collection-web-motion) |
| Software developer | [Current code](directory/collections/README.md#collection-current-code), [safer code](directory/collections/README.md#collection-safer-code), [shipping](directory/collections/README.md#collection-ship-with-confidence) |
| Agent builder | [Agent foundations](directory/collections/README.md#collection-agent-foundations), [fewer tokens](directory/collections/README.md#collection-fewer-tokens) |
| Working in Hindi or another Indian language | [Speech, voice and translation](directory/collections/README.md#collection-hindi-and-indian-languages) |
| Running AI on your own computer | [Local AI](directory/collections/README.md#collection-local-ai), [setups](directory/setups/README.md) |

## What you can do with it

| Command | Result |
|---|---|
| `tomo find "multiplayer mobile game"` | The parts of a big goal, with something for each |
| `tomo translate "realistic graphics"` | The professional words for a look, and a prompt to paste |
| `tomo explain "hit stop"` | A term in plain words, how to do it and when not to |
| `tomo prompt prompt.gaming.combat-feel-pass` | A prompt ready to fill in |
| `tomo current "forwardRef"` | The current pattern, the version it needs and its official source |
| `tomo inspect .` | Old patterns and known packages in your project |
| `tomo setup recommend` | AI setups that fit this computer |
| `tomo model search "hindi speech"` | Matching models. Add `--live` to search all of Hugging Face |
| `tomo skill create my-skill` | Your own private skill |
| `tomo scout <link>` | A draft entry from a page, project, paper, video link or file |

Commands that change your assistant, your project or this repository show a preview until you add `--yes`. The full list is in the [command guide](docs/cli.md).

## Works with Revim

[Revim](https://github.com/medevilunknown/revim) draws a codebase as a map that you and your assistant can both read. TOMO reads that map to suggest techniques for the parts you actually have, and can write its suggestions back as notes.

```sh
tomo inspect . --revim-edits notes.json
```

Revim is a separate project and optional. See [how they fit together](docs/revim.md).

## How it works

```mermaid
flowchart LR
  R[registry/<br>YAML written by people] --> B[tomo build]
  E[evidence/<br>facts read from GitHub<br>and Hugging Face] --> B
  B --> D[directory/<br>pages you read]
  B --> I[search index]
  I --> S[Skill]
  I --> C[Command]
  I --> M[MCP server]
  I --> X[Offline explorer]
```

Everything comes from one registry, so the pages, the command and the assistants never disagree. Search returns a few short results first and loads full entries only when asked, which keeps the cost in tokens low. See [how to get better results with fewer tokens](docs/tokens.md).

**How good is search?** On 30 everyday questions written before tuning and kept out of it, a useful entry came first 60% of the time and appeared in the first five 77% of the time. The [misses are listed](docs/search.md), and new phrases from you are the best way to fix them.

**What TOMO does not do.** It does not retrain or change your AI model. It gives the model short, sourced entries to work with. In [our two tests](docs/usefulness.md), a strong model gave better advice without TOMO, and its plans made no measurable difference to finished work. So do not expect better answers from it yet. A listing is not an endorsement, and TOMO never installs a listed project for you. Read [the safety model](SECURITY.md).

## Contribute

<img align="right" src="assets/characters/duo-map.webp" alt="" width="210">

You do not need to write code. If you ever searched for something and only later learned its name, that is a contribution.

- [Suggest something](https://github.com/medevilunknown/TOMO/issues/new/choose) with a short form
- [Read the contributor guide](CONTRIBUTING.md), with a worked example
- [See what is planned](ROADMAP.md) and [what works today](docs/progress.md)

## License and credits

Code is licensed under [Apache-2.0](LICENSE), and content under [CC BY 4.0](LICENSE-CONTENT). The TOMO name and artwork are reserved. [What this means for you](LICENSING.md).

Every project, model and dataset listed here keeps its own license and belongs to its creators.
