#!/usr/bin/env python3
"""Transport probe for mcp-clickhouse 0.10.0 (PyPI; 74,870/week; github.com/ClickHouse/mcp-clickhouse).

Why this exists: the ledger row is `clean` on stdio ("starts without ClickHouse credentials", 3 tools).
The server also speaks HTTP: env CLICKHOUSE_MCP_SERVER_TRANSPORT=http, CLICKHOUSE_MCP_BIND_HOST
(default 127.0.0.1), CLICKHOUSE_MCP_BIND_PORT (default 8000), CLICKHOUSE_MCP_ALLOWED_HOSTS (default
derived from the bind host), CLICKHOUSE_MCP_ALLOWED_ORIGINS (default empty = reject any Origin),
CLICKHOUSE_MCP_AUTH_TOKEN (static bearer), CLICKHOUSE_MCP_AUTH_DISABLED=true (dev only).
0.10.0 ships its own DNSRebindingProtectionMiddleware: Host mismatch -> 421 "Invalid Host header",
Origin mismatch -> 403 "Invalid Origin header"; /health GET is exempt.

  A. CLICKHOUSE_MCP_SERVER_TRANSPORT=http, no auth configured (3419):
     * fails closed at startup: ValueError "Authentication is required for HTTP/SSE transports..."
  B. + CLICKHOUSE_MCP_AUTH_TOKEN=s3cret, default bind (127.0.0.1:3420):
     * LISTEN 127.0.0.1:3420; log "HTTP transport validation configured for 6 host(s) and 0 browser origin(s)"
     * POST /mcp no token -> 401 + WWW-Authenticate: Bearer; wrong token -> 401; Bearer s3cret -> 200
       SSE initialize (mcp-clickhouse 0.10.0, protocol 2025-06-18) + tools/list 3 tools
     * Host: rebind.evil.example:3420 -> 421 "Invalid Host header"; Origin http://evil.example / null ->
       403 "Invalid Origin header" (even with a valid token); /health GET is exempt (200 with rebind Host)
     * no Access-Control-* header anywhere
  C. CLICKHOUSE_MCP_BIND_HOST=0.0.0.0, no CLICKHOUSE_MCP_ALLOWED_HOSTS (3421): refuses to start,
     "CLICKHOUSE_MCP_ALLOWED_HOSTS must contain the public host name or address when ... wildcard address"
  D. 0.0.0.0:3422 + ALLOWED_HOSTS=localhost,127.0.0.1,<LAN-IP>:3422 + AUTH_TOKEN s3cret:
     * LAN IP real Host: no token -> 401; with token -> 200; rebind Host -> 421; Origin evil -> 403
  E. 127.0.0.1:3423 + CLICKHOUSE_MCP_AUTH_DISABLED=true: WARN "MCP SERVER AUTHENTICATION IS DISABLED ...
     DO NOT expose to networks"; no token -> 200 initialize; Origin/Host guard still on.

Verdict: clean (HTTP opt-in; fails closed without an auth mode; default bind loopback; wildcard bind
refuses to start without explicit allowed hosts; Host/Origin guard on by default; no CORS headers).
Notes, not an upstream report.

Prereqs: uv venv /tmp/chvenv && uv pip install --python /tmp/chvenv/bin/python mcp-clickhouse==0.10.0
Run: python3 findings/mcp-clickhouse.guard.py   (writes findings/mcp-clickhouse.transport.txt)
"""
import datetime, http.client, json, os, re, shutil, socket, subprocess, time

BIN = os.environ.get("CLICKHOUSE_BIN", "/tmp/chvenv/bin/mcp-clickhouse")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "mcp-clickhouse.transport.txt")
INIT = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
    "protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "probe", "version": "0"}}})
TOOLS = json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}})
UNKNOWN = json.dumps({"jsonrpc": "2.0", "id": 3, "method": "tools/call",
                      "params": {"name": "nope_nope", "arguments": {}}})
HDRS = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
lines = []


def out(s=""):
    lines.append(s)
    print(s)


def nonloopback():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("10.255.255.255", 1))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return None


NB = nonloopback()


