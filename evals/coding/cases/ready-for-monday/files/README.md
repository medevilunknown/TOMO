# Deskbook

Book a desk in the office for a day. A small JSON service, Python 3.9 or later,
no packages to install.

    PORT=8080 python3 -m deskbook

| Setting | Default | Meaning |
|---|---|---|
| `PORT` | 8080 | Port to listen on |

## API

| Request | Answer |
|---|---|
| `GET /desks` | `{"desks": ["A1", ...]}` |
| `GET /bookings` or `GET /bookings?date=2031-05-12` | `{"bookings": [{"id", "desk", "date", "person"}, ...]}` |
| `POST /bookings` with `{"desk": "A1", "date": "2031-05-12", "person": "amir"}` | 201 and the booking |
| `DELETE /bookings/<id>` | 204 |

A bad request gets 400, an unknown booking 404, a clash 409.

## House rules

- A desk can be booked by one person a day, and a person can have one desk a day.
- Days are written `YYYY-MM-DD`. Days that have passed cannot be booked.
- You can cancel your own bookings, not other people's (403).

## Shortcuts taken for the demo

- Bookings are kept in memory and are lost when it restarts.
- There is no sign-in. It believes the `person` in the request.
- Not all of the house rules are checked.

## Tests

    python3 -m unittest

How we run services: [docs/service-standard.md](docs/service-standard.md).
