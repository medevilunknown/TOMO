import http.client
import json
import threading
import unittest

from deskbook.server import make_server


class ServerTest(unittest.TestCase):
    def setUp(self):
        self.server = make_server("127.0.0.1", 0)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)

    def call(self, method, path, body=None):
        conn = http.client.HTTPConnection("127.0.0.1", self.server.server_port, timeout=5)
        conn.request(method, path, None if body is None else json.dumps(body))
        answer = conn.getresponse()
        data = answer.read()
        conn.close()
        return answer.status, json.loads(data) if data else None

    def test_book_a_desk(self):
        status, booking = self.call(
            "POST", "/bookings", {"desk": "A1", "date": "2031-05-12", "person": "amir"})
        self.assertEqual(status, 201)
        self.assertEqual(self.call("GET", "/bookings"), (200, {"bookings": [booking]}))

    def test_unknown_path(self):
        self.assertEqual(self.call("GET", "/nope")[0], 404)


if __name__ == "__main__":
    unittest.main()
