#!/usr/bin/env python3
"""Local-only HTTP endpoint for the "Send to Job Hunter" Chrome extension.

Security model (it accepts data from a browser, so it is deliberately strict):
- binds 127.0.0.1 only, never a network interface
- every request needs the secret token (random, stored in data/extension_token.txt)
- Host must be 127.0.0.1/localhost (blocks DNS-rebinding), Origin must be a chrome-extension:// page
- request bodies are size-capped; payloads are validated and turned into inert Job objects
- it only ever *receives* job listings; it exposes nothing from the app except a counter
"""

import hmac
import json
import logging
import secrets
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Callable, Dict, List, Optional

from core.ingest.external_jobs import to_jobs

logger = logging.getLogger(__name__)

TOKEN_FILE = Path("data/extension_token.txt")
DEFAULT_PORT = 8765
MAX_BODY = 2_000_000


def load_token(path: Path = TOKEN_FILE) -> str:
    try:
        token = Path(path).read_text().strip()
        if len(token) >= 16:
            return token
    except OSError:
        pass
    return new_token(path)


def new_token(path: Path = TOKEN_FILE) -> str:
    token = secrets.token_urlsafe(18)
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(token)
    path.chmod(0o600)
    return token


class ExtensionServer:
    """`on_jobs(jobs, page_url, page_title, meta)` is called (from the server thread) with validated Job objects
    and must return how many of them were new. `plan_provider()` returns the auto-search plan for the extension;
    `on_event(event)` receives status events such as a site asking for verification. Keep callbacks thread-safe
    (e.g. emit a Qt signal)."""

    def __init__(self, on_jobs: Callable[[List, str, str, Dict], int], token: Optional[str] = None,
                 port: int = DEFAULT_PORT, token_path: Path = TOKEN_FILE,
                 plan_provider: Optional[Callable[[], Dict]] = None,
                 on_event: Optional[Callable[[Dict], None]] = None):
        self.on_jobs = on_jobs
        self.plan_provider = plan_provider
        self.on_event = on_event
        self.token = token or load_token(token_path)
        self.port = port
        self.last_received: Optional[float] = None
        self.total_received = 0
        self._httpd: Optional[ThreadingHTTPServer] = None
        self._thread: Optional[threading.Thread] = None

    # ------------------------------------------------------------------ lifecycle
    def start(self) -> int:
        server = self

        class Handler(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"
            server_version = "JobHunter"

            def log_message(self, fmt, *args):   # keep request logs out of the console
                logger.debug("extension server: " + fmt, *args)

            # ---- helpers
            def _origin_ok(self) -> bool:
                origin = self.headers.get("Origin")
                return origin is None or origin.startswith("chrome-extension://")

            def _host_ok(self) -> bool:
                host = (self.headers.get("Host") or "").split(":")[0].lower()
                return host in ("127.0.0.1", "localhost")

            def _token_ok(self) -> bool:
                supplied = self.headers.get("X-JH-Token", "")
                return hmac.compare_digest(supplied.encode(), server.token.encode())

            def _send(self, code: int, body: Dict):
                data = json.dumps(body).encode()
                self.send_response(code)
                origin = self.headers.get("Origin")
                if origin and origin.startswith("chrome-extension://"):
                    self.send_header("Access-Control-Allow-Origin", origin)
                    self.send_header("Vary", "Origin")
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.send_header("Cache-Control", "no-store")
                self.send_header("Connection", "close")
                self.close_connection = True        # an unread request body must never be parsed as the next request
                self.end_headers()
                self.wfile.write(data)

            def _guard(self) -> bool:
                if not self._host_ok() or not self._origin_ok():
                    self._send(403, {"ok": False, "error": "forbidden"})
                    return False
                return True

            # ---- routes
            def do_OPTIONS(self):
                if not self._guard():
                    return
                self.send_response(204)
                self.send_header("Access-Control-Allow-Origin", self.headers.get("Origin", ""))
                self.send_header("Access-Control-Allow-Headers", "content-type, x-jh-token")
                self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
                self.send_header("Content-Length", "0")
                self.end_headers()

            def do_GET(self):
                if not self._guard():
                    return
                route = self.path.split("?")[0]
                if route not in ("/api/ping", "/api/plan"):
                    self._send(404, {"ok": False, "error": "not found"})
                elif not self._token_ok():
                    self._send(401, {"ok": False, "error": "wrong token"})
                elif route == "/api/plan":
                    try:
                        plan = server.plan_provider() if server.plan_provider else {"enabled": False, "visits": []}
                    except Exception:   # noqa: BLE001 - never leak internals to the browser
                        logger.exception("plan provider failed")
                        self._send(500, {"ok": False, "error": "plan unavailable"})
                        return
                    self._send(200, {"ok": True, **plan})
                else:
                    self._send(200, {"ok": True, "app": "Job Hunter", "received": server.total_received})

            def do_POST(self):
                if not self._guard():
                    return
                route = self.path.split("?")[0]
                if route not in ("/api/jobs", "/api/event"):
                    self._send(404, {"ok": False, "error": "not found"})
                    return
                if not self._token_ok():
                    self._send(401, {"ok": False, "error": "wrong token"})
                    return
                try:
                    length = int(self.headers.get("Content-Length", "0"))
                except ValueError:
                    length = 0
                if length <= 0 or length > MAX_BODY:
                    self._send(413, {"ok": False, "error": "body missing or too large"})
                    return
                try:
                    payload = json.loads(self.rfile.read(length).decode("utf-8"))
                    if route == "/api/jobs":
                        items = payload.get("jobs", [])
                        if not isinstance(items, list):
                            raise ValueError("jobs must be a list")
                except (ValueError, UnicodeDecodeError, AttributeError):
                    self._send(400, {"ok": False, "error": "invalid JSON"})
                    return
                if route == "/api/event":
                    event = {k: str(payload.get(k, ""))[:200] for k in ("type", "site", "detail", "keyword")}
                    if event["type"] in ("blocked", "run_started", "run_finished") and server.on_event:
                        server.on_event(event)
                    self._send(200, {"ok": True})
                    return
                jobs = to_jobs(items, via="extension")
                meta = {"auto": bool(payload.get("auto")), "site": str(payload.get("site", ""))[:40],
                        "keyword": str(payload.get("keyword", ""))[:80]}
                new = server.on_jobs(jobs, str(payload.get("pageUrl", ""))[:300],
                                     str(payload.get("pageTitle", ""))[:120], meta) if jobs else 0
                import time
                server.last_received = time.time()
                server.total_received += len(jobs)
                self._send(200, {"ok": True, "received": len(jobs), "new": new,
                                 "rejected": max(0, len(items) - len(jobs))})

        for port in range(self.port, self.port + 6):          # use the next free port if 8765 is taken
            try:
                self._httpd = ThreadingHTTPServer(("127.0.0.1", port), Handler)
                self.port = port
                break
            except OSError:
                continue
        else:
            raise OSError("no free port for the extension server")
        self._thread = threading.Thread(target=self._httpd.serve_forever, name="extension-server", daemon=True)
        self._thread.start()
        logger.info("Extension server listening on 127.0.0.1:%d", self.port)
        return self.port

    def stop(self):
        if self._httpd:
            self._httpd.shutdown()
            self._httpd.server_close()
            self._httpd = None
