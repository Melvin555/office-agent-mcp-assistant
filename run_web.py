"""Dependency-free web server for the Office Agent MCP Assistant UI."""

from __future__ import annotations

import json
from dataclasses import asdict
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote

from office_agents.agents import OfficeWorkflowOrchestrator


ROOT = Path(__file__).resolve().parent
STATIC_DIR = ROOT / "app" / "static"
SAMPLE_NOTES = ROOT / "data" / "sample_meeting_notes.txt"


class OfficeAssistantHandler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        if self.path == "/":
            self._send_file(STATIC_DIR / "index.html", "text/html")
            return
        if self.path == "/api/sample":
            self._send_json({"notes": SAMPLE_NOTES.read_text(encoding="utf-8")})
            return
        if self.path.startswith("/static/"):
            relative = unquote(self.path.removeprefix("/static/"))
            target = (STATIC_DIR / relative).resolve()
            if STATIC_DIR.resolve() in target.parents:
                self._send_file(target, _content_type(target))
                return
        self.send_error(HTTPStatus.NOT_FOUND)

    def do_POST(self) -> None:
        if self.path != "/api/analyze":
            self.send_error(HTTPStatus.NOT_FOUND)
            return

        length = int(self.headers.get("Content-Length", "0"))
        payload = json.loads(self.rfile.read(length) or b"{}")
        notes = payload.get("notes", "")
        result = OfficeWorkflowOrchestrator().run(notes)
        self._send_json(asdict(result))

    def log_message(self, format: str, *args: object) -> None:
        return

    def _send_json(self, payload: dict) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_file(self, path: Path, content_type: str) -> None:
        if not path.exists() or not path.is_file():
            self.send_error(HTTPStatus.NOT_FOUND)
            return
        body = path.read_bytes()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def _content_type(path: Path) -> str:
    return {
        ".html": "text/html",
        ".css": "text/css",
        ".js": "application/javascript",
        ".json": "application/json",
    }.get(path.suffix, "application/octet-stream")


def main() -> None:
    server = ThreadingHTTPServer(("127.0.0.1", 8000), OfficeAssistantHandler)
    print("Office Agent MCP Assistant running at http://127.0.0.1:8000")
    print("Press Ctrl+C to stop.")
    server.serve_forever()


if __name__ == "__main__":
    main()
