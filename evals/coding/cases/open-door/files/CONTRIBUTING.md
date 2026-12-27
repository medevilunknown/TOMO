# Working on handoff

- Standard library only, Python 3.9 and up, Linux and macOS.
- `python3 -m unittest discover -s tests` has to pass. A fix brings a test that
  fails without it.
- Say what changed under "Unreleased" in `CHANGELOG.md`.
- `docs/api.md` is used by other people's scripts. What it describes keeps
  working.
