"""Standalone stateful HTTP mock for UI and external callers."""

from __future__ import annotations

import argparse
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from framework.settings import PROJECT_ROOT, DiarySettings
from mocks.engine import build_default_engine


class DiaryMockServer(ThreadingHTTPServer):
    def __init__(self, address: tuple[str, int]) -> None:
        super().__init__(address, DiaryMockRequestHandler)
        self.engine = build_default_engine(PROJECT_ROOT)


class DiaryMockRequestHandler(BaseHTTPRequestHandler):
    server: DiaryMockServer

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path in {"/", "/index.html"}:
            self._serve_file(PROJECT_ROOT.parent / "web" / "index.html", "text/html; charset=utf-8")
            return
        if parsed.path == "/openapi.json":
            self._serve_file(PROJECT_ROOT.parent / "web" / "openapi.json", "application/json; charset=utf-8")
            return
        self._handle_api("GET", parsed)

    def do_POST(self) -> None:
        self._handle_api("POST", urlparse(self.path))

    def do_PUT(self) -> None:
        self._handle_api("PUT", urlparse(self.path))

    def do_DELETE(self) -> None:
        self._handle_api("DELETE", urlparse(self.path))

    def log_message(self, format: str, *args: object) -> None:
        print(f"[mock] {self.address_string()} {format % args}")

    def _handle_api(self, method: str, parsed: object) -> None:
        url = parsed
        payload = None
        content_length = int(self.headers.get("Content-Length", "0"))
        if content_length:
            raw = self.rfile.read(content_length)
            try:
                payload = json.loads(raw)
            except ValueError:
                payload = raw.decode("utf-8", errors="replace")
        query = {key: values[-1] for key, values in parse_qs(url.query).items()}
        response = self.server.engine.handle(method, url.path, query, payload)
        body = json.dumps(response.payload, ensure_ascii=False).encode("utf-8")
        self.send_response(response.status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _serve_file(self, path: Path, content_type: str) -> None:
        body = path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def main() -> None:
    settings = DiarySettings.load()
    parser = argparse.ArgumentParser(description="MotoTest diary mock server")
    parser.add_argument("--host", default=settings.mock.host)
    parser.add_argument("--port", type=int, default=settings.mock.port)
    args = parser.parse_args()
    server = DiaryMockServer((args.host, args.port))
    print(f"日记 Mock 服务：http://{args.host}:{args.port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()

