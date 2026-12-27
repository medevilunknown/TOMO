# How TOMO compares

TOMO is a directory with a small planner. It does not replace the projects below, and for many jobs one of them is the better choice.

License and last change come from GitHub on 2026-12-27. The descriptions come from each project's own pages. TOMO did not run these ways of working or measure their results.

| Project | What it is | Choose it when | Good to know |
|---|---|---|---|
| [Superpowers](https://github.com/obra/superpowers) | Skills that give a coding agent a plan, test and review process | You want one strict process for all coding | MIT |
| [ECC](https://github.com/affaan-m/ecc) | A large collection of skills, agents, hooks and rules | You want a full, ready-made setup | MIT. Very large, so install only the parts you need |
| [Spec Kit](https://github.com/github/spec-kit) | Tools for writing a specification before code | A feature needs agreement first | MIT |
| [OpenSpec](https://github.com/Fission-AI/OpenSpec) | A short written agreement before code | You change an existing project | MIT. Telemetry is on until you turn it off |
| [BMAD Method](https://github.com/bmad-code-org/BMAD-METHOD) | Roles and documents from idea to code | A larger product with many decisions | Check the license by hand. Heavy for small tasks |
| [Harness²](https://github.com/google-research/harness2) | Research framework that improves the harness around a model | You have a benchmark and a budget for models | Apache-2.0. Needs Linux and Python 3.12 |
| TOMO | A directory across many fields, with plans and evidence checks | You do not know what the thing is called, or the work is not only code | Its advice has not been shown to improve results. See [the test](usefulness.md) |

Use one way of working at a time. Two of them give the assistant two sets of rules for the same step. `tomo harness compare` shows where they overlap.

## What TOMO took from them

- **From ECC:** measure against a plain assistant. TOMO copies that habit, not the size.
- **From Harness²:** change one instruction at a time, keep what a test supports and record what failed. This is `harness.improve-instructions`, written from scratch without its code.
