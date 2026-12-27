#!/usr/bin/env python3
"""Transport probe for mcp-server-motherduck 1.1.1 (PyPI; github.com/motherduckdb/mcp-server-motherduck).

Why this exists: the ledger has no row for this package; upstream issue motherduckdb/mcp-server-motherduck#133
(rytjy, 2026-12-22, open) reports that the Docker image sets MCP_HOST=0.0.0.0 so the HTTP transport is
unauthenticated on every interface, with --read-write. This probe measures the packaged CLI itself
(`mcp-server-motherduck`, click CLI, FastMCP 4.2.11 / mcp 2.4.1) instead of the Dockerfile:
  --transport stdio|http|sse|stream (default stdio; sse/stream are deprecated aliases -> http)
  --host (default 127.0.0.1, env MCP_HOST)   --port (default 8000, env MCP_PORT)
  --stateless-http   --db-path (default :memory:)   --read-write   --allow-switch-databases
Note: --db-path :memory: refuses to start without --read-write ("In-memory databases require the --read-write
flag"), so every segment passes --read-write --db-path :memory: (in-memory only, nothing persists).
The server registers no auth of its own and calls mcp.run(transport="http", host=host, port=port,
stateless_http=stateless_http) with no host_origin_protection argument, so FastMCP 4.2.11 decides:
fastmcp/server/mixins/transport.py::_resolve_host_origin_protection_for_run returns "auto" (Host/Origin
guard on) only for loopback hosts and False (no guard at all, SDK guard also off) for any other bind.

  A. --transport http, default host (3432): loopback, no credentials, guard on?
  B. --transport http --host 0.0.0.0 (3433): warning? guard? reachable from the non-loopback IP with no creds?
  C. --transport http --stateless-http loopback (3434)
  D. env MCP_HOST=0.0.0.0 only (3435, what a Docker ENV does): binds wildcard, guard off
  E. --transport sse alias (3436): maps to http, deprecation warning
  F. --host 0.0.0.0 --db-path :memory: (3437): execute_query over the LAN with no credentials (read & write SQL)

Prereqs: uv venv /tmp/mdvenv && uv pip install --python /tmp/mdvenv/bin/python mcp-server-motherduck==1.1.1
Run: python3 findings/mcp-server-motherduck.guard.py   (writes findings/mcp-server-motherduck.transport.txt)
"""
import datetime, http.client, json, os, re, shutil, socket, subprocess, time

BIN = os.environ.get("MOTHERDUCK_BIN", "/tmp/mdvenv/bin/mcp-server-motherduck")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "mcp-server-motherduck.transport.txt")
INIT = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
    "protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "probe", "version": "0"}}})
READY = json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"})
TOOLS = json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}})
UNKNOWN = json.dumps({"jsonrpc": "2.0", "id": 3, "method": "tools/call",
                      "params": {"name": "nope_nope", "arguments": {}}})
Q1 = json.dumps({"jsonrpc": "2.0", "id": 4, "method": "tools/call",
                 "params": {"name": "execute_query", "arguments": {"sql": "SELECT 42 AS answer"}}})
Q2 = json.dumps({"jsonrpc": "2.0", "id": 5, "method": "tools/call",
                 "params": {"name": "execute_query",
                            "arguments": {"sql": "CREATE TABLE probe_t(x INT); INSERT INTO probe_t VALUES (7); SELECT * FROM probe_t"}}})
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


BASE = ["--db-path", ":memory:", "--read-write"]  # :memory: refuses to start without --read-write


