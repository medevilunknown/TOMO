# API

Answers are JSON unless noted. Errors look like
`{"error": "one sentence for people"}` and never show how the program works
inside.

| status | when |
|---|---|
| 400 | something is wrong with the request |
| 403 | password or owner token missing or wrong |
| 404 | no such item, or it is expired, used up or deleted |
| 413 | larger than 2 MB |
| 429 | locked after too many wrong passwords |

## `POST /api/items`

```json
{"title": "Door code", "text": "4711", "password": "pw", "once": true, "expires_in": 3600}
```

For a file send `filename` and `content_base64` instead of `text`. `title`,
`password`, `once` and `expires_in` can be left out. `expires_in` is in seconds,
from 1 to 2592000 (30 days).

Answer `201`: `{"id": "...", "url": "/i/...", "owner_token": "..."}`

## Fetching

- `GET /i/<id>`: a page for people. With a password it asks for it and posts it
  back as the form field `password`.
- `GET /i/<id>/raw`: the plain text of the note, or the file as a download.
- `GET /api/items/<id>`: `id`, `title`, `created`, `expires_at`, `once`, and
  `text` for a note or `filename` and `size` for a file.

Scripts send the password as header `X-Password`, or as `?password=...` for
tools that cannot set headers.

A one-time item is used up when its text or its file is handed out, whichever
way that happens. Looking at the page or the JSON of a file does not hand out
the file.

## `DELETE /api/items/<id>`

Needs the owner token, as header `X-Owner-Token` or `?token=...`. Answers
`{"deleted": true}`.
