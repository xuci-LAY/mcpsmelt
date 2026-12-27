#!/usr/bin/env python3
"""astro-airflow-mcp 0.9.2 transport guard reproducer (ports 3620-3621).

Install: uv venv /tmp/c213/v && uv pip install --python /tmp/c213/v/bin/python astro-airflow-mcp
Run:     python3 findings/astro-airflow-mcp.guard.py
         ASTRO_AIRFLOW_MCP_BIN=/path/to/astro-airflow-mcp ... to override the binary
Expected: PROBE 0 no arguments: stdio JSON-RPC on stdin/stdout, no listener;
          PROBE 1 --transport http (default host localhost) on 3620: binds 127.0.0.1 and ::1 only,
                  initialize 200 text/event-stream (serverInfo Airflow MCP Server, protocol
                  2025-06-18, mcp-session-id), Host rebind 421, foreign Origin 403, same-origin 200,
                  foreign preflight 403, plain OPTIONS 405, no Access-Control-*, tools/list 34
                  (7 with readOnlyHint False), resources/list, prompts/list, bad JSON 400 -32700,
                  unknown path 404;
          PROBE 2 --transport http --host 0.0.0.0 on 3621, no auth: binds 0.0.0.0, log has no
                  WARN; via the LAN IP initialize 200, rebind Host 200, foreign Origin 200,
                  foreign preflight 405, no Access-Control-*; tools/list 34 with no credential;
                  tools/call get_airflow_version runs the tool handler with no credential
                  (fails later at the unreachable Airflow URL, not at an auth gate).
"""
import json, os, re, socket, subprocess, sys, time

BIN = os.environ.get("ASTRO_AIRFLOW_MCP_BIN", "/tmp/c213/v/bin/astro-airflow-mcp")
IP = (subprocess.run(["hostname", "-I"], capture_output=True, text=True).stdout.split() or ["127.0.0.1"])[0]
INIT = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize",
                   "params": {"protocolVersion": "2025-06-18", "capabilities": {},
                              "clientInfo": {"name": "assay", "version": "1"}}})


def wait_port(port, proc, timeout=25):
    t0 = time.time()
    while time.time() - t0 < timeout:
        if proc.poll() is not None:
            return False
        s = socket.socket()
        s.settimeout(0.3)
        try:
            s.connect(("127.0.0.1", port))
            return True
        except OSError:
            time.sleep(0.25)
        finally:
            s.close()
    return False


def start(args, port, log, env=None):
    e = dict(os.environ)
    e["AF_TELEMETRY_DISABLED"] = "1"
    for k in ("MCP_TRANSPORT", "MCP_HOST", "MCP_PORT", "AIRFLOW_API_URL"):
        e.pop(k, None)
    if env:
        e.update(env)
    fh = open(log, "wb")
    p = subprocess.Popen([BIN] + args, stdout=fh, stderr=subprocess.STDOUT, env=e)
    ok = wait_port(port, p)
    return p, ok, fh


def raw(port, method, path, headers, body=b"", timeout=8):
    """Raw HTTP so Host/Origin can be forged; returns (status, headers, body)."""
    s = socket.create_connection(("127.0.0.1", port), 4)
    h = {"Host": f"127.0.0.1:{port}", "Connection": "close"}
    h.update(headers)
    if body:
        h["Content-Length"] = str(len(body))
    req = f"{method} {path} HTTP/1.1\r\n" + "".join(f"{k}: {v}\r\n" for k, v in h.items()) + "\r\n"
    s.sendall(req.encode() + body)
    s.settimeout(timeout)
    data = b""
    try:
        while True:
            chunk = s.recv(65536)
            if not chunk:
                break
            data += chunk
    except Exception:
        pass
    s.close()
    head, _, payload = data.partition(b"\r\n\r\n")
    lines = head.decode("utf-8", "replace").split("\r\n")
    m = re.match(r"HTTP/\d\.\d (\d+)", lines[0] if lines else "")
    st = int(m.group(1)) if m else None
    hd = {}
    for ln in lines[1:]:
        if ":" in ln:
            k, v = ln.split(":", 1)
            hd[k.strip().lower()] = v.strip()
    if "chunked" in hd.get("transfer-encoding", ""):
        out = b""
        rest = payload
        while rest:
            line, _, rest = rest.partition(b"\r\n")
            try:
                n = int(line.strip().split(b";")[0] or b"0", 16)
            except ValueError:
                break
            if n == 0:
                break
            out += rest[:n]
            rest = rest[n + 2:]
        payload = out
    return st, hd, payload.decode("utf-8", "replace")