def launch(port, args, extra_env=None, wait=40):
    home = "/tmp/mdprobe_home_%d" % port
    shutil.rmtree(home, ignore_errors=True)
    os.makedirs(home, exist_ok=True)
    env = {"PATH": "/usr/local/bin:/usr/bin:/bin", "HOME": home}
    env.update(extra_env or {})
    log = open("/tmp/md_probe_%d.log" % port, "w")
    p = subprocess.Popen([BIN] + BASE + args, cwd=home, env=env, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
    for _ in range(wait * 4):
        time.sleep(0.25)
        if p.poll() is not None:
            break
        s = subprocess.run(["ss", "-ltn"], capture_output=True, text=True).stdout
        if re.search(r":%d\s" % port, s):
            break
    time.sleep(1.5)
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


def log_lines(path, pats=("MCP server", "http", "WARNING", "ERROR", "Error", "deprecated", "Traceback",
                          "Uvicorn running", "Connect", "Rejected", "FastMCP")):
    keep = []
    if not os.path.exists(path):
        return keep
    for l in open(path, encoding="utf-8", errors="replace"):
        l = ANSI.sub("", l).rstrip()
        s = l.strip()
        if not s:
            continue
        if any(p in s for p in pats) and "Deploy free" not in s:
            s = re.sub(r"\s+", " ", s)
            if s not in keep:
                keep.append(s[:300])
    return keep[-14:]


def req(port, method, path, headers=None, body=None, host="127.0.0.1", timeout=25):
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


def handshake(port, headers=None, host="127.0.0.1", timeout=25):
    """initialize -> (session headers) -> notifications/initialized -> tools/list."""
    r = req(port, "POST", "/mcp", headers, INIT, host=host, timeout=timeout)
    sid = r[2].get("mcp-session-id")
    sch = dict(headers or {})
    if sid:
        sch["Mcp-Session-Id"] = sid
    if r[0] == 200 and sid:
        req(port, "POST", "/mcp", sch, READY, host=host, timeout=timeout)
    return r, sch


def main():
    out("== mcp-server-motherduck 1.1.1 transport probe")
    out("date: %s +08  host: %s  non-loopback IP: %s" % (
        datetime.datetime.now().strftime("%Y-%m-%d %H:%M"), socket.gethostname(), NB))
    out("env: no motherduck_token; every segment runs --db-path :memory: --read-write (in-memory only)")
    total_acao = 0
    pts = []

    # ---------------- A. loopback default ----------------
    pts.append(3432)
    out("\n=== A. --transport http (default host 127.0.0.1, port 3432) ===")
    p, log = launch(3432, ["--transport", "http", "--port", "3432"])
    try:
        out("listen: " + listen_line(3432))
        for l in log_lines(log):
            out("log: " + l)
        r, sch = handshake(3432)
        show("POST /mcp initialize, no credentials", r, 260); total_acao += acao_count(r)
        r = req(3432, "POST", "/mcp", sch, TOOLS); total_acao += acao_count(r)
        tools = tools_from(r[3]) if r[0] == 200 else None
        out("tools/list -> %s tools=%s empty_desc=%s" % (
            r[0], len(tools) if tools is not None else None,
            sum(1 for t in (tools or []) if not (t.get("description") or "").strip())))
        if tools:
            out("    tools: " + ", ".join(t["name"] for t in tools))
        r = req(3432, "POST", "/mcp", sch, UNKNOWN)
        show("POST /mcp tools/call unknown tool", r, 220)
        r = req(3432, "POST", "/mcp", dict(sch, Host="rebind.evil.example:3432"), INIT)
        show("POST /mcp + Host rebind.evil.example:3432", r, 120); total_acao += acao_count(r)
        r = req(3432, "POST", "/mcp", dict(sch, Host="127.0.0.1.evil.example:3432"), INIT)
        show("POST /mcp + Host 127.0.0.1.evil.example:3432", r, 120); total_acao += acao_count(r)
        r = req(3432, "POST", "/mcp", dict(sch, Origin="http://evil.example"), INIT)
        show("POST /mcp + Origin http://evil.example", r, 120); total_acao += acao_count(r)
        r = req(3432, "POST", "/mcp", dict(sch, Origin="null"), INIT)
        show("POST /mcp + Origin null", r, 120); total_acao += acao_count(r)
        r = req(3432, "POST", "/mcp", dict(sch, Origin="http://localhost:3432"), INIT)
        show("POST /mcp + Origin http://localhost:3432 (same origin)", r, 140); total_acao += acao_count(r)
        r = req(3432, "OPTIONS", "/mcp", {"Origin": "http://evil.example", "Access-Control-Request-Method": "POST"})
        show("OPTIONS /mcp Origin http://evil.example + ACRM POST", r, 140); total_acao += acao_count(r)
        r = req(3432, "GET", "/mcp"); show("GET /mcp (Accept not SSE)", r, 120); total_acao += acao_count(r)
        r = req(3432, "GET", "/"); show("GET /", r, 120)
        r = req(3432, "POST", "/mcp", {"Authorization": "Bearer bogus"}, INIT)
        show("POST /mcp + Authorization: Bearer bogus", r, 120); total_acao += acao_count(r)
        if NB:
            r = req(3432, "POST", "/mcp", None, INIT, host=NB, timeout=5)
            out("POST /mcp via non-loopback IP %s -> %s %s" % (NB, r[0], r[1]))
    finally:
        stop(p, 3432)

    # ---------------- B. --host 0.0.0.0 ----------------
    pts.append(3433)
    out("\n=== B. --transport http --host 0.0.0.0 --port 3433 ===")
    p, log = launch(3433, ["--transport", "http", "--host", "0.0.0.0", "--port", "3433"])
    try:
        out("listen: " + listen_line(3433))
        for l in log_lines(log):
            out("log: " + l)
        if NB:
            r, sch = handshake(3433, host=NB)
            show("POST /mcp via LAN IP %s initialize, no credentials" % NB, r, 300); total_acao += acao_count(r)
            r = req(3433, "POST", "/mcp", sch, TOOLS, host=NB); total_acao += acao_count(r)
            tools = tools_from(r[3]) if r[0] == 200 else None
            out("tools/list -> %s tools=%s empty_desc=%s" % (
                r[0], len(tools) if tools is not None else None,
                sum(1 for t in (tools or []) if not (t.get("description") or "").strip())))
            if tools:
                out("    tools: " + ", ".join(t["name"] for t in tools))
            r = req(3433, "POST", "/mcp", dict(sch, Host="rebind.evil.example:3433"), INIT, host=NB)
            show("LAN IP + Host rebind.evil.example:3433", r, 120); total_acao += acao_count(r)
            r = req(3433, "POST", "/mcp", dict(sch, Host="localhost:3433"), INIT, host=NB)
            show("LAN IP + Host localhost:3433", r, 120); total_acao += acao_count(r)
            r = req(3433, "POST", "/mcp", dict(sch, Origin="http://evil.example"), INIT, host=NB)
            show("LAN IP + Origin http://evil.example", r, 120); total_acao += acao_count(r)
            r = req(3433, "POST", "/mcp", dict(sch, Origin="null"), INIT, host=NB)
            show("LAN IP + Origin null", r, 120); total_acao += acao_count(r)
            r = req(3433, "OPTIONS", "/mcp", {"Origin": "http://evil.example", "Access-Control-Request-Method": "POST"}, host=NB)
            show("LAN IP + OPTIONS /mcp Origin http://evil.example", r, 140); total_acao += acao_count(r)
        r = req(3433, "POST", "/mcp", None, INIT)
        show("loopback 127.0.0.1 Host:127.0.0.1:3433 initialize", r, 120); total_acao += acao_count(r)
    finally:
        stop(p, 3433)

    # ---------------- C. stateless loopback ----------------
    pts.append(3434)
    out("\n=== C. --transport http --stateless-http (loopback 3434) ===")
    p, log = launch(3434, ["--transport", "http", "--stateless-http", "--port", "3434"])
    try:
        out("listen: " + listen_line(3434))
        for l in log_lines(log):
            out("log: " + l)
        r, sch = handshake(3434)
        show("POST /mcp initialize (stateless), no credentials", r, 200); total_acao += acao_count(r)
        out("mcp-session-id returned: %s" % ("yes" if r[2].get("mcp-session-id") else "no"))
        r = req(3434, "POST", "/mcp", None, TOOLS)
        tools = tools_from(r[3]) if r[0] == 200 else None
        out("tools/list without session header -> %s tools=%s" % (r[0], len(tools) if tools is not None else None))
        r = req(3434, "POST", "/mcp", {"Origin": "http://evil.example"}, INIT)
        show("Origin http://evil.example", r, 120); total_acao += acao_count(r)
        r = req(3434, "POST", "/mcp", {"Host": "rebind.evil.example:3434"}, INIT)
        show("Host rebind.evil.example:3434", r, 120); total_acao += acao_count(r)
    finally:
        stop(p, 3434)

    # ---------------- D. env-only wildcard (Docker-style) ----------------
    pts.append(3435)
    out("\n=== D. env MCP_HOST=0.0.0.0 MCP_PORT=3435, --transport http (no --host flag) ===")
    p, log = launch(3435, ["--transport", "http"], {"MCP_HOST": "0.0.0.0", "MCP_PORT": "3435"})
    try:
        out("listen: " + listen_line(3435))
        for l in log_lines(log):
            out("log: " + l)
        if NB:
            r, sch = handshake(3435, host=NB)
            show("POST /mcp via LAN IP initialize, no credentials", r, 200); total_acao += acao_count(r)
            r = req(3435, "POST", "/mcp", sch, TOOLS, host=NB)
            tools = tools_from(r[3]) if r[0] == 200 else None
            out("tools/list -> %s tools=%s" % (r[0], len(tools) if tools is not None else None))
            r = req(3435, "POST", "/mcp", dict(sch, Origin="http://evil.example"), INIT, host=NB)
            show("LAN IP + Origin http://evil.example", r, 120); total_acao += acao_count(r)
    finally:
        stop(p, 3435)

    # ---------------- E. deprecated sse alias ----------------
    pts.append(3436)
    out("\n=== E. --transport sse --port 3436 (deprecated alias) ===")
    p, log = launch(3436, ["--transport", "sse", "--port", "3436"])
    try:
        out("listen: " + listen_line(3436))
        for l in log_lines(log):
            out("log: " + l)
        r, sch = handshake(3436)
        show("POST /mcp initialize", r, 140); total_acao += acao_count(r)
        r = req(3436, "GET", "/sse")
        show("GET /sse", r, 100)
    finally:
        stop(p, 3436)

    # ---------------- F. wildcard: SQL over the LAN with no credentials ----------------
    pts.append(3437)
    out("\n=== F. --host 0.0.0.0 --port 3437 --db-path :memory: : execute_query over the LAN, no credentials ===")
    p, log = launch(3437, ["--transport", "http", "--host", "0.0.0.0", "--port", "3437"])
    try:
        out("listen: " + listen_line(3437))
        if NB:
            r, sch = handshake(3437, host=NB)
            out("initialize -> %s" % r[0])
            r = req(3437, "POST", "/mcp", sch, Q1, host=NB, timeout=40)
            show("execute_query SELECT 42 AS answer", r, 500)
            r = req(3437, "POST", "/mcp", sch, Q2, host=NB, timeout=40)
            show("execute_query CREATE TABLE + INSERT + SELECT", r, 500)
    finally:
        stop(p, 3437)

    out("\ntotal Access-Control-* headers seen on responses: %d" % total_acao)
    s = subprocess.run(["ss", "-ltn"], capture_output=True, text=True).stdout.splitlines()
    out("residual listeners on %d-%d: %d" % (pts[0], pts[-1],
        sum(1 for l in s if any(re.search(r":%d\s" % pt, l) for pt in pts))))
    out("date: %s +08" % datetime.datetime.now().strftime("%Y-%m-%d %H:%M"))
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("wrote", OUT, len(lines), "lines")


if __name__ == "__main__":
    main()