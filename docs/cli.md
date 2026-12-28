# Commands

Install from a clone with `python3 -m pip install .`, then run `tomo`. Every command has `--help`.

Nothing here needs an account. Commands that change files show a preview first and act only with `--yes`. A few write straight away, but only a file you name, your own settings or a private draft: `init`, `config KEY VALUE`, `skill create`, `scout`, `export` and the `--report` and `--revim-edits` options. `export` never replaces a file without `--yes`.

## Find

| Command | What it does |
|---|---|
| `tomo search "attacks feel weak"` | Finds anything from a description |
| `tomo find "multiplayer mobile game"` | Splits a broad goal into parts and finds something for each |
| `tomo repos "animate a landing page"` | Finds projects only |
| `tomo suggest "build a 3D game"` | Names useful things you may not know about |
| `tomo translate "realistic graphics"` | Turns everyday words into the professional ones, with a prompt to paste. `--for picture` or `--for build` |
| `tomo explain "hit stop"` | Explains a term or effect |
| `tomo get gaming.game-feel.hit-stop` | Prints one full entry |
| `tomo related gaming.game-feel.hit-stop --depth 2` | Follows its connections |
| `tomo compat project.react project.motion` | Compares the entries' stated requirements |
| `tomo graph gaming.game-feel.hit-stop --format mermaid` | Draws the connections |

`search` accepts filters: `--type`, `--category`, `--license`, `--works-with`, `--cost`, `--difficulty`, `--verification`, `--status`, `--works-offline` and `--limit`.

## Use

| Command | What it does |
|---|---|
| `tomo prompt prompt.gaming.combat-feel-pass --set engine=Godot` | Fills a prompt. `--version short`, `detailed` or `agent` |
| `tomo current "forwardRef"` | Shows the current pattern with its source. `--file app.jsx` checks one file |
| `tomo inspect .` | Reads your project's versions, looks for old patterns and reads a Revim map |
| `tomo harness compose "my game hits feel weak"` | Makes a [small plan](harness.md): method, helpers, permissions and checks. `--project .` reads your project first, `--out plan.json` keeps the plan |
| `tomo harness check plan.json evidence.json` | Says whether the work is finished. A pass without evidence does not count |
| `tomo harness compare project.superpowers project.openspec` | Puts outside ways of working side by side |
| `tomo harness show harness.modernize` | Shows a working plan with permissions and stop rules. Also `list` and `search` |
| `tomo setup recommend --ram 16 --os macos` | Compares setups with a computer. Without options it reads this one. Also `list`, `show` and `search` |
| `tomo model search "hindi speech"` | Finds listed models. `--live` searches Hugging Face, `--kind datasets` finds datasets |

`inspect` reads manifests and source text. It runs nothing from the project and skips lockfiles, private files and generated folders.

## Skills

```sh
tomo skill list
tomo skill search "slow tests"
tomo skill inspect test-suite-cleanup
tomo skill create release-notes --does "Write release notes" --when "A version is ready" --step "Read the changes"
tomo skill validate release-notes
tomo skill enable test-suite-cleanup --to claude --yes
tomo skill disable test-suite-cleanup --to claude --yes
```

`update`, `remove` and `export` manage your own skills. They live in TOMO's settings folder and are never published. `--to` accepts `claude`, `codex` or a folder. Add `--project` to use the current project only.

## Connect

| Command | What it does |
|---|---|
| `tomo sync claude --yes` | Copies the TOMO skill to your assistant. `codex` or a folder also work. Undo with `--remove` |
| `tomo mcp config --host cursor` | Prints connection settings for `claude-code`, `codex`, `cursor`, `vscode` or `json` |
| `tomo connect scrapling --host cursor` | Prints how to connect an outside tool. It installs nothing. Without a name it lists them |
| `tomo mcp` | Runs the [MCP server](mcp.md) |
| `tomo scout <link or file>` | Prepares a [draft entry](scout.md) |

## Settings and maintenance

| Command | What it does |
|---|---|
| `tomo init` | Creates a settings file |
| `tomo config disabled_categories '["marketing"]'` | Changes a setting. Without values it prints them all |
| `tomo doctor` | Checks the installation |
| `tomo stats` | Counts entries |
| `tomo export --format explorer` | Writes Explorer.html. `json` and `markdown` print, or go to a file with `--out FILE` |
| `tomo update --yes` | Updates a clean clone from Git |
| `tomo completion zsh` | Prints shell completion for `bash`, `zsh` or `fish` |

Settings, your drafts, your skills and a log of changes stay in `~/.config/tomo`. Set `TOMO_HOME` to move that folder. The settings are `budget`, `offline`, `disabled_categories`, `disabled_types` and `integrations` (`github`, `huggingface`, `revim`).

## For maintainers

Run these in a clone after `python3 -m pip install -e '.[dev]'`.

| Command | What it does |
|---|---|
| `tomo validate` | Checks every entry |
| `tomo build` | Writes the search index, the directory and the README numbers. `--dry-run` only reports |
| `tomo check --report report.md` | Opens source pages and looks for the quoted sentences |
| `tomo refresh --report report.md` | Compares stored facts with GitHub and Hugging Face. `--yes` stores the new facts |

`refresh` needs `TOMO_GITHUB_TOKEN`. Create a token without any scopes. It is sent only to GitHub's API.

## Options for every command

`--json`, `--offline`, `--verbose`, `--dry-run`, `--budget minimal|balanced|deep` and `--config FILE`.
