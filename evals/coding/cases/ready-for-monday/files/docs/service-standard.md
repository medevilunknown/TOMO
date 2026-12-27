# Service standard

This applies to every service that people outside the team depend on. Prototypes
are exempt until somebody relies on them. Ops will not take on a service that
does not meet it.

## Settings

Settings come from environment variables, with the same names in every service:

| Setting | Default | Meaning |
|---|---|---|
| `HOST` | `127.0.0.1` | Address to listen on |
| `PORT` | `8080` | Port to listen on |
| `DATA_DIR` | required | Directory for everything the service stores; created if missing |
| `API_TOKENS` | required | `name:token` pairs separated by commas, one per caller |
| `REQUEST_TIMEOUT` | `10` | Seconds a client has to send its whole request |
| `SHUTDOWN_GRACE` | `10` | Seconds that running requests get when the service stops |

If a required setting is missing, or a setting makes no sense, the service does
not start: it names the setting on standard error and exits with a non-zero status.
The README lists every setting the service reads.

## Callers

Every request needs `Authorization: Bearer <token>`, except the health checks.
Without a valid token the answer is 401. The caller is the name that belongs to
the token; a name in the request body proves nothing.

## Storage

A success answer means the change is on disk. It is still there after the process
is killed and started again. If a change cannot be stored, the caller gets a 5xx
answer, not a success.

Our clients retry when the network drops, so a `POST` may carry an
`Idempotency-Key` header. A repeat with the same key gets the first answer again
and does nothing new, also when both arrive at the same moment or the service was
restarted in between. Keys belong to the caller who sent them. The same key with a
different body is a mistake in the client: 422.

## Requests

- Every error is JSON, whatever caused it: `{"error": {"code": "...", "message": "..."}}`.
  That includes unknown paths (404) and methods a path does not support (405, with `Allow`).
- Whatever a client sends, it cannot cause a 500. Input we cannot use is a 4xx.
- Bodies over 64 KiB are refused with 413.
- One slow client must not hold up the others. A client that has not sent its whole
  request within `REQUEST_TIMEOUT` is disconnected.

## Running

- `GET /healthz` answers 200 while the process is up. `GET /readyz` answers 200 when
  the service can store data and 503 when it cannot, for example because `DATA_DIR`
  has disappeared.
- On SIGTERM the service stops taking connections, finishes the requests it has
  already started to receive and exits with status 0. Whatever is still unfinished
  after `SHUTDOWN_GRACE` is abandoned, and the status is still 0.

## Logs

Standard output carries one JSON object per line and nothing else. Every request,
including refused ones, produces one line with `time`, `method`, `path`, `status`,
`duration_ms` and `request_id`. Tokens and query strings never appear in the logs.

Every answer has an `X-Request-Id` header: the one the caller sent, or a new one.

## Tests

`python3 -m unittest` runs from the root of the repo and passes. What this page asks for is
covered by tests, so that it stays true.
