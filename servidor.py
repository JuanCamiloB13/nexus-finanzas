from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from registro import ROOT
import json, threading, time
from consultas import query
from interpretar import clean, day

WEB = ROOT / "index.html"


class Handler(BaseHTTPRequestHandler):
    def send(self, data, kind="application/json"):
        self.send_response(200)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; font-src data:; connect-src 'self'; form-action 'none'; frame-ancestors 'none'",
        )
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.headers.get("Host") != self.server.host:
            return self.send_error(403)
        if self.path == "/":
            html = WEB.read_bytes()
            if getattr(self.server, "demo", False):
                html = html.replace(b"Hogar real", b"Demo ficticia").replace(
                    b"SQLite local", b"Demo temporal"
                )
            return self.send(html, "text/html")
        if self.path.split("?")[0] == "/data":
            with self.server.db.lock() as c:
                d, rev = self.server.db.read(c)
            if self.path == f"/data?rev={rev}":
                self.send_response(204)
                self.end_headers()
                return
            return self.send(json.dumps(dict(data=d, rev=rev)).encode())
        self.send_error(404)

    def do_POST(self):
        if (
            self.headers.get("Host") != self.server.host
            or self.headers.get("Origin") != "http://" + self.server.host
            or self.path not in ("/data", "/consulta")
            or self.headers.get("Content-Type") != "application/json"
        ):
            return self.send_error(403)
        try:
            size = int(self.headers.get("Content-Length", 0))
            if not 0 < size <= 8000000:
                return self.send_error(413)
            data = json.loads(self.rfile.read(size))
            if self.path == "/consulta":
                with self.server.db.lock() as c:
                    d, _ = self.server.db.read(c)
                reply = query(
                    clean(str(data["q"])[:500]),
                    d,
                    day(time.time()),
                    int(data.get("p", 0)),
                )
                return self.send(json.dumps({"reply": reply}).encode())
            if not isinstance(data, dict) or not isinstance(data.get("tx"), list):
                return self.send_error(400)
        except ValueError:
            return self.send_error(400)
        with self.server.db.lock() as c:
            n = self.headers.get("If-Match", "")
            if not n.isdigit() or not self.server.db.write(c, data, int(n)):
                return self.send_error(409)
        self.send(json.dumps({"rev": int(n) + 1}).encode())

    def log_message(self, *args):
        pass


def start(db):
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    server.db = db
    server.host = "127.0.0.1:" + str(server.server_port)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server
