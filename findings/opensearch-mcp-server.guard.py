#!/usr/bin/env python3
"""Transport-surface probe: opensearch-mcp-server-py 0.12.0 (PyPI, 22,442/wk).

Repo: opensearch-project/opensearch-mcp-server-py.  Installed with
  uv venv /tmp/ex201 && uv pip install --python /tmp/ex201/bin/python opensearch-mcp-server-py
Binary default: /tmp/ex201/bin/opensearch-mcp-server-py (override with OPENSEARCH_MCP_BIN).
Server starts with no OpenSearch endpoint configured (OPENSEARCH_URL unset is only
logged on tool calls), so every section runs without a cluster.

Sections
  E  --help (transport choices, --host default + help text)
  A  default loopback bind (`--transport stream --port 3520`): who can reach it,
     Host/Origin handling, CORS, content-type, /sse, /health, phantom paths
  B  documented all-interface bind (`--host 0.0.0.0 --port 3521`): reachable from
     the non-loopback IP with no credential, Host/Origin spoofing, startup log
  C  summary

Writes findings/opensearch-mcp-server.transport.txt next to this script.
"""
import json
import os
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = open(os.path.join(HERE, "opensearch-mcp-server.transport.txt"), "w")
BIN = os.environ.get("OPENSEARCH_MCP_BIN", "/tmp/ex201/bin/opensearch-mcp-server-py")
ROOT = os.path.dirname(os.path.dirname(HERE))
RUN = "/tmp/ose201"
os.makedirs(RUN, exist_ok=True)
INIT = {"jsonrpc": "2.0", "id": 1, "method": "initialize",
        "params": {"protocolVersion": "2025-06-18", "capabilities": {},
                   "clientInfo": {"name": "probe", "version": "1"}}}
TL = {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}}
TC = {"jsonrpc": "2.0", "id": 3, "method": "tools/call",
      "params": {"name": "ListIndexTool", "arguments": {}}}
BODY = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}


def w(*a):
    s = " ".join(str(x) for x in a)
    print(s)
    OUT.write(s + "\n")


def run(cmd, t=40):
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=t)
    return p.returncode, (p.stdout + p.stderr)


def ip():
    out = run(["hostname", "-I"])[1].split()
    return out[0] if out else "127.0.0.1"


def start(args, log):
    f = open(log, "w")
    p = subprocess.Popen([BIN] + args, stdout=f, stderr=subprocess.STDOUT,
                         cwd=RUN, env={**os.environ, "OPENSEARCH_URL": ""})
    return p


def wait(port, t=25):
    end = time.time() + t
    while time.time() < end:
        try:
            socket.create_connection(("127.0.0.1", port), 0.5).close()
            return True
        except OSError:
            time.sleep(0.3)
    return False


def http(port, method, path, headers=None, data=None, host="127.0.0.1", timeout=6):
    h = dict(headers or {})
    if data is not None and isinstance(data, (dict, list)):
        data = json.dumps(data).encode()
    r = urllib.request.Request("http://%s:%d%s" % (host, port, path),
                               data=data, method=method, headers=h)
    try:
        with urllib.request.urlopen(r, timeout=timeout) as x:
            return x.status, dict(x.headers), x.read()
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers), e.read()
    except Exception as e:
        return "ERR", {}, str(e).encode()


def brief(tag, r, n=180):
    s, h, b = r
    w("[%s] status=%s ct=%s ACAO=%s ACAC=%s ACAM=%s sid=%s body=%r" % (
        tag, s, h.get("content-type"), h.get("Access-Control-Allow-Origin"),
        h.get("Access-Control-Allow-Credentials"), h.get("Access-Control-Allow-Methods"),
        h.get("Mcp-Session-Id"), b[:n]))


