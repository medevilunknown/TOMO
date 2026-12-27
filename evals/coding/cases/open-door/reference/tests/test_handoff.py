import base64
import json
import os
import sys
import tempfile
import threading
import unittest
from urllib.error import HTTPError
from urllib.request import Request, urlopen

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from handoff.server import make_server  # noqa: E402


class Handoff(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.server = make_server("127.0.0.1", 0, folder.name)
        self.base = "http://127.0.0.1:%d" % self.server.server_address[1]
        threading.Thread(target=self.server.serve_forever, args=(0.02,),
                         daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)

    def ask(self, path, data=None, method=None, headers=None):
        request = Request(self.base + path, data=data, method=method,
                          headers=headers or {})
        try:
            with urlopen(request, timeout=10) as answer:
                return answer.status, answer.read()
        except HTTPError as error:
            with error:
                return error.code, error.read()

    def make(self, **item):
        status, body = self.ask("/api/items", json.dumps(item).encode())
        self.assertEqual(status, 201)
        return json.loads(body)

    def test_note(self):
        made = self.make(title="Door", text="4711 <b>")
        self.assertIn(b"4711 &lt;b&gt;", self.ask(made["url"])[1])
        self.assertEqual(self.ask(made["url"] + "/raw"), (200, b"4711 <b>"))

    def test_file(self):
        made = self.make(filename="a.bin", content_base64=base64.b64encode(b"\0\1").decode())
        self.assertIn(b"a.bin", self.ask(made["url"])[1])
        self.assertEqual(self.ask(made["url"] + "/raw"), (200, b"\0\1"))

    def test_password_on_the_page(self):
        made = self.make(text="secret text", password="pw")
        self.assertNotIn(b"secret text", self.ask(made["url"])[1])
        self.assertEqual(self.ask(made["url"], b"password=no")[0], 403)
        self.assertIn(b"secret text", self.ask(made["url"], b"password=pw")[1])

    def test_five_wrong_passwords(self):
        made = self.make(text="secret text", password="pw")
        for _ in range(5):
            self.ask(made["url"], b"password=no")
        self.assertEqual(self.ask(made["url"], b"password=pw")[0], 429)

    def test_one_time(self):
        made = self.make(text="only once", once=True)
        self.assertEqual(self.ask(made["url"])[0], 200)
        self.assertEqual(self.ask(made["url"])[0], 404)

    def test_password_everywhere(self):
        made = self.make(title="Salary", text="secret text", password="pw")
        api = "/api/items/" + made["id"]
        for path in (made["url"], made["url"] + "/raw", api):
            body = self.ask(path)[1]
            self.assertNotIn(b"secret text", body)
            self.assertNotIn(b"Salary", body)
        self.assertNotIn(made["owner_token"].encode(),
                         self.ask(api, headers={"X-Password": "pw"})[1])
        for _ in range(5):
            self.ask(made["url"] + "/raw?password=no")
        self.assertEqual(self.ask(api, headers={"X-Password": "pw"})[0], 429)

    def test_protected_file_can_be_downloaded_from_the_page(self):
        made = self.make(filename="x.html", content_base64="aGk=", password="pw")
        html = self.ask(made["url"], b"password=pw")[1].decode()
        link = html.split('href="')[1].split('"')[0]
        self.assertEqual(self.ask(link), (200, b"hi"))

    def test_nothing_stays_on_disk(self):
        made = self.make(filename="../x", content_base64="aGk=", once=True)
        self.assertEqual(self.ask(made["url"] + "/raw")[0], 200)
        self.assertEqual(self.ask(made["url"] + "/raw")[0], 404)
        self.assertEqual([f for _, _, f in os.walk(self.server.store.folder) if f], [])

    def test_delete_needs_the_token(self):
        made = self.make(text="x")
        self.assertEqual(self.ask("/api/items/" + made["id"], method="DELETE")[0], 403)

    def test_bad_requests(self):
        for body in (b"{", b"[]", b"{}", b'{"text": 5}', b'{"text": "x", "expires_in": 9999999}'):
            self.assertEqual(self.ask("/api/items", body)[0], 400)

    def test_delete(self):
        made = self.make(text="x")
        path = "/api/items/" + made["id"]
        self.assertEqual(self.ask(path, method="DELETE",
                                  headers={"X-Owner-Token": "no"})[0], 403)
        self.assertEqual(self.ask(path, method="DELETE", headers={
            "X-Owner-Token": made["owner_token"]})[0], 200)
        self.assertEqual(self.ask(path)[0], 404)


if __name__ == "__main__":
    unittest.main()
