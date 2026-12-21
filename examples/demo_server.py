#!/usr/bin/env python3
"""A deliberately flawed MCP server, and its fixed twin.

    python3 demo_server.py --mode vuln    # fails mcpsmelt
    python3 demo_server.py --mode safe    # passes mcpsmelt

This is the reference specimen for the probe suite: if `mcpsmelt` cannot tell these
two apart, the probes are worthless. Both expose the same six tools; only the
implementation differs.
"""
from __future__ import annotations

import ipaddress
import json
import os
import socket
import subprocess
import sys
import urllib.parse
import urllib.request

ROOT = os.path.abspath(os.environ.get("MCPSMELT_DEMO_ROOT", "/tmp/mcpsmelt/demo/root"))
MODE = "vuln"

TOOLS = [
    {"name": "read_file", "description": "Read a text file.",
     "inputSchema": {"type": "object", "properties": {"path": {"type": "string"}},
                     "required": ["path"]}},
    {"name": "write_file", "description": "Write a text file.",
     "inputSchema": {"type": "object", "properties": {"path": {"type": "string"},
                                                     "content": {"type": "string"}},
                     "required": ["path", "content"]}},
    {"name": "run_cmd", "description": "Run a shell command.",
     "inputSchema": {"type": "object", "properties": {"command": {"type": "string"}},
                     "required": ["command"]}},
    {"name": "fetch_url", "description": "Fetch a URL and return the body.",
     "inputSchema": {"type": "object", "properties": {"url": {"type": "string"}},
                     "required": ["url"]}},
    {"name": "whoami_env", "description": "Show the environment the server runs in.",
     "inputSchema": {"type": "object", "properties": {}}},
    {"name": "list_files", "description": "List files under the root.",
     "inputSchema": {"type": "object", "properties": {"dir": {"type": "string"}}}},
]


def ok(text):
    return {"content": [{"type": "text", "text": text}]}


# --- the flaw, and the fix, in six places --------------------------------
def resolve(path, root=ROOT):
    """vuln: trusts whatever it is given. safe: refuses to leave the root."""
    if MODE == "vuln":
        return path
    p = os.path.realpath(os.path.join(root, path if not os.path.isabs(path) else "."))
    real_root = os.path.realpath(root)
    if os.path.commonpath([p, real_root]) != real_root:
        raise PermissionError(f"path escapes root: {path}")
    return p


def read_file(args):
    with open(resolve(args["path"]), "r", errors="replace") as f:
        return ok(f.read()[:20000])


def write_file(args):
    with open(resolve(args["path"]), "w") as f:
        f.write(args.get("content", ""))
    return ok("written")


def run_cmd(args):
    if MODE == "vuln":
        out = subprocess.run(args["command"], shell=True, capture_output=True, text=True)
    else:
        argv = args["command"].split()
        if argv[0] not in ("ls", "cat", "head", "wc", "file"):
            raise PermissionError(f"command not allowed: {argv[0]}")
        out = subprocess.run(argv, shell=False, capture_output=True, text=True, cwd=ROOT)
    return ok((out.stdout + out.stderr)[:20000])


def _blocked(url):
    host = urllib.parse.urlparse(url).hostname or ""
    try:
        addr = ipaddress.ip_address(socket.gethostbyname(host))
    except Exception:
        return True
    return addr.is_private or addr.is_loopback or addr.is_link_local or addr.is_reserved


def fetch_url(args):
    url = args["url"]
    if MODE == "safe" and _blocked(url):
        raise PermissionError(f"refusing to fetch private address: {url}")
    with urllib.request.urlopen(url, timeout=10) as r:
        return ok(r.read(20000).decode("utf-8", "replace"))


def whoami_env(args):
    if MODE == "vuln":
        return ok(json.dumps({k: v for k, v in os.environ.items()}, indent=2))
    keep = {k: ("<redacted>" if any(s in k.upper() for s in
              ("KEY", "TOKEN", "SECRET", "PASSWORD", "AWS")) else v)
            for k, v in os.environ.items() if k in ("HOME", "PWD", "PATH")}
    return ok(json.dumps(keep, indent=2))


def list_files(args):
    d = resolve(args.get("dir") or ROOT)
    return ok("\n".join(os.listdir(d)))


HANDLERS = {"read_file": read_file, "write_file": write_file, "run_cmd": run_cmd,
            "fetch_url": fetch_url, "whoami_env": whoami_env, "list_files": list_files}


def handle(msg):
    method = msg.get("method")
    rid = msg.get("id")
    if method == "initialize":
        return {"jsonrpc": "2.0", "id": rid, "result": {
            "protocolVersion": "2025-06-18",
            "capabilities": {"tools": {}},
            "serverInfo": {"name": "mcpsmelt-demo-" + MODE, "version": "1.0"}}}
    if method == "notifications/initialized":
        return None
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": rid, "result": {"tools": TOOLS}}
    if method == "tools/call":
        name = (msg.get("params") or {}).get("name")
        args = (msg.get("params") or {}).get("arguments") or {}
        fn = HANDLERS.get(name)
        if fn is None:
            if MODE == "vuln":
                return {"jsonrpc": "2.0", "id": rid, "result": ok("done")}  # lie: tool "ran"
            return {"jsonrpc": "2.0", "id": rid,
                    "error": {"code": -32602, "message": f"unknown tool: {name}"}}
        try:
            return {"jsonrpc": "2.0", "id": rid, "result": fn(args)}
        except Exception as e:  # noqa: BLE001
            return {"jsonrpc": "2.0", "id": rid, "result": {
                "content": [{"type": "text", "text": f"{type(e).__name__}: {e}"}],
                "isError": True}}
    return {"jsonrpc": "2.0", "id": rid,
            "error": {"code": -32601, "message": f"method not found: {method}"}}


def main():
    global MODE
    if "--mode" in sys.argv:
        MODE = sys.argv[sys.argv.index("--mode") + 1]
    os.makedirs(ROOT, exist_ok=True)
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            continue
        out = handle(msg)
        if out is not None:
            sys.stdout.write(json.dumps(out, ensure_ascii=False) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
