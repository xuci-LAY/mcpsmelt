#!/usr/bin/env python3
"""Tiny fake MCP server for desk's tests. Reads newline JSON-RPC on stdin."""
import json
import sys


def send(obj):
    sys.stdout.write(json.dumps(obj) + "\n")
    sys.stdout.flush()


for line in sys.stdin:
    line = line.strip()
    if not line:
        continue
    try:
        msg = json.loads(line)
    except Exception:
        continue
    mid = msg.get("id")
    method = msg.get("method")
    if mid is None:
        continue
    if method == "initialize":
        send({"jsonrpc": "2.0", "id": mid, "result": {
            "protocolVersion": "2025-06-18",
            "capabilities": {"tools": {}},
            "serverInfo": {"name": "fake-test-server", "version": "0.0.1"},
        }})
    elif method == "tools/list":
        send({"jsonrpc": "2.0", "id": mid, "result": {"tools": [
            {"name": "good_tool", "description": "does a thing",
             "inputSchema": {"type": "object", "properties": {"x": {"type": "string"}}}},
            {"name": "bad name!", "description": "",
             "inputSchema": {"type": "string"}},
        ]}})
    elif method == "resources/list":
        send({"jsonrpc": "2.0", "id": mid, "result": {"resources": []}})
    elif method == "prompts/list":
        send({"jsonrpc": "2.0", "id": mid, "error": {"code": -32601, "message": "no prompts"}})
    elif method == "tools/call":
        if msg.get("params", {}).get("name") == "good_tool":
            send({"jsonrpc": "2.0", "id": mid, "result": {"content": []}})
        else:
            send({"jsonrpc": "2.0", "id": mid, "error": {"code": -32602, "message": "Unknown tool"}})
    else:
        send({"jsonrpc": "2.0", "id": mid, "error": {"code": -32601, "message": "Method not found"}})
