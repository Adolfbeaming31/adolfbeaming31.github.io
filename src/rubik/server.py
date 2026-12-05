"""A small HTTP server for the web app — standard library only.

The server is deliberately *thin*: it maps URLs to the pure functions in
:mod:`rubik.api`, turns :class:`rubik.api.ApiError` into HTTP 400, and serves a fixed
whitelist of static files. No business logic lives here.

Security notes for a toy server that may be reachable from other devices:

* bind to 127.0.0.1 by default; expose it deliberately (e.g. ``tailscale serve``);
* static files come from a whitelist, so ``/static/../../etc/passwd`` cannot work;
* request bodies are size-limited and must be JSON objects;
* errors are reported without stack traces.
"""

from __future__ import annotations

import json
import sys
import threading
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib import resources
from typing import Callable
from urllib.parse import parse_qs, urlparse

from . import api

MAX_BODY = 16 * 1024

#: URL name -> (package, file name, content type)
STATIC: dict[str, tuple[str, str, str]] = {
    "cube_model.js": ("rubik.web", "cube_model.js", "text/javascript; charset=utf-8"),
    "renderer3d.js": ("rubik.web", "renderer3d.js", "text/javascript; charset=utf-8"),
    "app.js": ("rubik.web.app", "app.js", "text/javascript; charset=utf-8"),
    "app_logic.js": ("rubik.web.app", "app_logic.js", "text/javascript; charset=utf-8"),
    "app.css": ("rubik.web.app", "app.css", "text/css; charset=utf-8"),
}

GET_ROUTES: dict[str, Callable[[dict], dict]] = {
    "/api/model": lambda q: api.model(),
    "/api/algorithms": lambda q: api.algorithms(),
    "/api/scramble": lambda q: api.scramble({"length": int(q.get("length", "25"))}),
    "/api/health": lambda q: {"ok": True},
}

POST_ROUTES: dict[str, Callable[[dict], dict]] = {
    "/api/state": api.state,
    "/api/solve": api.solve,
    "/api/hint": api.hint,
}

# Solving is CPU-bound and pure Python; serialise heavy requests so that two phones
# pressing "solve" at once do not both slow to a crawl.
_heavy = threading.Lock()


class Handler(BaseHTTPRequestHandler):
    server_version = "rubik-tutor"

    # -- helpers -----------------------------------------------------------------------
    def _send(self, status: int, body: bytes, content_type: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-cache")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, status: int, data: dict) -> None:
        self._send(status, json.dumps(data, ensure_ascii=False).encode(), "application/json; charset=utf-8")

    def _error(self, status: int, message: str) -> None:
        self._json(status, {"error": message})

    # -- GET -------------------------------------------------------------------------------
    def do_GET(self) -> None:  # noqa: N802 (name fixed by BaseHTTPRequestHandler)
        url = urlparse(self.path)
        if url.path in ("/", "/index.html"):
            html = resources.files("rubik.web.app").joinpath("index.html").read_bytes()
            return self._send(200, html, "text/html; charset=utf-8")
        if url.path.startswith("/static/"):
            entry = STATIC.get(url.path[len("/static/"):])
            if entry is None:
                return self._error(404, "không tìm thấy")
            package, name, ctype = entry
            return self._send(200, resources.files(package).joinpath(name).read_bytes(), ctype)
        route = GET_ROUTES.get(url.path)
        if route is None:
            return self._error(404, "không tìm thấy")
        query = {k: v[-1] for k, v in parse_qs(url.query).items()}
        self._run(lambda: route(query))

    # -- POST ------------------------------------------------------------------------------
    def do_POST(self) -> None:  # noqa: N802
        route = POST_ROUTES.get(urlparse(self.path).path)
        if route is None:
            return self._error(404, "không tìm thấy")
        length = int(self.headers.get("Content-Length") or 0)
        if length > MAX_BODY:
            return self._error(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, "yêu cầu quá lớn")
        try:
            payload = json.loads(self.rfile.read(length) or b"{}")
        except json.JSONDecodeError:
            return self._error(400, "JSON không hợp lệ")
        if not isinstance(payload, dict):
            return self._error(400, "cần một đối tượng JSON")

        def call() -> dict:
            with _heavy:
                return route(payload)

        self._run(call)

    def _run(self, fn: Callable[[], dict]) -> None:
        try:
            self._json(200, fn())
        except (api.ApiError, ValueError) as error:
            self._error(400, str(error))
        except Exception as error:  # never leak a stack trace to the client
            print(f"internal error: {error!r}", file=sys.stderr)
            self._error(500, "lỗi máy chủ")

    def log_message(self, fmt: str, *args) -> None:  # one short line per request
        sys.stderr.write(f"{self.address_string()} {fmt % args}\n")


def warm_up() -> None:
    """Load (or build, the first time) every lookup table before accepting requests."""
    from .cfop.cross import cross_db
    from .cfop.f2l import pair_db
    from .cfop.stages import SLOTS
    from .tables import move_table, phase2_tables, pruning_table, slice_move_table

    for name in ("twist", "flip", "slice_sorted", "u_edges", "d_edges", "corners", "ud_edges"):
        move_table(name)
    slice_move_table()
    phase2_tables()
    for name in ("phase1_twist", "phase1_flip", "phase2_corners", "phase2_edges", "corners"):
        pruning_table(name)
    cross_db()
    for slot in SLOTS:
        pair_db(slot)


def make_server(host: str = "127.0.0.1", port: int = 8447) -> ThreadingHTTPServer:
    server = ThreadingHTTPServer((host, port), Handler)
    server.daemon_threads = True
    return server


def serve(host: str = "127.0.0.1", port: int = 8447, warm: bool = True) -> None:
    if warm:
        print("Đang chuẩn bị bảng tra (lần đầu có thể mất ~40 giây)...", flush=True)
        warm_up()
    server = make_server(host, port)
    print(f"Gia sư Rubik đang chạy tại http://{host}:{server.server_port}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