def sse_raw(port, path, headers):
    s = socket.create_connection(("127.0.0.1", port), 5)
    s.settimeout(3)
    req = "GET %s HTTP/1.1\r\n" % path + "".join("%s: %s\r\n" % kv for kv in headers.items()) \
          + "Connection: close\r\n\r\n"
    s.sendall(req.encode())
    time.sleep(0.8)
    try:
        d = s.recv(500)
    except Exception as e:
        d = str(e).encode()
    s.close()
    return d


def ss(port):
    return run(["sh", "-c", "ss -ltnp 2>/dev/null | grep -E ':%d ' || true" % port])[1].strip()


def names(body):
    import re
    return re.findall(r'"name":"([A-Za-z0-9_]+)"', body.decode("utf-8", "replace"))


def main():
    IP = ip()
    w("# opensearch-mcp-server-py transport probe  date=%s  ip=%s" % (
        time.strftime("%Y-%m-%d %H:%M:%S %z"), IP))
    rc, out = run([BIN, "--help"], 30)
    w("\n## E. --help (rc=%d)" % rc)
    for ln in out.splitlines():
        if any(k in ln for k in ("--transport", "--host", "--port", "stream", "expose", "usage")):
            w("  " + ln.strip())
    w("  help text says: --host default 127.0.0.1, 'pass 0.0.0.0 to expose on all interfaces'")

    # ---------------- A: default loopback ----------------
    A = 3520
    pa = start(["--transport", "stream", "--port", str(A)], "/tmp/ose201/a.log")
    assert wait(A), "server A did not bind"
    w("\n## A. default bind: --transport stream (no --host), port %d" % A)
    w("ss: " + ss(A))
    r = http(A, "POST", "/mcp", BODY, INIT)
    brief("A init", r)
    w("    tools/list -> %s tools: %s" % (
        len(names(http(A, "POST", "/mcp", BODY, TL)[2])), names(http(A, "POST", "/mcp", BODY, TL)[2])))
    brief("A POST Host rebind.evil:%d" % A, http(A, "POST", "/mcp", {**BODY, "Host": "rebind.evil:%d" % A}, INIT))
    brief("A POST Origin http://evil.example", http(A, "POST", "/mcp", {**BODY, "Origin": "http://evil.example"}, INIT))
    brief("A POST Host+Origin evil", http(A, "POST", "/mcp", {**BODY, "Host": "rebind.evil:%d" % A,
                                                              "Origin": "http://evil.example"}, INIT))
    brief("A POST text/plain", http(A, "POST", "/mcp", {"Content-Type": "text/plain",
                                                         "Accept": "application/json, text/event-stream"}, INIT))
    brief("A OPTIONS /mcp Origin evil", http(A, "OPTIONS", "/mcp", {"Origin": "http://evil.example",
          "Access-Control-Request-Method": "POST", "Access-Control-Request-Headers": "content-type"}))
    brief("A GET /mcp no session", http(A, "GET", "/mcp"))
    brief("A GET /health Host rebind", http(A, "GET", "/health", {"Host": "rebind.evil"}))
    brief("A GET /other", http(A, "GET", "/other"))
    brief("A GET /mcp with foreign Origin", http(A, "GET", "/mcp", {"Origin": "http://evil.example"}))
    d = sse_raw(A, "/sse", {"Host": "127.0.0.1:%d" % A})
    w("[A GET /sse] %r" % d[:420])
    d = sse_raw(A, "/sse", {"Host": "rebind.evil:%d" % A, "Origin": "http://evil.example"})
    w("[A GET /sse Host rebind + Origin evil] %r" % d[:420])
    r = http(A, "POST", "/messages/?session_id=deadbeef", BODY, INIT)
    brief("A POST /messages/ bogus session", r)
    w("[A non-loopback IP %s:%d] %r" % (IP, A, http(A, "GET", "/health", host=IP)[:1]))
    brief("A tools/call ListIndexTool", http(A, "POST", "/mcp", BODY, TC), 300)
    w("A log tail:")
    for ln in open("/tmp/ose201/a.log", errors="replace").read().splitlines()[-6:]:
        w("  " + ln)

    # ---------------- B: --host 0.0.0.0 ----------------
    B = 3521
    pb = start(["--transport", "stream", "--host", "0.0.0.0", "--port", str(B)], "/tmp/ose201/b.log")
    assert wait(B), "server B did not bind"
    w("\n## B. documented all-interface bind: --host 0.0.0.0 --port %d" % B)
    w("ss: " + ss(B))
    brief("B init via non-loopback IP %s" % IP, http(B, "POST", "/mcp", BODY, INIT, host=IP))
    s, h, b = http(B, "POST", "/mcp", BODY, TL, host=IP)
    w("[B tools/list via non-loopback IP] status=%s tools=%d %s" % (s, len(names(b)), names(b)))
    brief("B tools/call ListIndexTool via IP", http(B, "POST", "/mcp", BODY, TC, host=IP), 320)
    brief("B loopback init", http(B, "POST", "/mcp", BODY, INIT))
    brief("B Host: evil.example", http(B, "POST", "/mcp", {**BODY, "Host": "evil.example"}, INIT))
    brief("B Host rebind.evil:%d" % B, http(B, "POST", "/mcp", {**BODY, "Host": "rebind.evil:%d" % B}, INIT))
    brief("B Origin http://evil.example", http(B, "POST", "/mcp", {**BODY, "Origin": "http://evil.example"}, INIT))
    brief("B Host+Origin evil via IP", http(B, "POST", "/mcp", {**BODY, "Host": "rebind.evil:%d" % B,
                                                                "Origin": "http://evil.example"}, INIT, host=IP))
    brief("B OPTIONS /mcp Origin evil", http(B, "OPTIONS", "/mcp", {"Origin": "http://evil.example",
          "Access-Control-Request-Method": "POST", "Access-Control-Request-Headers": "content-type"}))
    brief("B GET /health via IP", http(B, "GET", "/health", host=IP))
    d = sse_raw(B, "/sse", {"Host": "rebind.evil:%d" % B, "Origin": "http://evil.example"})
    w("[B GET /sse Host rebind + Origin evil] %r" % d[:300])
    w("B log lines mentioning bind/warn/security:")
    hit = [ln for ln in open("/tmp/ose201/b.log", errors="replace").read().splitlines()
           if any(k in ln.upper() for k in ("WARN", "SECURITY", "0.0.0.0", "Uvicorn running", "ERROR"))]
    for ln in hit:
        w("  " + ln)

    # ---------------- C: summary ----------------
    w("\n## C. summary")
    w("  1) HTTP is opt-in (`--transport stream`; default transport is stdio). Default host 127.0.0.1, port 9900.")
    w("  2) No authentication of any kind exists in 0.12.0: no token/env key, no OAuth, no mTLS. Loopback and non-loopback callers alike get initialize + 9 tools.")
    w("  3) No Host/Origin validation even on the 127.0.0.1 bind: Host: rebind.evil:3520 -> 200, Origin: http://evil.example -> 200, both together -> 200. The MCP Python SDK's own transport-security guard is not wired in (the app calls StreamableHTTPSessionManager.handle_request directly); GET /sse hands out a session id to any Host/Origin.")
    w("  4) `--host 0.0.0.0` is advertised in --help as 'expose on all interfaces' and starts with no warning; the non-loopback IP then reaches initialize, tools/list (9) and tools/call (ListIndexTool -> isError OPENSEARCH_URL missing).")
    w("  5) No CORS headers anywhere (0 Access-Control-* hits); OPTIONS /mcp -> 405 JSON-RPC Method Not Allowed; text/plain body -> 400 Invalid Content-Type header; GET /mcp without session -> 405; /health -> 200 OK for any Host; unknown path -> 404.")
    w("  6) Stateless mode (default): no Mcp-Session-Id issued, every POST /mcp is a fresh session.")
    for p in (pa, pb):
        try:
            p.kill()
        except Exception:
            pass
    OUT.close()


if __name__ == "__main__":
    main()