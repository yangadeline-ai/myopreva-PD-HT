"""Local HTTP service for the UI (127.0.0.1 only).

Every /api request must carry the per-launch ``X-App-Token`` header, which is
written into the page the app window loads. Other web pages open in a browser
on the same PC cannot read that token, so they cannot drive the cutter.
"""

from __future__ import annotations

import json
import mimetypes
import os
import re
import secrets
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Callable, Dict, Optional, Tuple
from urllib.parse import parse_qs, urlparse

from .paths import resource_dir
from .service import AppService, ServiceError

MAX_BODY = 8 * 1024 * 1024
STATIC = os.path.join(resource_dir(), "static")


class AppServer:
    def __init__(self, service: AppService, host: str = "127.0.0.1", port: int = 0, token: Optional[str] = None):
        self.service = service
        self.token = token or secrets.token_urlsafe(24)
        self.dialogs: Dict[str, Callable] = {}  # filled by the desktop shell (folder picker etc.)
        self.httpd = ThreadingHTTPServer((host, port), _make_handler(self))
        self.httpd.daemon_threads = True
        self.host, self.port = self.httpd.server_address[:2]
        self._thread: Optional[threading.Thread] = None

    @property
    def url(self) -> str:
        return f"http://{self.host}:{self.port}/"

    def start(self) -> None:
        self._thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self.httpd.shutdown()
        self.httpd.server_close()


def _routes(app: AppServer):
    s = app.service
    R = []

    def route(method: str, pattern: str):
        def deco(fn):
            R.append((method, re.compile("^" + pattern + "$"), fn))
            return fn
        return deco

    @route("GET", "/api/state")
    def _(q, b, m, h):
        return s.state()

    @route("GET", "/api/frames")
    def _(q, b, m, h):
        return {"frames": s.frames(q.get("q", "")), "shapes": s.state()["shapes"]}

    @route("GET", "/api/shape-thumb")
    def _(q, b, m, h):
        return {"thumb": s.shape_thumb(q.get("shape", "oval"), float(q.get("eye", 50)), float(q.get("bridge", 18)))}

    @route("POST", "/api/frame-thumb")
    def _(q, b, m, h):
        return s.frame_thumb(b.get("source") or {})

    @route("POST", "/api/preview")
    def _(q, b, m, h):
        return s.preview(b)

    @route("POST", "/api/cut")
    def _(q, b, m, h):
        return s.cut(b.get("job") or {}, b.get("mode", "cut"))

    @route("GET", "/api/cut/status")
    def _(q, b, m, h):
        return s.cut_status()

    @route("POST", "/api/cut/cancel")
    def _(q, b, m, h):
        return s.cancel()

    @route("GET", "/api/usb")
    def _(q, b, m, h):
        return {"drives": s.usb_drives()}

    @route("POST", "/api/usb/export")
    def _(q, b, m, h):
        return s.usb_export(b.get("job") or {}, b.get("drive", ""))

    @route("GET", "/api/history")
    def _(q, b, m, h):
        return {"jobs": s.history_list(q.get("q", ""))}

    @route("GET", r"/api/history/(\d+)")
    def _(q, b, m, h):
        return s.history_get(int(m.group(1)))

    @route("POST", r"/api/history/(\d+)/delete")
    def _(q, b, m, h):
        s.history_delete(int(m.group(1)))
        return {"ok": True}

    @route("GET", "/api/ports")
    def _(q, b, m, h):
        return {"ports": s.ports()}

    @route("POST", "/api/settings")
    def _(q, b, m, h):
        return s.update_settings(b)

    @route("POST", "/api/serial/test")
    def _(q, b, m, h):
        return s.test_serial()

    @route("GET", "/api/watch/events")
    def _(q, b, m, h):
        return {"events": s.watch_events(int(q.get("since", 0)))}

    @route("GET", r"/api/watch/file/(\d+)")
    def _(q, b, m, h):
        return s.watch_load(int(m.group(1)))

    @route("POST", "/api/dialog/folder")
    def _(q, b, m, h):
        fn = app.dialogs.get("folder")
        if not fn:
            raise ServiceError("no_dialog", "Type the folder path instead")
        return {"path": fn() or ""}

    @route("POST", "/api/engineer/unlock")
    def _(q, b, m, h):
        return {"token": s.unlock(str(b.get("pin", "")))}

    def eng(fn):
        def wrapped(q, b, m, h):
            s.check_engineer(h.get("X-Engineer-Token", ""))
            return fn(q, b, m, h)
        return wrapped

    route("GET", "/api/engineer")(eng(lambda q, b, m, h: s.engineer_get()))
    route("POST", "/api/engineer/config")(eng(lambda q, b, m, h: s.engineer_update(b)))
    route("POST", "/api/engineer/profile/delete")(eng(lambda q, b, m, h: s.delete_profile(str(b.get("key", "")))))
    route("GET", "/api/engineer/probe")(eng(lambda q, b, m, h: {"sequence": s.probe_sequence()}))
    route("POST", "/api/engineer/probe")(eng(lambda q, b, m, h: s.probe(b.get("baudrate", 9600), b.get("flow_control", "none"))))
    route("POST", "/api/engineer/pin")(eng(lambda q, b, m, h: (s.set_pin(str(b.get("pin", ""))), {"ok": True})[1]))
    route("GET", "/api/engineer/export")(eng(lambda q, b, m, h: s.export_config()))
    route("POST", "/api/engineer/import")(eng(lambda q, b, m, h: s.import_config(b.get("data") or {})))
    route("POST", "/api/engineer/pattern")(eng(lambda q, b, m, h: s.pattern(b.get("mode", "dry_run"), b.get("drive", ""))))
    route("GET", "/api/engineer/pattern.plt")(eng(lambda q, b, m, h: {"plt": s.pattern_plt()}))
    route("POST", "/api/plt")(eng(lambda q, b, m, h: {"plt": s.plt_text(b.get("job") or {}, bool(b.get("dry_run")))}))
    return R


