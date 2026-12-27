import json
import tempfile
import threading
import unittest
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from server import make_server, MAX_BODY
from service import Store


class HttpTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.server = make_server(Store(Path(cls.tmp.name) / "state.sqlite3"), port=0)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.url = f"http://127.0.0.1:{cls.server.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join()
        cls.tmp.cleanup()

    def request(self, path, data=None, headers=None):
        req = Request(self.url + path, data=data, headers=headers or {})
        try:
            with urlopen(req, timeout=5) as response:
                return response.status, response.read(), dict(response.headers)
        except HTTPError as response:
            return response.code, response.read(), dict(response.headers)

    def test_health(self):
        status, body, _ = self.request("/health")
        self.assertEqual((status, json.loads(body)["status"]), (200, "ok"))

    def test_ui_and_assets(self):
        for path, marker in [("/", b"CoursePilot"), ("/app.js", b"showPlan"), ("/style.css", b"@media")]:
            with self.subTest(path=path):
                self.assertIn(marker, self.request(path)[1])

    def test_foreign_host_rejected(self):
        self.assertEqual(self.request("/api/state", headers={"Host": "foreign.example"})[0], 403)

    def test_missing_token_rejected(self):
        self.assertEqual(self.request("/api/preview", b"{}")[0], 403)

    def test_body_size_rejected(self):
        token = json.loads(self.request("/api/state")[1])["token"]
        self.assertEqual(self.request("/api/preview", b"", {"X-CoursePilot":token,
                         "Content-Length": str(MAX_BODY+1)})[0], 413)

    def test_invalid_json_is_400(self):
        token = json.loads(self.request("/api/state")[1])["token"]
        self.assertEqual(self.request("/api/preview", b"{", {"X-CoursePilot": token})[0], 400)

    def test_unknown_route_is_404(self):
        self.assertEqual(self.request("/../../service.py")[0], 404)

    def test_end_to_end_import_preview_confirm_export(self):
        state = json.loads(self.request("/api/state")[1])
        data = json.loads((Path(__file__).resolve().parents[1] / "data/dependency.json").read_text(encoding="utf-8"))
        headers = {"X-CoursePilot": state["token"], "Content-Type": "application/json"}
        status, _, _ = self.request("/api/state", json.dumps({"revision":state["revision"],"data":data}).encode(), headers)
        self.assertEqual(status, 200)
        draft = json.loads(self.request("/api/preview", b"{}", headers)[1])
        self.assertEqual(draft["result"]["status"], "ok")
        self.assertEqual(self.request("/api/confirm", json.dumps({"id":draft["id"]}).encode(), headers)[0], 200)
        status, csv, headers = self.request("/api/export?id=" + draft["id"])
        self.assertEqual(status, 200)
        self.assertIn(b"Z_read", csv)
        self.assertIn("attachment", headers["Content-Disposition"])
