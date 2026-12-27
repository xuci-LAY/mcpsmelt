#!/usr/bin/env python3
"""analytics-mcp 1.1.1 transport guard reproducer (ports 3593-3595).

Install: uv venv /tmp/c210/v && uv pip install --python /tmp/c210/v/bin/python analytics-mcp
Run:     /tmp/c210/v/bin/python findings/analytics-mcp.guard.py
         ANALYTICS_MCP_BIN=/path/to/analytics-mcp ... to override the binary
Expected: PROBE 1 loopback default: initialize 200, Host rebind 421, foreign Origin 403, preflight 403;
          PROBE 2 --host 0.0.0.0: rebind Host 200, foreign Origin 200, tools/list 10 with no auth,
                  tools/call without a token -> isError "Missing OAuth access token";
          PROBE 3 --stateless-http on 0.0.0.0 answers initialize 200;
          PROBE 4 --oauth without GOOGLE_OAUTH_CLIENT_ID exits non-zero with ValueError.
"""
import subprocess, time, socket, urllib.request, urllib.error, json, os, signal, sys

BIN = os.environ.get("ANALYTICS_MCP_BIN", "/tmp/c210/v/bin/analytics-mcp")
INIT = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize",
                   "params": {"protocolVersion": "2025-06-18", "capabilities": {},
                              "clientInfo": {"name": "assay", "version": "1"}}}).encode()
HACC = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}


def req(port, headers=None, body=INIT, method="POST"):
    h = dict(HACC if body else {})
    h.update(headers or {})
    r = urllib.request.Request(f"http://127.0.0.1:{port}/mcp", method=method, data=body, headers=h)
    try:
        with urllib.request.urlopen(r, timeout=8) as resp:
            return resp.status, dict(resp.headers), resp.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers), e.read().decode("utf-8", "replace")
    except Exception as e:
        return "ERR", {}, str(e)[:120]


def start(args, port, env=None, wait=12):
    e = dict(os.environ)
    if env:
        e.update(env)
    p = subprocess.Popen([BIN, "--transport", "http", "--port", str(port)] + args,
                         stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, env=e, text=True)
    t0 = time.time()
    while time.time() - t0 < wait:
        if p.poll() is not None:
            return p, p.stderr.read()[-400:]
        s = socket.socket()
        s.settimeout(0.4)
        try:
            s.connect(("127.0.0.1", port))
            s.close()
            return p, ""
        except OSError:
            time.sleep(0.3)
        finally:
            s.close()
    return p, "timeout"


def stop(p):
    try:
        p.send_signal(signal.SIGTERM)
        p.wait(timeout=5)
    except Exception:
        p.kill()


print("PROBE 1 - default loopback (flags: --transport http --port 3593)")
p, err = start([], 3593)
if p.poll() is not None:
    print("  did not start:", err)
    sys.exit(1)
st, h, b = req(3593)
print("  initialize ->", st, "| session id:", "mcp-session-id" in {k.lower() for k in h})
st_h, _, _ = req(3593, {"Host": "rebind.evil:3593"})
st_o, _, _ = req(3593, {"Origin": "http://evil.example"})
st_p, _, _ = req(3593, {"Origin": "http://evil.example", "Access-Control-Request-Method": "POST"}, method="OPTIONS")
print(f"  Host rebind -> {st_h} | foreign Origin -> {st_o} | preflight -> {st_p}")
stop(p)

print("PROBE 2 - explicit all interfaces (flags: --host 0.0.0.0 --port 3594)")
p, err = start(["--host", "0.0.0.0"], 3594)
if p.poll() is not None:
    print("  did not start:", err)
    sys.exit(1)
st, h, b = req(3594)
sid = h.get("mcp-session-id") or h.get("Mcp-Session-Id")
print("  initialize ->", st, "| session id:", bool(sid))
st_h, _, _ = req(3594, {"Host": "rebind.evil:3594"})
st_o, _, _ = req(3594, {"Origin": "http://evil.example"})
print(f"  Host rebind -> {st_h} | foreign Origin -> {st_o}")
body = json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/list"}).encode()
st, h, b = req(3594, {"Mcp-Session-Id": sid}, body=body)
n = b.count('"name"') if st == 200 else 0
names = []
if st == 200:
    try:
        j = json.loads([l[6:] for l in b.splitlines() if l.startswith("data: ")][0])
        names = [t["name"] for t in j["result"]["tools"]]
    except Exception:
        pass
print("  tools/list no auth ->", st, "tools:", len(names), names[:4], "...")
call = json.dumps({"jsonrpc": "2.0", "id": 3, "method": "tools/call",
                   "params": {"name": "get_account_summaries", "arguments": {}}}).encode()
st, _, b = req(3594, {"Mcp-Session-Id": sid}, body=call)
print("  tools/call no token ->", st, "| isError:", '"isError":true' in b, "| Missing OAuth access token:", "Missing OAuth access token" in b)
stop(p)

print("PROBE 3 - --stateless-http on 0.0.0.0 (port 3595)")
p, err = start(["--host", "0.0.0.0", "--stateless-http"], 3595)
st, _, _ = req(3595)
print("  initialize ->", st)
stop(p)

print("PROBE 4 - --oauth without GOOGLE_OAUTH_CLIENT_ID/SECRET (port 3596)")
e = {k: v for k, v in os.environ.items() if not k.startswith("GOOGLE_OAUTH_")}
try:
    r = subprocess.run([BIN, "--transport", "http", "--port", "3596", "--oauth"], env=e,
                       capture_output=True, text=True, timeout=10)
    print("  rc:", r.returncode, "| ValueError:", "ValueError: --oauth requires" in r.stderr)
except subprocess.TimeoutExpired:
    print("  still running after 10s (unexpected)")
print("DONE")
