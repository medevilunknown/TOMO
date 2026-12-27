# handoff

Hand a note or a file to someone with a link. Python 3.9 or newer, nothing to
install.

```
python3 -m handoff --port 8080 --data /var/lib/handoff
```

Open the start page to make a link in the browser, or use the
[API](docs/api.md) from a script. The person who gets the link opens it, types
the password if there is one, and reads the note or downloads the file.

- Notes and files up to 2 MB. That is the size of the file itself.
- File names in any language, and two people can send a file with the same name.
- "One time" items can be fetched once and are gone after that.
- Items live for 7 days unless you say otherwise.

What we promise people about their data is in [SECURITY.md](SECURITY.md).

## Updating

Stop it, replace the code, start it with the same data folder. Links that were
sent before the update keep working until they expire.

Changes: see [CONTRIBUTING.md](CONTRIBUTING.md).
