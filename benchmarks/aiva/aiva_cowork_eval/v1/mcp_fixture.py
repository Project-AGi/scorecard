#!/usr/bin/env python3
"""Minimal MCP fixture server for the co-work eval (scenario 5).

Implements the exact contract the prompt defines: an MCP server at
http://localhost:13521/mcp exposing a tool `lookup_inventory` that takes
a `product` argument and returns the stock count. It returns 42 for
Widget A.

For the human reviewer only — the runner does NOT execute model code
and does NOT require this server to be running. To verify a model's
section-5 client code live:

  python mcp_fixture.py
  # then run the model's client code against http://localhost:13521/mcp

The server speaks plain JSON-RPC over HTTP POST (a minimal stand-in for
the MCP protocol, enough to verify the client's endpoint, tool name,
and argument handling). It serves one tool:

  {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
   "params": {"name": "lookup_inventory",
              "arguments": {"product": "Widget A"}}}

Response:

  {"jsonrpc": "2.0", "id": 1,
   "result": {"content": [{"type": "text", "text": "42"}]}}

Any other product returns 0. Any other method returns a JSON-RPC error.
"""
from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HOST = "127.0.0.1"
PORT = 13521
PATH = "/mcp"

STOCK = {"Widget A": 42, "Widget B": 17}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def _send(self, payload: dict, status: int = 200):
        body = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        if self.path != PATH:
            self._send({"error": f"unknown path {self.path}"}, status=404)
            return
        try:
            length = int(self.headers.get("Content-Length") or 0)
            req = json.loads(self.rfile.read(length) or b"{}")
        except Exception as e:
            self._send({"jsonrpc": "2.0", "id": None,
                        "error": {"code": -32700, "message": f"parse error: {e}"}})
            return
        req_id = req.get("id")
        if req.get("method") == "tools/call":
            params = req.get("params") or {}
            name = params.get("name")
            args = params.get("arguments") or {}
            if name == "lookup_inventory":
                count = STOCK.get(args.get("product"), 0)
                self._send({"jsonrpc": "2.0", "id": req_id,
                            "result": {"content": [{"type": "text",
                                                    "text": str(count)}]}})
                return
            self._send({"jsonrpc": "2.0", "id": req_id,
                        "error": {"code": -32602, "message": f"unknown tool {name}"}})
            return
        if req.get("method") == "tools/list":
            self._send({"jsonrpc": "2.0", "id": req_id,
                        "result": {"tools": [{"name": "lookup_inventory",
                                              "description": "Return the stock count for a product.",
                                              "inputSchema": {"type": "object",
                                                              "properties": {"product": {"type": "string"}},
                                                              "required": ["product"]}}]}})
            return
        self._send({"jsonrpc": "2.0", "id": req_id,
                    "error": {"code": -32601, "message": f"unknown method {req.get('method')}"}})


if __name__ == "__main__":
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    print(f"MCP fixture serving {PATH} on http://{HOST}:{PORT}{PATH} "
          f"(lookup_inventory: Widget A -> 42, Widget B -> 17)")
    server.serve_forever()