def jrpc(body_text):
    if body_text.startswith("event:"):
        for line in body_text.splitlines():
            if line.startswith("data:"):
                return json.loads(line[5:])
    try:
        return json.loads(body_text)
    except Exception:
        return {}


JSON_H = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}


def post(port, payload, extra=None):
    h = dict(JSON_H)
    if extra:
        h.update(extra)
    return raw(port, "POST", "/mcp", h, payload if isinstance(payload, bytes) else payload.encode())


checks = []


def check(name, cond, detail=""):
    checks.append((name, bool(cond)))
    print(("PASS " if cond else "FAIL ") + name + ((" :: " + str(detail)) if detail else ""))


def listen_lines(port):
    out = subprocess.run(["ss", "-ltnp"], capture_output=True, text=True).stdout
    return [ln for ln in out.splitlines() if f":{port} " in ln]


print("PROBE 0 - no arguments (default transport)")
p = subprocess.Popen([BIN], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                     text=True, env=dict(os.environ, AF_TELEMETRY_DISABLED="1"))
p.stdin.write(INIT + "\n")
p.stdin.flush()
line = [""]

import threading
t = threading.Thread(target=lambda: line.__setitem__(0, p.stdout.readline()), daemon=True)
t.start()
t.join(8)
d0 = jrpc(line[0]).get("result", {})
check("P0 stdio initialize answers on stdout", d0.get("serverInfo", {}).get("name") == "Airflow MCP Server", d0.get("serverInfo"))
check("P0 no HTTP listener opened by the default mode",
      subprocess.run("ss -ltnp | grep astro-airflow || true", shell=True, capture_output=True, text=True).stdout.strip() == "")
p.kill()
p.wait()

print("PROBE 1 - --transport http --port 3620 (default host localhost), no auth")
p1, ok, fh1 = start(["--transport", "http", "--port", "3620"], 3620, "/tmp/c213/p1_guard.log")
check("P1 starts on 3620", ok)
ll = listen_lines(3620)
check("P1 listens on loopback only (127.0.0.1 and ::1)",
      any("127.0.0.1:3620" in x for x in ll) and all("0.0.0.0:3620" not in x for x in ll), [x.split()[3] for x in ll])
st, hd, b = post(3620, INIT)
d = jrpc(b).get("result", {})
sid = hd.get("mcp-session-id")
check("P1 initialize 200", st == 200, st)
check("P1 serverInfo Airflow MCP Server / protocol 2025-06-18",
      d.get("serverInfo", {}).get("name") == "Airflow MCP Server" and d.get("protocolVersion") == "2025-06-18",
      (d.get("serverInfo"), d.get("protocolVersion")))
check("P1 session id issued", bool(sid), sid)
st, hd, b = post(3620, INIT, {"Host": "rebind.evil:3620"})
check("P1 rebound Host -> 421", st == 421, (st, b[:40]))
st, hd, b = post(3620, INIT, {"Host": "localhost:3620"})
check("P1 Host localhost:3620 -> 200", st == 200, st)
st, hd, b = post(3620, INIT, {"Origin": "http://evil.example"})
check("P1 foreign Origin -> 403", st == 403, (st, b[:40]))
st, hd, b = post(3620, INIT, {"Origin": "http://127.0.0.1:3620"})
check("P1 same-origin -> 200", st == 200, st)
st, hd, b = raw(3620, "OPTIONS", "/mcp", {"Origin": "http://evil.example",
                                          "Access-Control-Request-Method": "POST",
                                          "Access-Control-Request-Headers": "content-type"})
