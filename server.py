"""Local HTTP UI and JSON API. Bind loopback; container publication must also be loopback."""
import argparse
import json
import os
import secrets
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit, parse_qs
from service import Store, Conflict

ROOT = Path(__file__).parent
MAX_BODY = 1024 * 1024


def make_server(store, host="127.0.0.1", port=8765):
    token = secrets.token_urlsafe(32)

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def send(self, status, content, mime="application/json; charset=utf-8", download=None):
            if isinstance(content, (dict, list)):
                content = json.dumps(content, ensure_ascii=False)
            body = content.encode("utf-8") if isinstance(content, str) else content
            self.send_response(status)
            self.send_header("Content-Type", mime)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Content-Security-Policy", "default-src 'self'; frame-ancestors 'none'; form-action 'self'")
            if download:
                self.send_header("Content-Disposition", 'attachment; filename="' + download + '"')
            self.end_headers()
            self.wfile.write(body)

        def dispatch(self, post=False):
            # Reject foreign host names; no cross-origin access or public hosting.
            if self.headers.get("Host") not in (f"localhost:{self.server.server_port}",
                                                f"127.0.0.1:{self.server.server_port}"):
                return self.send(403, {"error": "僅允許本機連線"})
            path = urlsplit(self.path).path
            query = parse_qs(urlsplit(self.path).query)
            try:
                if post:
                    if self.headers.get("X-CoursePilot") != token:
                        return self.send(403, {"error": "請重新載入頁面"})
                    size = int(self.headers.get("Content-Length", "0"))
                    if not 0 < size <= MAX_BODY:
                        return self.send(413, {"error": "輸入上限為 1 MB"})
                    body = json.loads(self.rfile.read(size))
                    if not isinstance(body, dict):
                        raise ValueError("請求須為 JSON 物件")
                    if path == "/api/state":
                        return self.send(200, store.save(body.get("revision"), body.get("data")))
                    if path == "/api/preview":
                        return self.send(200, store.preview())
                    if path == "/api/confirm":
                        if not isinstance(body.get("id"), str):
                            raise ValueError("缺少草稿 ID")
                        return self.send(200, store.confirm(body["id"]))
                else:
                    if path == "/health":
                        store.state()
                        return self.send(200, {"status": "ok"})
                    if path == "/api/state":
                        return self.send(200, {**store.state(), "token": token})
                    if path == "/api/history":
                        return self.send(200, store.history())
                    if path == "/api/plan":
                        return self.send(200, store.plan(query.get("id", [""])[0]))
                    if path == "/api/export":
                        return self.send(200, store.export_csv(query.get("id", [""])[0]),
                                         "text/csv; charset=utf-8", "coursepilot-plan.csv")
                    assets = {"/": ("index.html", "text/html; charset=utf-8"),
                              "/app.js": ("app.js", "text/javascript; charset=utf-8"),
                              "/style.css": ("style.css", "text/css; charset=utf-8")}
                    if path in assets:
                        name, mime = assets[path]
                        return self.send(200, (ROOT / "web" / name).read_bytes(), mime)
                self.send(404, {"error": "找不到資源"})
            except Conflict as exc:
                self.send(409, {"error": str(exc)})
            except (ValueError, TypeError, KeyError) as exc:
                self.send(400, {"error": str(exc)})
            except Exception:
                self.send(500, {"error": "內部錯誤，請檢查資料庫路徑與寫入權限"})

        def do_GET(self):
            self.dispatch()

        def do_POST(self):
            self.dispatch(True)

    return ThreadingHTTPServer((host, port), Handler)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default=os.environ.get("COURSEPILOT_HOST", "127.0.0.1"))
    parser.add_argument("--port", default=8765, type=int)
    parser.add_argument("--db", default=os.environ.get("COURSEPILOT_DB", "var/coursepilot.sqlite3"))
    args = parser.parse_args()
    server = make_server(Store(args.db), args.host, args.port)
    print(f"CoursePilot: http://127.0.0.1:{args.port}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
