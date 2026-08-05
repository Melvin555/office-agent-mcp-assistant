"""Small client for the local MCP-style office tool server."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
SERVER_PATH = ROOT / "mcp_server" / "office_mcp_server.py"


class OfficeMCPClient:
    """Talks to the office MCP server with JSON-RPC messages."""

    def __init__(self) -> None:
        self._next_id = 1
        self._process = subprocess.Popen(
            [sys.executable, str(SERVER_PATH)],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )

    def call_tool(self, method: str, **params: Any) -> Any:
        if self._process.stdin is None or self._process.stdout is None:
            raise RuntimeError("MCP process is not available")

        request = {
            "jsonrpc": "2.0",
            "id": self._next_id,
            "method": method,
            "params": params,
        }
        self._next_id += 1

        self._process.stdin.write(json.dumps(request) + "\n")
        self._process.stdin.flush()

        response_line = self._process.stdout.readline()
        if not response_line:
            raise RuntimeError("MCP server did not return a response")

        response = json.loads(response_line)
        if "error" in response:
            raise RuntimeError(response["error"]["message"])
        return response["result"]

    def close(self) -> None:
        self._process.terminate()
        try:
            self._process.wait(timeout=2)
        except subprocess.TimeoutExpired:
            self._process.kill()

    def __enter__(self) -> "OfficeMCPClient":
        return self

    def __exit__(self, *_: object) -> None:
        self.close()
