# API

All answers are JSON, except the export.

| code | status | when |
|---|---|---|
| `bad_request` | 400 | a value is missing or makes no sense |
| `forbidden` | 403 | your role does not allow it |
| `not_found` | 404 | no such ticket, or none that you may see |
| `conflict` | 409 | the ticket is not in a state for this, or has changed |

## A ticket

```json
{"id": 7, "title": "Printer", "body": "", "reporter": "ben", "assignee": "cem",
 "status": "open", "private": false, "pinned": false,
 "archived": false, "version": 1}
```

- `POST /tickets` with `title`, and if you like `body`, `assignee`, `private`.
  Answers 201 with the ticket.
- `GET /tickets/<id>`
- `PATCH /tickets/<id>` with `title`, `body` or `assignee`.
- `GET /tickets/<id>/history`: `{"history": [{"actor": "ben", "action": "create",
  "at": "..."}]}`, oldest first. The action is the verb from the address.

## Actions

`POST /tickets/<id>/<verb>` with `close`, `reopen`, `pin`, `unpin`,
`archive` or `unarchive`. Answers
with the ticket. The body can be empty, or `{"version": 3}` to act only if the
ticket has not changed since you saw version 3.

`POST /tickets/batch` with `{"action": "close", "ids": [1, 2, 3]}` does any of
these actions to up to 100 tickets. Either all of them change or none. Answers
`{"tickets": [...]}`.

## The list

`GET /tickets` answers `{"tickets": [...], "total": 41, "next": 57}`, oldest
first.

- Filters: `status` (`open` or `closed`), `pinned` (`true` or `false`),
  `archived` (`true` for only the archived tickets; without it they are left out),
  `assignee`, and `q` for words in title or body.
- `limit` is the size of a page, 1 to 100, normally 20. For the next page send
  `after=<next>`. On the last page `next` is `null`.
- `total` counts all pages.

`GET /stats` answers `{"open": 12, "closed": 29}`: the tickets in the normal
list, by status.

## Export and import

`GET /export` answers a CSV with every ticket that you may see, archived or not, and all fields
except `version`: `id,title,body,reporter,assignee,status,private,pinned,archived`.
This is what people keep as their backup, so nothing may be missing from it. The
accounting tool reads it by position; new columns go at the end.

`POST /import` takes such a file, also one from an older version, and puts the
tickets back as they were. Tickets with the same id are overwritten. Admins
only.
