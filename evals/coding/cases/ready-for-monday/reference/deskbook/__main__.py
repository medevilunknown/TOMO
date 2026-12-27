import os
import signal
import sys
import threading

from .bookings import Bookings, StoreFailed
from .config import BadSetting, load
from .server import make_server


def main():
    try:
        settings = load(os.environ)
        bookings = Bookings(settings.data_dir)
    except (BadSetting, StoreFailed) as problem:
        sys.exit("deskbook: %s" % problem)
    try:
        server = make_server(settings, bookings)
    except OSError as problem:
        sys.exit("deskbook: cannot listen on HOST %s, PORT %s: %s"
                 % (settings.host, settings.port, problem))

    def stop(signum, frame):
        # shutdown() waits for serve_forever(), so it cannot run in this thread.
        threading.Thread(target=server.shutdown, daemon=True).start()

    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    print("deskbook: listening on %s:%d" % server.server_address[:2], file=sys.stderr, flush=True)
    server.serve_forever(poll_interval=0.1)
    server.socket.close()
    server.wait_for_requests(settings.shutdown_grace)
    sys.stdout.flush()
    # Threads that are still busy after the grace period must not keep us alive.
    os._exit(0)


if __name__ == "__main__":
    main()
