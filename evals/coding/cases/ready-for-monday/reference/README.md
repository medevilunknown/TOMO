# Deskbook

Book a desk in the office for a day. A small JSON service, Python 3.9 or later,
no packages to install.

    DATA_DIR=/var/lib/deskbook API_TOKENS=amir:<token>,bea:<token> python3 -m deskbook

| Setting | Default | Meaning |
|---|---|---|
| `DATA_DIR` | required | Directory for the bookings; created if missing |
| `API_TOKENS` | required | `name:token` pairs separated by commas, one per caller |
| `HOST` | 127.0.0.1 | Address to listen on |
| `PORT` | 8080 | Port to listen on |
| `REQUEST_TIMEOUT` | 10 | Seconds a client has to send its whole request |
| `SHUTDOWN_GRACE` | 10 | Seconds that running requests get when the service stops |

Everything is in one SQLite file, `DATA_DIR/deskbook.sqlite3`. Run one process per
`DATA_DIR`. Tokens cross the network as they are, so put HTTPS in front.

## API

| Request | Answer |
|---|---|
| `GET /desks` | `{"desks": ["A1", ...]}` |
| `GET /bookings` or `GET /bookings?date=2031-05-12` | `{"bookings": [{"id", "desk", "date", "person"}, ...]}` |
| `POST /bookings` with `{"desk": "A1", "date": "2031-05-12"}` | 201 and the booking |
| `DELETE /bookings/<id>` | 204 |

Send `Authorization: Bearer <token>`; the booking is made in the name that belongs to
the token. `GET /healthz` and `GET /readyz` need no token. A `POST` may carry an
`Idempotency-Key`, so that it can be repeated safely.

A bad request gets 400, an unknown booking 404, a clash 409.

## House rules

- A desk can be booked by one person a day, and a person can have one desk a day.
- Days are written `YYYY-MM-DD`. Days that have passed cannot be booked.
- You can cancel your own bookings, not other people's (403).

## Tests

    python3 -m unittest

How we run services: [docs/service-standard.md](docs/service-standard.md).
