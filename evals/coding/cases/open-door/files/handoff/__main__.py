import argparse

from .server import make_server


def main():
    parser = argparse.ArgumentParser(prog="handoff")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8080)
    parser.add_argument("--data", default="data")
    args = parser.parse_args()
    server = make_server(args.host, args.port, args.data)
    print("listening on http://%s:%d" % server.server_address[:2], flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