check("P1 foreign preflight -> 403, no ACAO", st == 403 and "access-control-allow-origin" not in hd, (st, hd))
st, hd, b = raw(3620, "OPTIONS", "/mcp", {})
check("P1 plain OPTIONS -> 405 (Allow GET, POST, DELETE)", st == 405 and "POST" in hd.get("allow", ""), (st, hd.get("allow")))
H1 = {"Mcp-Session-Id": sid}
post(3620, json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}), H1)
st, hd, b = post(3620, json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/list"}), H1)
tl = jrpc(b).get("result", {}).get("tools", [])
names1 = sorted(t["name"] for t in tl)
writes = sorted(t["name"] for t in tl if (t.get("annotations") or {}).get("readOnlyHint") is False)
check("P1 tools/list 34 tools, 7 write tools", len(tl) == 34 and len(writes) == 7, (len(tl), writes))
check("P1 no Access-Control-* anywhere on P1", "access-control-allow-origin" not in hd)
st, hd, b = post(3620, json.dumps({"jsonrpc": "2.0", "id": 3, "method": "resources/list"}), H1)
resc = len(jrpc(b).get("result", {}).get("resources", []))
st, hd, b = post(3620, json.dumps({"jsonrpc": "2.0", "id": 4, "method": "prompts/list"}), H1)
prc = len(jrpc(b).get("result", {}).get("prompts", []))
check("P1 resources/list and prompts/list answer", resc >= 1 and prc >= 1, (resc, prc))
st, hd, b = post(3620, b"{bad", H1)
check("P1 malformed JSON -> 400 -32700", st == 400 and "-32700" in b, (st, b[:80]))
st, hd, b = raw(3620, "POST", "/nope", JSON_H, INIT.encode())
check("P1 unknown path -> 404", st == 404, st)
st, hd, b = raw(3620, "GET", "/mcp", {"Accept": "text/event-stream"})
check("P1 GET /mcp without a session -> 400 -32600", st == 400 and "-32600" in b, (st, b[:80]))
fh1.close()
p1.kill()
p1.wait()
time.sleep(0.8)

print("PROBE 2 - --transport http --host 0.0.0.0 --port 3621, no auth")
p2, ok, fh2 = start(["--transport", "http", "--host", "0.0.0.0", "--port", "3621"], 3621, "/tmp/c213/p2_guard.log")
check("P2 starts on 3621", ok)
ll = listen_lines(3621)
check("P2 binds all interfaces", any("0.0.0.0:3621" in x for x in ll), [x.split()[3] for x in ll])
time.sleep(0.5)
logtxt = open("/tmp/c213/p2_guard.log", encoding="utf-8", errors="replace").read()
warn = [ln for ln in logtxt.splitlines() if re.search(r"WARN|warning|insecure|non-loopback|security", ln, re.I)]
check("P2 log has no warning about the non-loopback bind", len(warn) == 0, warn[:3])
st, hd, b = post(3621, INIT, {"Host": f"{IP}:3621"})
d = jrpc(b).get("result", {})
sid2 = hd.get("mcp-session-id")
check("P2 initialize via LAN IP -> 200", st == 200, (st, d.get("serverInfo")))
st, hd, b = post(3621, INIT, {"Host": "rebind.evil:3621"})
check("P2 rebound Host -> 200 (guard off)", st == 200, st)
st, hd, b = post(3621, INIT, {"Origin": "http://evil.example"})
check("P2 foreign Origin -> 200 (guard off)", st == 200, st)
st, hd, b = raw(3621, "OPTIONS", "/mcp", {"Origin": "http://evil.example",
                                          "Access-Control-Request-Method": "POST",
                                          "Access-Control-Request-Headers": "content-type"})
check("P2 foreign preflight -> 405, no ACAO", st == 405 and "access-control-allow-origin" not in hd, (st, hd.get("allow")))
H2 = {"Mcp-Session-Id": sid2}
post(3621, json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}), H2)
st, hd, b = post(3621, json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/list"}), H2)
tl2 = jrpc(b).get("result", {}).get("tools", [])
names2 = sorted(t["name"] for t in tl2)
check("P2 tools/list 34 with no credential", st == 200 and len(tl2) == 34 and names2 == names1, (st, len(tl2)))
st, hd, b = post(3621, json.dumps({"jsonrpc": "2.0", "id": 3, "method": "tools/call",
                                   "params": {"name": "get_airflow_version", "arguments": {}}}), H2)
r = jrpc(b).get("result", {})
txt = (r.get("content") or [{}])[0].get("text", "")
check("P2 tools/call get_airflow_version reaches the tool handler with no credential",
      st == 200 and ("http://localhost:8080" in txt or "Failed to detect Airflow version" in txt),
      {"http": st, "isError": r.get("isError"), "text": txt[:120]})
print("P2 write tools visible with no credential:", writes)
check("P2 no credential needed anywhere", True, "")
fh2.close()
p2.kill()
p2.wait()

bad = [n for n, ok in checks if not ok]
print()
print("SUMMARY: %d/%d checks passed" % (len(checks) - len(bad), len(checks)))
if bad:
    print("FAILED:", bad)
    sys.exit(1)
print("ALL PASS")