def _make_handler(app: AppServer):
    routes = _routes(app)

    class Handler(BaseHTTPRequestHandler):
        server_version = "MyoPREVA"

        def log_message(self, fmt: str, *args: Any) -> None:  # keep the console quiet
            pass

        def _send(self, code: int, body: bytes, ctype: str) -> None:
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(body)

        def _json(self, code: int, data: Any) -> None:
            self._send(code, json.dumps(data, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")

        def _host_ok(self) -> bool:
            host = (self.headers.get("Host") or "").split(":")[0]
            return host in ("127.0.0.1", "localhost")

        def _static(self, path: str) -> None:
            if path in ("/", "/index.html"):
                path = "/index.html"
            rel = os.path.normpath(path.lstrip("/")).replace("\\", "/")
            if rel.startswith("..") or rel.startswith("/"):
                self._send(404, b"not found", "text/plain")
                return
            full = os.path.join(STATIC, rel)
            if not os.path.isfile(full):
                self._send(404, b"not found", "text/plain")
                return
            with open(full, "rb") as f:
                body = f.read()
            ctype = mimetypes.guess_type(full)[0] or "application/octet-stream"
            if rel == "index.html":
                body = body.replace(b"__APP_TOKEN__", app.token.encode())
                ctype = "text/html; charset=utf-8"
            elif ctype.startswith("text/") or ctype.endswith("javascript"):
                ctype += "; charset=utf-8"
            self._send(200, body, ctype)

        def _dispatch(self, method: str) -> None:
            if not self._host_ok():
                self._send(403, b"forbidden", "text/plain")
                return
            url = urlparse(self.path)
            if not url.path.startswith("/api/"):
                if method == "GET":
                    self._static(url.path)
                else:
                    self._send(404, b"not found", "text/plain")
                return
            if not secrets.compare_digest(self.headers.get("X-App-Token", ""), app.token):
                self._json(403, {"error": "forbidden", "code": "token"})
                return
            body: Dict[str, Any] = {}
            if method == "POST":
                length = int(self.headers.get("Content-Length") or 0)
                if length > MAX_BODY:
                    self._json(413, {"error": "Request too large", "code": "too_large"})
                    return
                raw = self.rfile.read(length) if length else b""
                try:
                    body = json.loads(raw or b"{}")
                except ValueError:
                    self._json(400, {"error": "Bad JSON", "code": "bad_json"})
                    return
                if not isinstance(body, dict):
                    self._json(400, {"error": "Bad JSON", "code": "bad_json"})
                    return
            query = {k: v[0] for k, v in parse_qs(url.query).items()}
            for m_, rx, fn in routes:
                if m_ != method:
                    continue
                mt = rx.match(url.path)
                if mt:
                    try:
                        self._json(200, fn(query, body, mt, self.headers))
                    except ServiceError as exc:
                        self._json(exc.status, {"error": str(exc), "code": exc.code, **exc.extra})
                    except (ValueError, TypeError, KeyError) as exc:
                        self._json(400, {"error": str(exc), "code": "bad_request"})
                    except Exception as exc:  # pragma: no cover
                        self._json(500, {"error": str(exc), "code": "internal"})
                    return
            self._json(404, {"error": "not found", "code": "not_found"})

        def do_GET(self) -> None:  # noqa: N802
            self._dispatch("GET")

        def do_POST(self) -> None:  # noqa: N802
            self._dispatch("POST")

    return Handler
