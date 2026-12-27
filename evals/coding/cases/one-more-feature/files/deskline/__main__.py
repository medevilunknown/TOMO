import argparse
import json

from .api import make_server


def main():
    parser = argparse.ArgumentParser(prog="deskline")
    parser.add_argument("--db", default="desk.db")
    parser.add_argument("--users", default="users.json")
    parser.add_argument("--port", type=int, default=8080)
    args = parser.parse_args()
    with open(args.users, encoding="utf-8") as handle:
        users = json.load(handle)
    server = make_server(args.port, args.db, users)
    print("listening on http://127.0.0.1:%d" % server.server_address[1], flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
