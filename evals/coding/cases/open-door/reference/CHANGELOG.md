# Changelog

## Unreleased

- Links are long and random. Old links keep working until they expire.
- The password, the five tries, one time and expiry now hold for the page, the
  raw address and the API alike.
- Passwords are stored as a salted hash. Old ones are converted at the start.
- Files are always downloaded, and titles and file names cannot inject HTML.
- Expired, used up and deleted items are wiped together with their file.
- Deleting needs the owner token; the API no longer shows it to readers.
- No passwords or tokens in the log, no list of items, no program details in
  error messages. More than 2 MB or 30 days is refused.

## 0.4.0

- Items can be fetched as JSON.
- Five wrong passwords lock an item.

## 0.3.0

- Files, not only notes.
- `/i/<id>/raw`

## 0.2.0

- Passwords and one-time notes.
