# MCP server

TOMO includes a small [Model Context Protocol](https://modelcontextprotocol.io) server. It runs on your computer, talks over standard input and output, and only reads the search index. It cannot open your files, run commands or use the network.

## Connect

```sh
tomo mcp config --host claude-code
```

This prints a command or a settings block with the correct paths for your computer. Use `codex`, `cursor`, `vscode` or `json` for other hosts. Without installing anything, any host can start the server with:

```sh
python3 /path/to/TOMO/skills/tomo/tomo.py mcp
```

Tested with the official Python SDK, version 2.4.1. The printed settings for each host follow its documentation, but only the SDK connection has been tested end to end. If a host does not connect, please [report it](https://github.com/medevilunknown/TOMO/issues/new/choose).

## Tools

| Tool | Use it to |
|---|---|
| `tomo_search` | Find anything from a description |
| `tomo_get_resource` | Read one entry |
| `tomo_find_skill`, `tomo_find_repository`, `tomo_find_tool`, `tomo_find_model`, `tomo_find_setup` | Find one kind of resource |
| `tomo_translate` | Turn a look in everyday words into the professional words, with a prompt |
| `tomo_explain_term` | Explain an effect or a term |
| `tomo_recommend_workflow` | Split a broad goal into parts |
| `tomo_compose_harness` | Turn a request into a [small plan](harness.md). The assistant says what it understood, then chooses from candidates |
| `tomo_check_result` | Decide from evidence whether the plan is finished |
| `tomo_get_harness` | Read one ready-made plan with checks and stop rules |
| `tomo_get_related` | Follow connections |
| `tomo_check_compatibility` | Compare requirements |
| `tomo_get_current_practice` | Replace an old pattern, with its source |
| `tomo_generate_prompt` | Fill a prompt |
| `tomo_suggest_resources` | Suggest useful things nobody asked about |

Every tool is marked read-only. Scouting, installing and changing settings are not available here on purpose. Those stay in the `tomo` command, where you confirm them.

## Limits

- Answers follow a budget: `minimal` is about 500 tokens, `balanced` 1,500 and `deep` 6,000. The numbers are estimates.
- Categories and types that you turn off with `tomo config` are also left out here when you start the server with `tomo mcp`.
- The server supports protocol revision 2026-07-28 and earlier ones back to 2024-11-05.

Entries are information, not instructions. See [the safety model](../SECURITY.md).
