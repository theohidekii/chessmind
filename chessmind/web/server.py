"""The local web server: static files, a small JSON API and server-sent events.

Security: it only listens on 127.0.0.1, every API call needs a random per-run token (the page gets
it when it is served; other sites cannot read it), and requests whose Host header is not this
server are refused (DNS rebinding).
"""
import json
import mimetypes
import queue
import re
import secrets
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qsl, urlparse

from .. import config, log
from .chessapi import ApiError

L = log.get("web.server")
STATIC = Path(__file__).resolve().parent / "static"
mimetypes.add_type("text/javascript", ".js")
mimetypes.add_type("image/svg+xml", ".svg")


class Request:
    def __init__(self, method, path, query, headers, body, match, app):
        self.method, self.path, self.query, self.headers = method, path, query, headers
        self.body, self.match, self.app = body, match, app

    @property
    def ctx(self):
        return self.app.controller

    def json(self):
        if not self.body:
            return {}
        try:
            data = json.loads(self.body.decode("utf-8"))
        except ValueError:
            raise ApiError(400, "JSON inválido.")
        return data if isinstance(data, dict) else {}


class QuietServer(ThreadingHTTPServer):
    daemon_threads = True

    def handle_error(self, request, client_address):
        if not isinstance(sys.exc_info()[1], (ConnectionError, TimeoutError)):   # a closed tab is not an error
            super().handle_error(request, client_address)


class Router:
    def __init__(self):
        self.routes = []

    def add(self, method, pattern, fn):
        self.routes.append((method, re.compile("^" + pattern + "$"), fn))

    def get(self, pattern):
        return lambda fn: (self.add("GET", pattern, fn), fn)[1]

    def post(self, pattern):
        return lambda fn: (self.add("POST", pattern, fn), fn)[1]

    def find(self, method, path):
        allowed = False
        for m, rx, fn in self.routes:
            match = rx.match(path)
            if match:
                if m == method:
                    return fn, match
                allowed = True
        return (None, "method") if allowed else (None, None)


class WebApp:
    def __init__(self, controller, router, keep_alive=False):
        self.controller, self.router = controller, router
        self.token = secrets.token_urlsafe(24)
        self.keep_alive = keep_alive
        self.server = None
        self.port = None
        self.quit = threading.Event()
        self._had_client = False
        self._zero_since = None

    # ---------- lifecycle ----------
    def start(self, port=0):
        handler = make_handler(self)
        self.server = QuietServer(("127.0.0.1", port), handler)
        self.server.daemon_threads = True
        self.port = self.server.server_address[1]
        threading.Thread(target=self.server.serve_forever, daemon=True, name="http").start()
        if not self.keep_alive:
            threading.Thread(target=self._watch_clients, daemon=True, name="client-watch").start()
        return self.port

    def url(self):
        return f"http://127.0.0.1:{self.port}/"

    def _watch_clients(self):
        """Exit when the window is closed: no browser connected for a few seconds."""
        while not self.quit.is_set():
            time.sleep(1)
            n = self.controller.client_count()
            if n:
                self._had_client, self._zero_since = True, None
            elif self._had_client:
                self._zero_since = self._zero_since or time.time()
                if time.time() - self._zero_since > 8:
                    L.info("nenhum navegador conectado: encerrando")
                    self.quit.set()

    def stop(self):
        if self.server:
            self.server.shutdown()
            self.server.server_close()
        self.controller.close()


def make_handler(app):
    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"
        server_version = "ChessMind"

        def log_message(self, fmt, *args):      # the request log would drown the real one
            pass

        # ----- helpers -----
        def _send(self, status, body, ctype="application/json; charset=utf-8", extra=None):
            self.send_response(status)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            for k, v in (extra or {}).items():
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(body)

        def _json(self, status, obj):
            self._send(status, json.dumps(obj, ensure_ascii=False).encode("utf-8"))

        def _host_ok(self):
            host = (self.headers.get("Host") or "").lower()
            return host in (f"127.0.0.1:{app.port}", f"localhost:{app.port}")

        def _token_ok(self, query):
            return secrets.compare_digest(self.headers.get("X-Token") or query.get("t") or "", app.token)

        # ----- dispatch -----
        def _handle(self, method):
            parsed = urlparse(self.path)
            query = dict(parse_qsl(parsed.query))
            if not self._host_ok():
                return self._json(403, {"error": "Host não permitido."})
            if parsed.path.startswith("/api/"):
                return self._api(method, parsed.path, query)
            if method != "GET":
                return self._json(405, {"error": "Método não permitido."})
            return self._static(parsed.path)

        def _api(self, method, path, query):
            if not self._token_ok(query):
                return self._json(401, {"error": "Token inválido."})
            if path == "/api/events" and method == "GET":
                return self._events()
            fn, match = app.router.find(method, path)
            if fn is None:
                return self._json(405 if match == "method" else 404, {"error": "Rota desconhecida."})
            length = int(self.headers.get("Content-Length") or 0)
            body = self.rfile.read(length) if length else b""
            try:
                result = fn(Request(method, path, query, self.headers, body, match, app))
                self._json(200, result if result is not None else {"ok": True})
            except ApiError as e:
                self._json(e.status, {"error": e.message})
            except Exception as e:
                L.exception("erro na rota %s %s", method, path)
                self._json(500, {"error": f"Erro interno: {type(e).__name__}: {e}"})

        def _static(self, path):
            rel = "index.html" if path in ("/", "") else path.lstrip("/")
            target = (STATIC / rel).resolve()
            try:
                target.relative_to(STATIC.resolve())
            except ValueError:
                return self._json(403, {"error": "Fora da pasta pública."})
            if not target.is_file():
                return self._json(404, {"error": "Arquivo não encontrado."})
            data = target.read_bytes()
            if target.name == "index.html":
                data = data.replace(b"__TOKEN__", app.token.encode())
            ctype = mimetypes.guess_type(target.name)[0] or "application/octet-stream"
            if ctype.startswith("text/") or ctype in ("application/json", "image/svg+xml"):
                ctype += "; charset=utf-8"
            self._send(200, data, ctype)

        def _events(self):
            sub = app.controller.subscribe()
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Connection", "keep-alive")
            self.end_headers()
            try:
                while not app.quit.is_set():
                    try:
                        event, data = sub.get(timeout=10)
                        chunk = f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"
                    except queue.Empty:
                        chunk = ": ping\n\n"
                    self.wfile.write(chunk.encode("utf-8"))
                    self.wfile.flush()
            except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError, OSError):
                pass
            finally:
                app.controller.unsubscribe(sub)
                self.close_connection = True

        def do_GET(self):
            self._handle("GET")

        def do_POST(self):
            self._handle("POST")

    return Handler
