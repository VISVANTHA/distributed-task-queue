"""HTTP server that serves the HTML dashboard and version metadata."""

from __future__ import annotations

import json
import mimetypes
import os
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Optional
from urllib.parse import urlparse
from urllib.request import Request, urlopen

STATIC_DIR = Path(__file__).resolve().parent / "static"
ROOT = Path(__file__).resolve().parents[3]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

try:
    from scripts.version_utils import get_expected_versions
except Exception:  # pragma: no cover
    def get_expected_versions():  # type: ignore
        with open(ROOT / "version_config.json", encoding="utf-8") as fh:
            cfg = json.load(fh)
        return {
            "branch": cfg.get("branch", "unknown"),
            "fe": str(cfg["frontend_python"]),
            "be": str(cfg["backend_python"]),
        }


def backend_base() -> str:
    return os.environ.get("DTQ_BACKEND_URL", "http://127.0.0.1:18000").rstrip("/")


class DashboardHandler(BaseHTTPRequestHandler):
    server_version = "DTQFrontend/1.0"

    def log_message(self, format: str, *args) -> None:  # noqa: A003
        sys.stdout.write("%s - %s\n" % (self.address_string(), format % args))

    def _send(self, code: int, body: bytes, content_type: str = "text/plain") -> None:
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, code: int, payload) -> None:
        data = json.dumps(payload).encode("utf-8")
        self._send(code, data, "application/json")

    def do_OPTIONS(self) -> None:  # noqa: N802
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_GET(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        path = parsed.path

        if path in {"/", "/index.html"}:
            return self._serve_file(STATIC_DIR / "index.html")
        if path == "/api/version":
            versions = get_expected_versions()
            return self._json(
                200,
                {
                    "branch": versions["branch"],
                    "frontend_python": versions["fe"],
                    "backend_python": versions["be"],
                    "backend_url": backend_base(),
                },
            )
        if path.startswith("/api/proxy/"):
            return self._proxy("GET", path[len("/api/proxy") :], None)

        rel = path.lstrip("/")
        target = (STATIC_DIR / rel).resolve()
        if str(target).startswith(str(STATIC_DIR.resolve())) and target.exists() and target.is_file():
            return self._serve_file(target)

        self._send(404, b"Not found")

    def do_POST(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        path = parsed.path
        length = int(self.headers.get("Content-Length", "0"))
        body = self.rfile.read(length) if length else b""
        if path.startswith("/api/proxy/"):
            return self._proxy("POST", path[len("/api/proxy") :], body)
        self._send(404, b"Not found")

    def _serve_file(self, path: Path) -> None:
        content = path.read_bytes()
        content_type = mimetypes.guess_type(str(path))[0] or "application/octet-stream"
        self._send(200, content, content_type)

    def _proxy(self, method: str, path: str, body: Optional[bytes]) -> None:
        url = f"{backend_base()}{path}"
        try:
            req = Request(url, data=body, method=method)
            if body is not None:
                req.add_header("Content-Type", "application/json")
            with urlopen(req, timeout=5) as resp:  # noqa: S310 - local backend only
                data = resp.read()
                content_type = resp.headers.get("Content-Type", "application/json")
                self._send(resp.status, data, content_type)
        except Exception as exc:  # noqa: BLE001
            self._json(502, {"detail": "Backend unavailable", "error": str(exc)})


def create_server(host: str = "127.0.0.1", port: int = 8080) -> ThreadingHTTPServer:
    return ThreadingHTTPServer((host, port), DashboardHandler)


def main() -> None:
    host = os.environ.get("DTQ_FRONTEND_HOST", "127.0.0.1")
    port = int(os.environ.get("DTQ_FRONTEND_PORT", "18080"))
    server = create_server(host, port)
    print(f"Frontend dashboard listening on http://{host}:{port}/")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
