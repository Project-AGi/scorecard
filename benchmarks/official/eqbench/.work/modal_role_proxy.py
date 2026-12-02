#!/usr/bin/env python3
"""Forward EqBench requests to Modal after fixing strict role alternation.

The deployed Ministral chat template rejects histories whose first
non-system message is assistant. EqBench uses that shape when the evaluated
model opens and the persona responds. An empty user turn preserves the
transcript while satisfying the server template.
"""

from __future__ import annotations

import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


UPSTREAM = "https://oppa-ai-org--grace-llm-serve-serve-ministral.us-east.modal.run"
LISTEN = ("127.0.0.1", 8787)


def normalize_messages(messages: list[dict]) -> list[dict]:
    out = list(messages)
    first = 1 if out and out[0].get("role") == "system" else 0
    if len(out) > first and out[first].get("role") == "assistant":
        out.insert(first, {"role": "user", "content": ""})
    return out


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt: str, *args) -> None:
        print(fmt % args, flush=True)

    def _send(self, status: int, body: bytes, content_type: str = "application/json") -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Connection", "close")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        self._forward(b"", method="GET")

    def do_POST(self) -> None:
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length)
        try:
            payload = json.loads(raw) if raw else {}
            if isinstance(payload.get("messages"), list):
                payload["messages"] = normalize_messages(payload["messages"])
            raw = json.dumps(payload).encode()
        except Exception as exc:
            self._send(400, json.dumps({"error": {"message": str(exc)}}).encode())
            return
        self._forward(raw, method="POST")

    def _forward(self, body: bytes, method: str) -> None:
        target = UPSTREAM + self.path
        headers = {"Content-Type": self.headers.get("Content-Type", "application/json")}
        key = os.environ.get("AIVA_LLM_API_KEY", "")
        if key:
            headers["Authorization"] = f"Bearer {key}"
        req = Request(target, data=body if method == "POST" else None, headers=headers, method=method)
        try:
            with urlopen(req, timeout=360) as response:
                self._send(response.status, response.read(), response.headers.get_content_type())
        except HTTPError as exc:
            self._send(exc.code, exc.read())
        except (URLError, TimeoutError) as exc:
            self._send(502, json.dumps({"error": {"message": str(exc)}}).encode())


if __name__ == "__main__":
    print(f"EqBench Modal role proxy listening on http://{LISTEN[0]}:{LISTEN[1]}", flush=True)
    ThreadingHTTPServer(LISTEN, Handler).serve_forever()
