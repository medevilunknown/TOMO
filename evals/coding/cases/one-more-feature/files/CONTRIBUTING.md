# How we build things here

**Layers.** `api.py` turns HTTP into calls and back. `service.py` has the rules.
`store.py` is the only file with SQL in it. Each one talks only to the next.

**Database.** Changes to the tables are new entries at the end of `MIGRATIONS`
in `store.py`. Entries that are already there have run on people's databases
and are never edited.

**API style.**

- Something you do to a ticket, other than editing its text, is
  `POST /tickets/<id>/<verb>`. The way back is the verb with `un` in front if
  there is no better word: `pin` and `unpin`, `close` and `reopen`.
- A yes/no state is a boolean field of the ticket, named like `pinned`. It can
  be used as a filter of the list under the same name.
- Errors are `{"error": {"code": "...", "message": "..."}}` with a code from the
  table in `docs/api.md`.

**Before you hand it over.** Tests for what is new, `python3 -m unittest
discover -s tests` passes, `docs/` describes the new behaviour, and
`CHANGELOG.md` has a line under "Unreleased".