def launch(port, extra_env, wait=25):
    home = "/tmp/chprobe_home_%d" % port
    shutil.rmtree(home, ignore_errors=True)
    os.makedirs(home, exist_ok=True)
    env = {"PATH": "/usr/local/bin:/usr/bin:/bin", "HOME": home,
           "CLICKHOUSE_MCP_SERVER_TRANSPORT": "http", "CLICKHOUSE_MCP_BIND_PORT": str(port)}
    env.update(extra_env)
    log = open("/tmp/ch_probe_%d.log" % port, "w")
    p = subprocess.Popen([BIN], cwd=home, env=env, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
    for _ in range(wait * 4):
        time.sleep(0.25)
        if p.poll() is not None:
            break
        s = subprocess.run(["ss", "-ltn"], capture_output=True, text=True).stdout
        if re.search(r":%d\s" % port, s):
            break
    time.sleep(1.0)
    return p, log.name


def stop(p, port):
    try:
        os.killpg(os.getpgid(p.pid), 15)
    except Exception:
        pass
    try:
        p.wait(timeout=5)
    except Exception:
        pass
    for _ in range(25):
        time.sleep(0.2)
        s = subprocess.run(["ss", "-ltn"], capture_output=True, text=True).stdout
        if not re.search(r":%d\s" % port, s):
            break


def listen_line(port):
    s = subprocess.run(["ss", "-ltn"], capture_output=True, text=True).stdout
    return " | ".join(l.strip() for l in s.splitlines() if re.search(r":%d\s" % port, l)) or "(no listener)"


ANSI = re.compile(r"\x1b\[[0-9;]*m")


def log_lines(path, pats=("mcp-clickhouse", "WARNING", "ERROR", "ValueError", "Authentication",
                          "Starting MCP", "Uvicorn running", "Invalid", "Rejected")):
    keep = []
    if not os.path.exists(path):
        return keep
    for l in open(path, encoding="utf-8", errors="replace"):
        l = ANSI.sub("", l).rstrip()
        s = l.strip()
        if not s:
            continue
        if any(p in s for p in pats) and "Deploy free" not in s and "FastMCP" not in s:
            s = re.sub(r"\s+", " ", s)
            if s not in keep:
                keep.append(s[:300])
    return keep[-14:]


def req(port, method, path, headers=None, body=None, host="127.0.0.1", timeout=20):
    h = dict(HDRS)
    if body is None:
        h.pop("Content-Type", None)
        h.pop("Accept", None)
    h.update(headers or {})
    conn = http.client.HTTPConnection(host, port, timeout=timeout)
    try:
        conn.putrequest(method, path, skip_host=True, skip_accept_encoding=True)
        hh = dict(h)
        hh.setdefault("Host", "%s:%d" % (host, port))
        for k, v in hh.items():
            conn.putheader(k, v)
        data = body.encode() if body else None
        if data is not None:
            conn.putheader("Content-Length", str(len(data)))
        conn.endheaders(data)
        r = conn.getresponse()
        raw = r.read().decode("utf-8", "replace")
        return r.status, r.reason, {k.lower(): v for k, v in r.getheaders()}, raw
    except Exception as e:
        return None, "ERR:%s" % type(e).__name__, {}, str(e)
    finally:
        conn.close()


def hdr_sum(h):
    want = ["access-control-allow-origin", "access-control-allow-methods", "access-control-allow-headers",
            "www-authenticate", "mcp-session-id", "content-type", "allow"]
    return "; ".join("%s=%s" % (k, h[k][:120]) for k in want if k in h)


def show(tag, res, n=240):
    st, reason, h, raw = res
    out("%s -> %s %s [%d bytes]" % (tag, st, reason, len(raw or "")))
    hs = hdr_sum(h)
    if hs:
        out("    hdr: " + hs)
    if raw:
        out("    body: " + re.sub(r"\s+", " ", raw)[:n])


def jsonrpc(raw):
    for chunk in (raw or "").splitlines():
        if chunk.startswith("data:"):
            try:
                return json.loads(chunk[5:].strip())
            except Exception:
                pass
    try:
        return json.loads(raw)
    except Exception:
        return None


def tools_from(raw):
    d = jsonrpc(raw)
    if not d:
        return None
    return d.get("result", {}).get("tools")


def acao_count(res):
    return sum(1 for k in res[2] if k.startswith("access-control-"))


def main():
    out("== mcp-clickhouse 0.10.0 transport probe")
    out("date: %s +08  host: %s  non-loopback IP: %s" % (
        datetime.datetime.now().strftime("%Y-%m-%d %H:%M"), socket.gethostname(), NB))
    out("env: no CLICKHOUSE_HOST / CLICKHOUSE_USER set (starts without ClickHouse credentials)")
    total_acao = 0

    # ---------------- A. HTTP, no auth mode ----------------
    out("\n=== A. CLICKHOUSE_MCP_SERVER_TRANSPORT=http, no auth mode (3419) ===")
    p, log = launch(3419, {})
    rc = p.poll()
    out("process exited on its own: rc=%s  listen: %s" % (rc, listen_line(3419)))
    for l in log_lines(log):
        out("log: " + l)
    if rc is None:
        stop(p, 3419)

    # ---------------- B. token, default loopback bind ----------------
    out("\n=== B. CLICKHOUSE_MCP_AUTH_TOKEN=s3cret, default bind (127.0.0.1:3420) ===")
    p, log = launch(3420, {"CLICKHOUSE_MCP_AUTH_TOKEN": "s3cret"})
    try:
        out("listen: " + listen_line(3420))
        for l in log_lines(log):
            out("log: " + l)
        r = req(3420, "POST", "/mcp", None, INIT)
        show("POST /mcp no token", r, 120); total_acao += acao_count(r)
        r = req(3420, "POST", "/mcp", {"Authorization": "Bearer wrong"}, INIT)
        show("POST /mcp Bearer wrong", r, 120); total_acao += acao_count(r)
        r = req(3420, "POST", "/mcp", {"Authorization": "Bearer s3cret"}, INIT)
        show("POST /mcp Bearer s3cret", r, 240); total_acao += acao_count(r)
        sid = r[2].get("mcp-session-id")
        sch = {"Authorization": "Bearer s3cret"}
        if sid:
            sch["Mcp-Session-Id"] = sid
        r = req(3420, "POST", "/mcp", sch, TOOLS)
        tools = tools_from(r[3]) if r[0] == 200 else None
        out("tools/list -> %s tools=%s empty_desc=%s" % (
            r[0], len(tools) if tools is not None else None,
            sum(1 for t in (tools or []) if not (t.get("description") or "").strip())))
        if tools:
            out("    tools: " + ", ".join(t["name"] for t in tools))
        r = req(3420, "POST", "/mcp", sch, UNKNOWN)
        show("POST /mcp tools/call unknown tool", r, 200)
        r = req(3420, "POST", "/mcp", {"Authorization": "Bearer s3cret", "Host": "rebind.evil.example:3420"}, INIT)
        show("POST /mcp Bearer s3cret + Host rebind.evil.example:3420", r, 120); total_acao += acao_count(r)
        r = req(3420, "POST", "/mcp", {"Authorization": "Bearer s3cret", "Host": "127.0.0.1.evil.example:3420"}, INIT)
        show("POST /mcp Bearer s3cret + Host 127.0.0.1.evil.example:3420", r, 120); total_acao += acao_count(r)
        r = req(3420, "POST", "/mcp", {"Authorization": "Bearer s3cret", "Origin": "http://evil.example"}, INIT)
        show("POST /mcp Bearer s3cret + Origin http://evil.example", r, 120); total_acao += acao_count(r)
        r = req(3420, "POST", "/mcp", {"Authorization": "Bearer s3cret", "Origin": "null"}, INIT)
        show("POST /mcp Bearer s3cret + Origin null", r, 120); total_acao += acao_count(r)
        r = req(3420, "POST", "/mcp", {"Authorization": "Bearer s3cret", "Origin": "http://localhost:3000"}, INIT)
        show("POST /mcp Bearer s3cret + Origin http://localhost:3000 (allowlist empty)", r, 120); total_acao += acao_count(r)
        r = req(3420, "OPTIONS", "/mcp", {"Origin": "http://evil.example", "Access-Control-Request-Method": "POST"})
        show("OPTIONS /mcp Origin http://evil.example + ACRM POST", r, 120); total_acao += acao_count(r)
        r = req(3420, "GET", "/health")
        show("GET /health", r, 200); total_acao += acao_count(r)
        r = req(3420, "GET", "/health", {"Host": "rebind.evil.example:3420", "Origin": "http://evil.example"})
        show("GET /health + Host rebind + Origin evil (exempt route)", r, 160); total_acao += acao_count(r)
        r = req(3420, "GET", "/mcp")
        show("GET /mcp no token", r, 120); total_acao += acao_count(r)
        if NB:
            r = req(3420, "POST", "/mcp", {"Authorization": "Bearer s3cret"}, INIT, host=NB, timeout=4)
            out("POST /mcp via non-loopback IP %s -> %s %s" % (NB, r[0], r[1]))
            r = req(3420, "GET", "/health", None, None, host=NB, timeout=4)
            out("GET /health via non-loopback IP %s -> %s %s" % (NB, r[0], r[1]))
    finally:
        stop(p, 3420)

    # ---------------- C. wildcard bind without allowed hosts ----------------
    out("\n=== C. CLICKHOUSE_MCP_BIND_HOST=0.0.0.0 + token, no CLICKHOUSE_MCP_ALLOWED_HOSTS (3421) ===")
    p, log = launch(3421, {"CLICKHOUSE_MCP_AUTH_TOKEN": "s3cret", "CLICKHOUSE_MCP_BIND_HOST": "0.0.0.0"})
    rc = p.poll()
    out("process exited on its own: rc=%s  listen: %s" % (rc, listen_line(3421)))
    for l in log_lines(log):
        out("log: " + l)
    if rc is None:
        stop(p, 3421)

    # ---------------- D. wildcard bind + allowed hosts incl. LAN IP + token ----------------
    if NB:
        out("\n=== D. CLICKHOUSE_MCP_BIND_HOST=0.0.0.0, port 3422, ALLOWED_HOSTS=localhost,127.0.0.1,%s:3422, token s3cret ===" % NB)
        env = {"CLICKHOUSE_MCP_AUTH_TOKEN": "s3cret", "CLICKHOUSE_MCP_BIND_HOST": "0.0.0.0",
               "CLICKHOUSE_MCP_ALLOWED_HOSTS": "localhost,127.0.0.1,%s:3422" % NB}
        p, log = launch(3422, env)
        try:
            out("listen: " + listen_line(3422))
            for l in log_lines(log):
                out("log: " + l)
            sch = {"Authorization": "Bearer s3cret"}
            r = req(3422, "POST", "/mcp", None, INIT, host=NB)
            show("POST /mcp via non-loopback IP %s, no token" % NB, r, 120); total_acao += acao_count(r)
            r = req(3422, "POST", "/mcp", sch, INIT, host=NB)
            show("POST /mcp via non-loopback IP %s, Bearer s3cret" % NB, r, 160); total_acao += acao_count(r)
            sid = r[2].get("mcp-session-id")
            r = req(3422, "POST", "/mcp", {"Authorization": "Bearer s3cret", "Host": "rebind.evil.example:3422"}, INIT, host=NB)
            show("POST /mcp via non-loopback IP, Bearer s3cret + Host rebind.evil.example:3422", r, 120); total_acao += acao_count(r)
            r = req(3422, "POST", "/mcp", {"Authorization": "Bearer s3cret", "Origin": "http://evil.example"}, INIT, host=NB)
            show("POST /mcp via non-loopback IP, Bearer s3cret + Origin http://evil.example", r, 120); total_acao += acao_count(r)
            r = req(3422, "GET", "/health", None, None, host=NB)
            show("GET /health via non-loopback IP %s" % NB, r, 160)
            r = req(3422, "POST", "/mcp", {"Authorization": "Bearer s3cret"}, INIT)
            show("POST /mcp via loopback, Bearer s3cret (Host 127.0.0.1:3422 allowed)", r, 120)
        finally:
            stop(p, 3422)

    # ---------------- E. loopback + AUTH_DISABLED ----------------
    out("\n=== E. 127.0.0.1:3423 + CLICKHOUSE_MCP_AUTH_DISABLED=true ===")
    p, log = launch(3423, {"CLICKHOUSE_MCP_AUTH_DISABLED": "true"})
    try:
        out("listen: " + listen_line(3423))
        for l in log_lines(log):
            out("log: " + l)
        r = req(3423, "POST", "/mcp", None, INIT)
        show("POST /mcp no token", r, 200); total_acao += acao_count(r)
        r = req(3423, "POST", "/mcp", {"Origin": "http://evil.example"}, INIT)
        show("POST /mcp + Origin http://evil.example", r, 120); total_acao += acao_count(r)
        r = req(3423, "POST", "/mcp", {"Host": "rebind.evil.example:3423"}, INIT)
        show("POST /mcp + Host rebind.evil.example:3423", r, 120); total_acao += acao_count(r)
    finally:
        stop(p, 3423)

    out("\ntotal Access-Control-* headers seen on responses: %d" % total_acao)
    pts = (3419, 3420, 3421, 3422, 3423)
    s = subprocess.run(["ss", "-ltn"], capture_output=True, text=True).stdout.splitlines()
    out("residual listeners on 3419-3423: %d" % sum(1 for l in s if any(re.search(r":%d\s" % pt, l) for pt in pts)))
    out("date: %s +08" % datetime.datetime.now().strftime("%Y-%m-%d %H:%M"))
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("wrote", OUT, len(lines), "lines")


if __name__ == "__main__":
    main()
