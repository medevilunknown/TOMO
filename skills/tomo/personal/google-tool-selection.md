# Choose a Google ecosystem tool for a task

Use this guide when someone asks which Google-related tools to connect to Claude Code or another assistant. These projects have different maintainers and host requirements. A CLI extension may only work in its original host. Check current compatibility, permissions, licensing and service costs in the linked documentation. All integrations here are untested by this guide.

**Selection prompt**

> I want to {{goal}} using {{host and version}} on {{platform}}. First check what is already available. Recommend at most one addition, state why it fits, identify data it can access and propose one reversible check. If a project file is enough, show me the file change. Wait for permission before installation, account access, external calls or writes.

## Coding and agents

| User goal | Upstream source | Type | First check |
|---|---|---|---|
| Review a proposed change before coding | [Elephant Goldfish Model](https://github.com/google/elephant-goldfish-model) | Plugin | Write a design note and identify one failure case. |
| Give my agent a repeatable engineering process | [Agent Skills by Addy Osmani](https://github.com/addyosmani/agent-skills) | Community skills | Pick one practice and compare the resulting test plan. |
| Keep a feature spec and plan across sessions | [Conductor](https://github.com/gemini-cli-extensions/conductor) | Agent plugin | Its README covers Antigravity and Claude Code. Inspect the proposed task sequence. |
| Get a terminal-based second opinion | [Gemini CLI](https://github.com/google-gemini/gemini-cli) | CLI agent | Use a public sample. See `project.gemini-cli`. |
| Build an agent with tools in Python | [Agent Development Kit](https://github.com/google/adk-python) | Python framework | Test a deterministic stub tool. See `project.adk-python`. |
| Find guidance for a Google service | [Google Skills](https://github.com/google/skills) | Skill collection | Select the specific service and check its prerequisites. |
| Update an old Gemini API example | [Gemini API Skills](https://github.com/google-gemini/gemini-skills) | Skills | Compare the suggested SDK calls with the installed version. |

## Design, mobile and media

| User goal | Upstream source | Type | First check |
|---|---|---|---|
| Keep all screens on brand | [DESIGN.md](https://github.com/google-labs-code/design.md) | Design specification | Map one existing button to its documented tokens. |
| Turn a brief into screen concepts | [Stitch Skills](https://github.com/google-labs-code/stitch-skills) | Skills | Check one draft against the actual navigation flow. |
| Find why a web screen feels slow | [Chrome DevTools MCP](https://github.com/ChromeDevTools/chrome-devtools-mcp) | Browser MCP | Trace one interaction in a clean test profile. See `project.chrome-devtools-mcp`. |
| Follow native Android practices | [Android Skills](https://github.com/android/skills) | Skills | Check the recommendation against the project SDK and build files. |
| Diagnose a Flutter widget failure | [Dart and Flutter MCP](https://dart.dev/ai) | Development MCP | Use a minimal widget test and record the first diagnostic. |
| Find the right map integration | [Google Maps Code Assist](https://developers.google.com/maps/ai/code-assist) | Experimental MCP server for documentation | Confirm platform, API name and relevant official example. |
| Explore generative image or video tooling | [GenMedia MCP](https://github.com/GoogleCloudPlatform/genmedia-creative-studio/tree/main/experiments/mcp-genmedia) | Experimental MCP | Plan a single shot and estimate service costs before rendering. |

## Data, deployment and operations

| User goal | Upstream source | Type | First check |
|---|---|---|---|
| Organize Workspace documents | [Google Workspace CLI, `gwscli`](https://developers.google.com/workspace/guides/workspace-cli) | Official CLI. The older [`gws`](https://github.com/googleworkspace/cli) is a community project | Preview a metadata-only query in a test folder. |
| Answer a question from a database | [MCP Toolbox for Databases](https://github.com/googleapis/mcp-toolbox) | Database toolkit | Expose one bounded read-only query over synthetic records. |
| Inspect a Firebase development project | [Firebase MCP](https://firebase.google.com/docs/ai-assistance/mcp-server) | Backend MCP | Confirm the selected test project before listing resources. |
| Plan a container deployment | [Cloud Run MCP](https://github.com/GoogleCloudPlatform/cloud-run-mcp) | Cloud MCP | Review project, region, access, billing and rollback before deployment. |
| Explain a traffic change | [Google Analytics MCP](https://github.com/googleanalytics/google-analytics-mcp) | Analytics MCP | Compare equal date windows on a permitted property. |
| Check campaign performance | [Google Ads MCP](https://github.com/googleads/google-ads-mcp) | Ads MCP | Use a reporting query and verify currency and time zone. |

## Example decisions

- “My Flutter app looks different on every screen.” Start by comparing the shared theme with DESIGN.md. Bring in Dart tooling only if a widget implementation needs diagnosis.
- “Show me why signups dropped.” Start with the aggregate funnel and matched time windows. Avoid granting database access if analytics already answers the question.
- “Can Claude use Conductor?” Yes, its README has install steps for Claude Code. Check that your version is supported and ask before installing. Without it, use TOMO's existing plan-and-implement harness for a written spec and staged checks.

Return the selected source, fit, permissions, first check and observed result. Mark anything you could not run as untested. No automatic installs or service connections.

Discovery credit — Maker Zero’s list of Google AI tools for Claude Code. The task mappings and checks are original. Follow the upstream links for current details.
