# Better results with fewer tokens

A token is a small piece of text. AI services charge for every token a model reads and writes. An agent also sends the whole conversation again at each step, so one large file can be paid for many times.

TOMO does not change or train a model. It helps your assistant read less and choose better.

## How TOMO saves tokens

| Step | What the assistant reads | Size |
|---|---|---|
| Before you ask | The name and description of the TOMO skill | about 170 tokens |
| When TOMO is used | The skill's instructions | about 1,000 tokens |
| Search | A few short results | about 100 tokens |
| Open one result | One complete entry | about 100 to 300 tokens |
| For comparison | The whole registry | about 150,000 tokens |

These are estimates based on text length, measured on 2026-12-27. Search runs on your computer and uses no model.

The skill is lighter than the [MCP server](mcp.md). The server describes its tools in about 3,300 tokens, unless your assistant loads tools only when needed. Use one of them, not both.

TOMO saves tokens when it replaces web searches and wrong attempts. It adds tokens when the assistant already knows the answer.

## What to do, in this order

1. **Measure.** Use [ccusage](../directory/projects/ai-agents.md#project-ccusage) or a similar tool to see where tokens go. Compare [whole sessions](../directory/techniques/ai-agents.md#ai-agents-evaluation-whole-session-cost), not single answers.
2. **Start a new session for each task.** Carry over a [short note](../directory/techniques/ai-agents.md#ai-agents-context-fresh-session).
3. **Shorten AGENTS.md or CLAUDE.md** to [rules the agent cannot find out itself](../directory/techniques/ai-agents.md#ai-agents-context-short-instruction-files).
4. **Turn off MCP servers you do not use**, or [load tools on demand](../directory/techniques/ai-agents.md#ai-agents-context-on-demand-tool-loading).
5. **Filter long output** [before the model reads it](../directory/techniques/ai-agents.md#ai-agents-context-tool-output-filtering).
6. **Keep the start of each request the same**, so the [cache](../directory/techniques/ai-agents.md#ai-agents-context-stable-prompt-prefix) works.
7. **Choose effort and model per task**, [before the session starts](../directory/techniques/ai-agents.md#ai-agents-context-effort-and-model-routing).
8. **Look up code by symbol** in large projects, [instead of opening whole files](../directory/techniques/ai-agents.md#ai-agents-context-symbol-level-retrieval).

The full list is in the [Fewer tokens](../directory/collections/README.md#collection-fewer-tokens) collection.

## What recent studies found

| Idea | Result |
|---|---|
| Lower effort from high to medium | [17 to 40% lower cost](https://arxiv.org/abs/2612.11850) in one coding agent |
| Navigate code by symbol | [10 to 30% lower cost](https://arxiv.org/abs/2612.29124), same success |
| Ask for short answers | [Cheaper on most models](https://arxiv.org/abs/2606.24083) |
| Shorten your own prompt | [Higher cost and worse answers](https://arxiv.org/abs/2606.24083) |
| Add a long AGENTS.md | [Over 20% higher cost](https://arxiv.org/abs/2602.11988), no general gain |
| Remove old tool results at every step | [1.6 to 2.3 times the input cost](https://arxiv.org/abs/2612.28038), because the cache breaks |
| Remove old results when cached input is cheap | [38 to 116% higher cost](https://arxiv.org/abs/2611.22238). Without a cache discount it saved 19 to 36% |

So fewer tokens do not always mean a smaller bill. Each result belongs to the models and tasks of its study. More are in [Research papers](../directory/papers/README.md).

## What we tried ourselves

Tried on 2026-12-27 on a Mac, without network access, on this repository. Sizes are in bytes, not tokens, and one trial is not a benchmark.

| Tool | Before | After |
|---|---|---|
| rtk, `git log -n 40` | 6,084 | 3,186 |
| sqz, `git log -n 40` | 6,084 | 2,445 |
| rtk and sqz, `git ls-files` | 8,142 | 8,142 |
| TOON, 449 similar records | 82,738 | 41,659 |
| TOON, a nested JSON schema | 6,005 | 6,446 |
| Repomix `--compress`, source folder | 219,496 | 94,422 |

The code search tools Semble, CodeGraph, code-review-graph and ripwire each found the right function. Entries for tools that we tried are marked Tested and say what was done. For all others we looked at [public evidence](stars.md) only.
