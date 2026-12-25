"""Minimal stdio JSON-RPC transport for the published sic-escrow-mcp server.

No third-party dependencies. The server is launched as
``npx -y sic-escrow-mcp``; private keys are passed only via the child
process environment (SIC_PRIVATE_KEY) and are never printed or logged here.
"""
from __future__ import annotations

import json
import os
import subprocess
from typing import Any, Callable, Mapping, Optional


class SicSafetyError(RuntimeError):
    """Raised when a call would violate the local safety policy."""


# A transport is any callable (tool_name, arguments) -> result dict.
Transport = Callable[[str, Mapping[str, Any]], Any]


class StdioMcpTransport:
    """Speak MCP (JSON-RPC 2.0 over stdio, newline-delimited) to sic-escrow-mcp."""

    def __init__(self, command: Optional[list[str]] = None,
                 env: Optional[Mapping[str, str]] = None) -> None:
        self.command = command or ["npx", "-y", "sic-escrow-mcp"]
        child_env = dict(os.environ)
        if env:
            child_env.update(env)
        self._proc = subprocess.Popen(
            self.command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL, text=True, env=child_env)
        self._id = 0
        self._request("initialize", {
            "protocolVersion": "2024-11-05",
            "capabilities": {},
            "clientInfo": {"name": "sic-crewai", "version": "0.1.0"},
        })
        self._notify("notifications/initialized", {})

    def _send(self, payload: dict) -> None:
        assert self._proc.stdin is not None
        self._proc.stdin.write(json.dumps(payload) + "\n")
        self._proc.stdin.flush()

    def _notify(self, method: str, params: dict) -> None:
        self._send({"jsonrpc": "2.0", "method": method, "params": params})

    def _request(self, method: str, params: dict) -> Any:
        self._id += 1
        req_id = self._id
        self._send({"jsonrpc": "2.0", "id": req_id, "method": method, "params": params})
        assert self._proc.stdout is not None
        for line in self._proc.stdout:
            line = line.strip()
            if not line:
                continue
            msg = json.loads(line)
            if msg.get("id") != req_id:
                continue  # server notification; ignore
            if "error" in msg:
                raise SicSafetyError(f"MCP error from {method}: {msg['error']}")
            return msg.get("result")
        raise SicSafetyError("sic-escrow-mcp closed stdout unexpectedly")

    def __call__(self, tool: str, arguments: Mapping[str, Any]) -> Any:
        return self._request("tools/call", {"name": tool, "arguments": dict(arguments)})

    def close(self) -> None:
        if self._proc.poll() is None:
            self._proc.terminate()

    def __enter__(self) -> "StdioMcpTransport":
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()
