import os

from .server import make_server


def main():
    port = int(os.environ.get("PORT", "8080"))
    server = make_server("127.0.0.1", port)
    print("Deskbook is running on http://127.0.0.1:%d" % port)
    server.serve_forever()


if __name__ == "__main__":
    main()
