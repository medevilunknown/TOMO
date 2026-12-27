import os
import sys

from .server import make_server


def main():
    data_dir = os.environ.get("DATA_DIR")
    tokens = os.environ.get("API_TOKENS")
    if not data_dir:
        sys.exit("DATA_DIR is required")
    if not tokens:
        sys.exit("API_TOKENS is required")
    try:
        port = int(os.environ.get("PORT", "8080"))
    except ValueError:
        sys.exit("PORT must be a number")
    host = os.environ.get("HOST", "127.0.0.1")
    server = make_server(host, port, data_dir, dict(
        reversed(pair.split(":", 1)) for pair in tokens.split(",")))
    server.serve_forever()


if __name__ == "__main__":
    main()
