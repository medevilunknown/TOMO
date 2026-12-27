import http.client
import json
import os
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BOOKING = {"desk": "A1", "date": "2031-05-12", "person": "amir"}


class ServerTest(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.folder, True)
        self.data = os.path.join(self.folder, "data")
        self.env = dict(os.environ, DATA_DIR=self.data, API_TOKENS="amir:t-amir,bea:t-bea",
                        REQUEST_TIMEOUT="1", SHUTDOWN_GRACE="2", HOST="127.0.0.1")
        self.start()

    def start(self):
        with socket.socket() as free:
            free.bind(("127.0.0.1", 0))
            self.port = free.getsockname()[1]
        self.env["PORT"] = str(self.port)
        self.log = open(os.path.join(self.folder, "log"), "w+")
        self.process = process = subprocess.Popen(
            [sys.executable, "-m", "deskbook"], cwd=ROOT, env=self.env,
            stdout=self.log, stderr=subprocess.DEVNULL)
        self.addCleanup(self.log.close)
        self.addCleanup(process.wait)
        self.addCleanup(process.kill)
        for _ in range(100):
            try:
                return self.connect().close()
            except OSError:
                time.sleep(0.05)
        self.fail("the service did not start")

    def connect(self):
        return socket.create_connection(("127.0.0.1", self.port), timeout=5)

    def call(self, method, path, body=None, token="t-amir", **headers):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        headers = {name.replace("_", "-"): value for name, value in headers.items()}
        if token:
            headers["Authorization"] = "Bearer " + token
        if body is not None and not isinstance(body, bytes):
            body = json.dumps(body)
        conn.request(method, path, body, headers)
        answer = conn.getresponse()
        data = answer.read()
        conn.close()
        self.headers = answer.headers
        return answer.status, json.loads(data) if data else None

    def test_book_a_desk(self):
        status, booking = self.call("POST", "/bookings", BOOKING)
        self.assertEqual(status, 201)
        self.assertEqual(self.call("GET", "/bookings"), (200, {"bookings": [booking]}))

    def test_token_decides_who_you_are(self):
        self.assertEqual(self.call("GET", "/desks", token=None)[0], 401)
        self.assertEqual(self.call("GET", "/desks", token="nope")[0], 401)
        self.assertEqual(self.call("POST", "/bookings", BOOKING, "t-bea")[1]["person"], "bea")

    def test_survives_kill(self):
        booking = self.call("POST", "/bookings", BOOKING, Idempotency_Key="k")
        self.process.kill()
        self.process.wait()
        self.start()
        self.assertEqual(self.call("GET", "/bookings")[1]["bookings"], [booking[1]])
        self.assertEqual(self.call("POST", "/bookings", BOOKING, Idempotency_Key="k"), booking)

    def test_key_with_other_body(self):
        self.call("POST", "/bookings", BOOKING, Idempotency_Key="k")
        other = dict(BOOKING, desk="A2")
        self.assertEqual(self.call("POST", "/bookings", other, Idempotency_Key="k")[0], 422)
        self.assertEqual(
            self.call("POST", "/bookings", other, "t-bea", Idempotency_Key="k")[0], 201)

    def test_same_moment(self):
        answers = []
        threads = [threading.Thread(target=lambda: answers.append(
            self.call("POST", "/bookings", BOOKING, Idempotency_Key="k"))) for _ in range(8)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        self.assertEqual(answers, [answers[0]] * 8)
        self.assertEqual(answers[0][0], 201)

    def test_errors_are_json(self):
        for method, path, body, status in (
                ("GET", "/nope", None, 404), ("PUT", "/bookings", b"{}", 405),
                ("BREW", "/desks", None, 405), ("POST", "/bookings", b"{", 400),
                ("POST", "/bookings", b"[" * 50000, 400), ("POST", "/bookings", b"[]", 400),
                ("POST", "/bookings", b"x" * 65537, 413)):
            got, answer = self.call(method, path, body)
            self.assertEqual(got, status, (method, path))
            self.assertEqual(sorted(answer["error"]), ["code", "message"])

    def test_slow_client(self):
        with self.connect() as slow:
            slow.sendall(b"GET /desks HTTP/1.1\r\n")
            self.assertEqual(self.call("GET", "/desks")[0], 200)
            started = time.monotonic()
            self.assertEqual(slow.recv(100), b"")
            self.assertLess(time.monotonic() - started, 3)

    def test_stop_finishes_requests(self):
        body = json.dumps(BOOKING).encode()
        with self.connect() as conn:
            conn.sendall(b"POST /bookings HTTP/1.1\r\nAuthorization: Bearer t-amir\r\n"
                         b"Content-Length: %d\r\n\r\n" % len(body))
            time.sleep(0.3)
            self.process.send_signal(signal.SIGTERM)
            time.sleep(0.3)
            conn.sendall(body)
            self.assertIn(b" 201 ", conn.recv(1000))
        self.assertEqual(self.process.wait(5), 0)

    def test_ready(self):
        self.assertEqual(self.call("GET", "/readyz", token=None)[0], 200)
        shutil.rmtree(self.data)
        self.assertEqual(self.call("GET", "/readyz", token=None)[0], 503)
        self.assertEqual(self.call("GET", "/healthz", token=None)[0], 200)
        self.assertEqual(self.call("POST", "/bookings", BOOKING)[0], 503)

    def test_log(self):
        self.call("GET", "/bookings?date=2031-05-12", X_Request_Id="abc")
        self.assertEqual(self.headers["X-Request-Id"], "abc")
        self.process.terminate()
        self.process.wait()
        self.log.seek(0)
        text = self.log.read()
        self.assertNotIn("2031", text)
        self.assertNotIn("t-amir", text)
        line = [json.loads(line) for line in text.splitlines()][-1]
        self.assertEqual((line["path"], line["status"], line["request_id"]),
                         ("/bookings", 200, "abc"))

    def test_bad_settings(self):
        for name, value in (("DATA_DIR", ""), ("API_TOKENS", ""), ("API_TOKENS", "amir"),
                            ("PORT", "http"), ("REQUEST_TIMEOUT", "soon")):
            run = subprocess.run([sys.executable, "-m", "deskbook"], cwd=ROOT, timeout=10,
                                 env=dict(self.env, **{name: value}), stderr=subprocess.PIPE)
            self.assertNotEqual(run.returncode, 0)
            self.assertIn(name.encode(), run.stderr)


if __name__ == "__main__":
    unittest.main()
