# Security

## Report a problem

Please do not describe a vulnerability in a public issue.

Open the repository's **Security** tab and choose **Report a vulnerability**. If that button is missing, open an issue that says only that you need a private contact, without details.

Say what you did, what happened and which version or commit you used. This is a volunteer project, so there is no guaranteed response time. Only the newest version of the `main` branch is supported.

## How TOMO protects you

| Risk | Protection |
|---|---|
| An entry contains instructions for your assistant | Entries are marked as data. Validation refuses common steering phrases, and a person reviews every change |
| The MCP server is misused | It only reads the index. It has no tool for files, commands or the network |
| A listed project is harmful | TOMO never installs or runs a listed project. Licenses, permissions and trust status are shown |
| Scout opens a dangerous address | Private networks are blocked, also after redirects. Size and time are limited |
| Secrets leak | Scout refuses input that looks like a key. `tomo inspect` skips private files. Nothing is sent when you search |
| A command changes something by surprise | You see a preview first. Removed skills go to a trash folder |
| Published automation is attacked | GitHub Actions use fixed versions and read-only access wherever possible |

## What it cannot do

- It cannot prove that a listed project is safe. "Source-verified" only means that the facts match the source.
- Pattern checks miss cleverly written attacks. Keep your assistant's own permission prompts switched on.
- Projects can change after they were checked. Look at the source before you install something.

## Network use

Searching, reading, the MCP server and the explorer work without a network. Only `tomo scout` with a web address, `tomo model search "speech" --live`, `tomo update --yes`, `tomo refresh` and `tomo check` connect to other computers. Use `--offline` to prevent that. There is no telemetry.
