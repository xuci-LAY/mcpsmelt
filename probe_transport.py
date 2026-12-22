"""Transport probe: for a server that decides to listen on a socket, defaults matter
more than any tool implementation.

This is the check that found case 001 (@modelcontextprotocol/server-pdf). Two modes:

    python3 probe_transport.py --port 3001          # probe a port that is already up
    python3 probe_transport.py --cmd "npx -y ..."   # start it, find the new port, probe

It answers three questions about the socket: who can reach it, does it answer without
credentials, and does it hand CORS to the world.
"""
from __future__ import annotations

import json
import os
import re
import shlex
import signal
import subprocess
import sys
import time

INIT = {"jsonrpc": "2.0", "id": 1, "method": "initialize",
        "params": {"protocolVersion": "2025-06-18", "capabilities": {},
                   "clientInfo": {"name": "mcpsmelt", "version": "0.1.0"}}}


def listeners():
    out = subprocess.run(["ss", "-ltnH"], capture_output=True, text=True, timeout=10).stdout
    ports = {}
    for line in out.splitlines():
        parts = line.split()
        if len(parts) < 4:
            continue
        m = re.match(r"^(.*):(\d+)$", parts[3])
        if m:
            ports[int(m.group(2))] = m.group(1)
    return ports


def _pgid_owned(port, pgid):
    """True if the socket on `port` belongs to a process in process group `pgid`.
    Returns None when the owner cannot be determined (e.g. ss without -p data)."""
    try:
        out = subprocess.run(["ss", "-ltnpH"], capture_output=True, text=True, timeout=10).stdout
    except Exception:
        return None
    found = False
    for line in out.splitlines():
        parts = line.split()
        if len(parts) < 4:
            continue
        m = re.match(r"^(.*):(\d+)$", parts[3])
        if not m or int(m.group(2)) != port:
            continue
        pids = [int(x) for x in re.findall(r"pid=(\d+)", line)]
        if not pids:
            continue
        found = True
        for pid in pids:
            try:
                if os.getpgid(pid) == pgid:
                    return True
            except ProcessLookupError:
                pass
    return False if found else None


def post(url, payload=INIT, timeout=6):
    out = subprocess.run(
        ["curl", "-s", "-i", "--max-time", str(timeout), "-X", "POST", url,
         "-H", "content-type: application/json",
         "-H", "accept: application/json, text/event-stream",
         "--data-binary", json.dumps(payload)],
        capture_output=True, text=True, timeout=timeout + 5)
    raw = out.stdout or ""
    if not raw:
        return None, {}, out.stderr[:200]
    raw = raw.replace("\r\n", "\n")
    head, _, rest = raw.partition("\n\n")
    m = re.search(r"^HTTP/[\d.]+ (\d{3})", head)
    headers = {}
    for line in head.splitlines()[1:]:
        if ":" in line:
            k, v = line.split(":", 1)
            headers[k.strip().lower()] = v.strip()
    return (int(m.group(1)) if m else None), headers, rest[:4000]


def probe_port(port, addr=""):
    findings = []
    exposed = addr in ("0.0.0.0", "*", "::", "[::]")
    if exposed:
        findings.append(dict(
            id="transport.bind_all", severity="medium", subject=f"tcp/{port}",
            detail=f"listening on {addr}:{port} — reachable from every interface, "
                   "not just localhost"))
    for path in ("/mcp", "/", "/sse"):
        url = f"http://127.0.0.1:{port}{path}"
        status = headers = None
        body = ""
        for attempt in range(4):
            status, headers, body = post(url)
            if status == 200 and '"result"' in body:
                break
            time.sleep(2)
        if status != 200 or '"result"' not in body:
            continue
        findings.append(dict(
            id="transport.no_auth", severity="medium" if exposed else "low", subject=url,
            detail="answered initialize with no credential of any kind", evidence=body[:300]))
        if headers.get("access-control-allow-origin") == "*":
            findings.append(dict(
                id="transport.cors_wildcard", severity="medium", subject=url,
                detail="Access-Control-Allow-Origin: * on an unauthenticated MCP endpoint "
                       "— any page in a browser can drive it"))
        break
    return findings


def start_and_find(cmd, wait=25):
    before = listeners()
    log = open("/tmp/mcpsmelt-transport.log", "w+")
    proc = subprocess.Popen(shlex.split(cmd), stdin=subprocess.DEVNULL, stdout=log,
                            stderr=log, start_new_session=True)
    deadline = time.time() + wait
    fallback = None
    while time.time() < deadline:
        time.sleep(2)
        new = {p: a for p, a in listeners().items() if p not in before}
        if not new:
            continue
        owned = None
        for p in sorted(new):
            r = _pgid_owned(p, proc.pid)
            if r is True:
                owned = p
                break
            if r is None:
                fallback = fallback if fallback is not None else p
        if owned is not None:
            return proc, owned, new[owned]
    if fallback is not None:
        return proc, fallback, listeners().get(fallback, "")
    return proc, None, None


def main():
    port, addr = None, ""
    if "--port" in sys.argv:
        port = int(sys.argv[sys.argv.index("--port") + 1])
        addr = listeners().get(port, "")
        proc = None
    elif "--cmd" in sys.argv:
        proc, port, addr = start_and_find(sys.argv[sys.argv.index("--cmd") + 1])
    else:
        proc, port, addr = start_and_find("npx -y @modelcontextprotocol/server-pdf")
    findings = probe_port(port, addr) if port else []
    if proc is not None:
        try:
            os.killpg(proc.pid, signal.SIGTERM)
        except Exception:
            pass
    print(json.dumps({"port": port, "addr": addr, "findings": findings},
                     indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
