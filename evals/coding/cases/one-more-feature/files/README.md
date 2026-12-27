# deskline

A small ticket desk with an HTTP API. Python 3.9 or newer, nothing to install;
the tickets are in one SQLite file.

```
python3 -m deskline --db desk.db --users users.json --port 8080
```

`users.json` says who has which role: `{"ana": "admin", "ben": "member",
"vic": "viewer"}`. The proxy in front of deskline takes care of logging in and
passes the name on in the header `X-User`.

- [docs/api.md](docs/api.md): what the API can do
- [docs/rules.md](docs/rules.md): who may do what, and how tickets behave
- [CONTRIBUTING.md](CONTRIBUTING.md): how we build things here

To update, replace the code and start it again. The database is brought up to
date at the start.
