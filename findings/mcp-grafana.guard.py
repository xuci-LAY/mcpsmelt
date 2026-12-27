#!/usr/bin/env python3
"""Transport probe for mcp-grafana 2.10.0 (PyPI wheel wrapping a Go binary; 190,978/week;
github.com/grafana/mcp-grafana).

Why this exists: the ledger row is `clean` on stdio ("starts without a Grafana URL", 88 tools at the
time; 89 in 2.10.0). The binary ships an HTTP mode: `-transport streamable-http|sse`, `-address`
(default "localhost:8000" -> loopback), `-allowed-hosts` ("Defaults to loopback variants of
--address"), `-allowed-origins` ("Empty (the default) rejects any request that carries an Origin
header"), `-server-auth-token` / MCP_GRAFANA_SERVER_TOKEN, `-allowed-hosts`, `-allowed-origins`.
This script boots the real binary in four configurations and records what the listener, the auth
gate and the Host/Origin/CORS behaviour actually are:

  A. -transport streamable-http -address 127.0.0.1:3415 (no token, no Grafana URL)
     * LISTEN 127.0.0.1:3415; log WARN "No caller authentication configured. The server is bound to
       a loopback address, so only local processes can reach it. Set --server-auth-token ..."
     * non-loopback IP connection refused
     * POST /mcp (no credential, no Origin) -> 200 application/json initialize (mcp-grafana v2.10.0,
       protocol 2025-06-18) + tools/list 89 tools, 0 empty descriptions; unknown tool -> JSON-RPC
       error -32602 `unknown tool "nope_nope"`; GET /mcp -> 405; GET /healthz -> 200 "ok"
     * Host: rebind.evil.example:3415 -> 403 "forbidden: host not allowed"
     * any Origin header -> 403 "forbidden: origin not allowed" (http://evil.example, null, even
       http://localhost:3000: the default allowlist is empty)
     * no Access-Control-* header anywhere; OPTIONS /mcp -> 405 Allow: POST (foreign Origin -> 403)
  B. -transport streamable-http -address 0.0.0.0:3416 (no token)
     * LISTEN *:3416; log ERROR "SECURITY: serving on a non-loopback address with NO caller
       authentication. Anyone who can reach this address can invoke MCP tools ... This will become a
       startup error in a future release: set --server-auth-token ..."
     * the Host allowlist is still the loopback variants of --address, so a request via the
       non-loopback IP with its real Host header -> 403 "forbidden: host not allowed" (also /healthz);
       the same request with a spoofed `Host: localhost:3416` -> 200 initialize (any Host-checking
       server behaves this way; browsers cannot forge Host, so DNS rebinding is still blocked)
     * Host rebind -> 403; Origin http://evil.example -> 403
  C. -transport streamable-http -address 0.0.0.0:3417 -server-auth-token s3cret
     * listen *:3417; log "Caller authentication enabled: requests must present a valid bearer token"
     * loopback: POST /mcp no token -> 401 `unauthorized: missing bearer token` + WWW-Authenticate:
       Bearer; wrong token -> 401; right token -> 200; GET /healthz -> 200 without a token;
       GET /metrics -> 404 (not enabled); OPTIONS /mcp -> 405 Allow: POST
     * non-loopback IP with default allowed-hosts -> 403 host not allowed before the token check
  D. -transport streamable-http -address 0.0.0.0:3418 -server-auth-token s3cret
     -allowed-hosts "localhost,127.0.0.1,<non-loopback IP>:3418"
     * non-loopback IP no token -> 401 + WWW-Authenticate: Bearer; with the token -> 200 initialize;
       with the token + Origin http://evil.example -> 403 origin not allowed

Verdict: clean. The default bind is loopback, the default Origin allowlist is empty (any Origin is
refused), the Host allowlist defaults to loopback variants of --address, the non-loopback bind logs
an ERROR-level SECURITY warning and a bearer token can be required with one flag; no CORS headers are
ever emitted. Notes, not an upstream report.

Prereqs (left in /tmp between shifts, not committed):
  uv venv /tmp/grfvenv && uv pip install --python /tmp/grfvenv/bin/python mcp-grafana==2.10.0
Run: python3 findings/mcp-grafana.guard.py   (writes findings/mcp-grafana.transport.txt)
"""
import datetime, http.client, json, os, re, shutil, socket, subprocess, sys, time

BIN = os.environ.get("GRAFANA_BIN", "/tmp/grfvenv/bin/mcp-grafana")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "mcp-grafana.transport.txt")
INIT = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
    "protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "probe", "version": "0"}}})
TOOLS = json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}})
UNKNOWN = json.dumps({"jsonrpc": "2.0", "id": 3, "method": "tools/call",
                      "params": {"name": "nope_nope", "arguments": {}}})
HDRS = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
BASE_ENV = {"DO_NOT_TRACK": "1", "GRAFANA_USAGE_STATS": "disabled"}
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


def launch(args, port, extra_env):
    home = "/tmp/grfprobe_home_%d" % port
    shutil.rmtree(home, ignore_errors=True)
    os.makedirs(home, exist_ok=True)
    env = {"PATH": "/usr/local/bin:/usr/bin:/bin", "HOME": home}
    env.update(BASE_ENV)
    env.update(extra_env)
    log = open("/tmp/grf_probe_%d.log" % port, "w")
    p = subprocess.Popen([BIN] + args, cwd=home, env=env, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
    for _ in range(60):
        time.sleep(0.25)
        s = subprocess.run(["ss", "-ltn"], capture_output=True, text=True).stdout
        if re.search(r":%d\s" % port, s):
            break
    time.sleep(1.0)
    return p, log.name, home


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


def log_lines(path):
    keep = []
    if not os.path.exists(path):
        return keep
    for l in open(path, encoding="utf-8", errors="replace"):
        if any(k in l for k in ("WARN", "ERROR", "SECURITY", "authentication", "Starting Grafana")):
            k = re.sub(r"^time=\S+ ", "", l)
            k = re.sub(r"\s+", " ", k).strip()[:420]
            if "GRAFANA_ORG_ID" in k:
                continue
            keep.append(k)
    return keep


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
            "www-authenticate", "mcp-session-id", "content-type", "allow", "x-content-type-options"]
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
    try:
        return json.loads(raw)
    except Exception:
        m = re.search(r"data: (\{.*\})", raw or "")
        if m:
            try:
                return json.loads(m.group(1))
            except Exception:
                return None
    return None


def tools_from(raw):
    d = jsonrpc(raw)
    if not d:
        return None
    return d.get("result", {}).get("tools")


def count_acao(res):
    return sum(1 for k in res[2] if k.startswith("access-control-"))


def main():
    out("== mcp-grafana 2.10.0 transport probe (Go binary inside the PyPI wheel)")
    out("date: %s +08  host: %s  non-loopback IP: %s" % (
        datetime.datetime.now().strftime("%Y-%m-%d %H:%M"), socket.gethostname(), NB))
    out("env: no GRAFANA_URL / token set (starts without a Grafana URL)")

    # ---------------- A. loopback bind, no caller auth ----------------
    out("\n=== A. -transport streamable-http -address 127.0.0.1:3415 (no token) ===")
    p, log, _ = launch(["-transport", "streamable-http", "-address", "127.0.0.1:3415"], 3415, {})
    try:
        out("listen: " + listen_line(3415))
        for l in log_lines(log):
            out("log: " + l)
        show("GET /healthz", req(3415, "GET", "/healthz"))
        show("POST /mcp no credential, no Origin", req(3415, "POST", "/mcp", None, INIT), 200)
        st, _, _, raw2 = req(3415, "POST", "/mcp", None, TOOLS)
        tools = tools_from(raw2) if st == 200 else None
        out("tools/list -> %s tools=%s empty_desc=%s" % (
            st, len(tools) if tools is not None else None,
            sum(1 for t in (tools or []) if not (t.get("description") or "").strip())))
        if tools:
            out("    first: " + ", ".join(t["name"] for t in tools[:6]))
        show("POST /mcp tools/call unknown tool", req(3415, "POST", "/mcp", None, UNKNOWN), 200)
        show("GET /mcp", req(3415, "GET", "/mcp"), 160)
        show("OPTIONS /mcp (no Origin)", req(3415, "OPTIONS", "/mcp"), 160)
        show("POST /mcp Host rebind.evil.example:3415",
             req(3415, "POST", "/mcp", {"Host": "rebind.evil.example:3415"}, INIT), 160)
        show("POST /mcp Host 127.0.0.1.evil.example:3415",
             req(3415, "POST", "/mcp", {"Host": "127.0.0.1.evil.example:3415"}, INIT), 160)
        show("POST /mcp Origin http://evil.example",
             req(3415, "POST", "/mcp", {"Origin": "http://evil.example"}, INIT), 160)
        show("POST /mcp Origin null",
             req(3415, "POST", "/mcp", {"Origin": "null"}, INIT), 160)
        show("POST /mcp Origin http://localhost:3000 (default allowlist is empty)",
             req(3415, "POST", "/mcp", {"Origin": "http://localhost:3000"}, INIT), 160)
        show("OPTIONS /mcp Origin http://evil.example + ACRM POST",
             req(3415, "OPTIONS", "/mcp", {"Origin": "http://evil.example", "Access-Control-Request-Method": "POST"}), 160)
        if NB:
            r = req(3415, "POST", "/mcp", None, INIT, host=NB, timeout=4)
            out("POST /mcp via non-loopback IP %s -> %s %s" % (NB, r[0], r[1]))
            r = req(3415, "GET", "/healthz", None, None, host=NB, timeout=4)
            out("GET /healthz via non-loopback IP %s -> %s %s" % (NB, r[0], r[1]))
    finally:
        stop(p, 3415)

    # ---------------- B. all-interface bind, no token ----------------
    out("\n=== B. -transport streamable-http -address 0.0.0.0:3416 (no token) ===")
    p, log, _ = launch(["-transport", "streamable-http", "-address", "0.0.0.0:3416"], 3416, {})
    try:
        out("listen: " + listen_line(3416))
        for l in log_lines(log):
            out("log: " + l)
        show("POST /mcp loopback connection, Host 127.0.0.1:3416", req(3416, "POST", "/mcp", None, INIT), 120)
        show("POST /mcp Host rebind.evil.example:3416",
             req(3416, "POST", "/mcp", {"Host": "rebind.evil.example:3416"}, INIT), 160)
        show("POST /mcp Origin http://evil.example (loopback connection)",
             req(3416, "POST", "/mcp", {"Origin": "http://evil.example"}, INIT), 160)
        if NB:
            show("POST /mcp via non-loopback IP %s (real Host header)" % NB,
                 req(3416, "POST", "/mcp", None, INIT, host=NB), 160)
            show("POST /mcp via non-loopback IP %s with spoofed Host localhost:3416" % NB,
                 req(3416, "POST", "/mcp", {"Host": "localhost:3416"}, INIT, host=NB), 160)
            show("POST /mcp via non-loopback IP %s with spoofed Host localhost:3416 + Origin evil" % NB,
                 req(3416, "POST", "/mcp", {"Host": "localhost:3416", "Origin": "http://evil.example"}, INIT, host=NB), 160)
            show("GET /healthz via non-loopback IP %s (real Host header)" % NB,
                 req(3416, "GET", "/healthz", None, None, host=NB), 120)
    finally:
        stop(p, 3416)

    # ---------------- C. all-interface bind + server auth token ----------------
    out("\n=== C. -transport streamable-http -address 0.0.0.0:3417 -server-auth-token s3cret ===")
    p, log, _ = launch(["-transport", "streamable-http", "-address", "0.0.0.0:3417",
                        "-server-auth-token", "s3cret"], 3417, {})
    try:
        out("listen: " + listen_line(3417))
        for l in log_lines(log):
            out("log: " + l)
        show("POST /mcp no token (loopback connection)", req(3417, "POST", "/mcp", None, INIT), 200)
        show("POST /mcp wrong token Bearer wrong",
             req(3417, "POST", "/mcp", {"Authorization": "Bearer wrong"}, INIT), 160)
        show("POST /mcp Bearer s3cret",
             req(3417, "POST", "/mcp", {"Authorization": "Bearer s3cret"}, INIT), 120)
        show("GET /healthz no token", req(3417, "GET", "/healthz"), 80)
        show("GET /metrics no token", req(3417, "GET", "/metrics"), 80)
        show("OPTIONS /mcp no token", req(3417, "OPTIONS", "/mcp"), 160)
        if NB:
            show("POST /mcp via non-loopback IP %s (default allowed-hosts)" % NB,
                 req(3417, "POST", "/mcp", None, INIT, host=NB), 160)
            show("POST /mcp via non-loopback IP %s with token (default allowed-hosts)" % NB,
                 req(3417, "POST", "/mcp", {"Authorization": "Bearer s3cret"}, INIT, host=NB), 160)
    finally:
        stop(p, 3417)

    # ---------------- D. all-interface bind + token + allowed-hosts incl. LAN IP ----------------
    if NB:
        out("\n=== D. -address 0.0.0.0:3418 -server-auth-token s3cret -allowed-hosts localhost,127.0.0.1,%s:3418 ===" % NB)
        p, log, _ = launch(["-transport", "streamable-http", "-address", "0.0.0.0:3418",
                            "-server-auth-token", "s3cret",
                            "-allowed-hosts", "localhost,127.0.0.1,%s:3418" % NB], 3418, {})
        try:
            out("listen: " + listen_line(3418))
            for l in log_lines(log):
                out("log: " + l)
            show("POST /mcp via non-loopback IP %s, no token" % NB,
                 req(3418, "POST", "/mcp", None, INIT, host=NB), 200)
            show("POST /mcp via non-loopback IP %s, Bearer s3cret" % NB,
                 req(3418, "POST", "/mcp", {"Authorization": "Bearer s3cret"}, INIT, host=NB), 120)
            show("POST /mcp via non-loopback IP %s, Bearer s3cret + Origin http://evil.example" % NB,
                 req(3418, "POST", "/mcp", {"Authorization": "Bearer s3cret", "Origin": "http://evil.example"}, INIT, host=NB), 160)
            show("POST /mcp via non-loopback IP %s, Bearer s3cret + spoofed Host rebind.evil.example:3418" % NB,
                 req(3418, "POST", "/mcp", {"Authorization": "Bearer s3cret", "Host": "rebind.evil.example:3418"}, INIT, host=NB), 160)
        finally:
            stop(p, 3418)

    out("\nresidual listeners on 3415-3418: %d" % (1 if any(
        re.search(r":%d\s" % pt, l) for l in subprocess.run(["ss", "-ltn"], capture_output=True, text=True).stdout.splitlines()
        for pt in (3415, 3416, 3417, 3418)) else 0))
    out("date: %s +08" % datetime.datetime.now().strftime("%Y-%m-%d %H:%M"))
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("wrote", OUT, len(lines), "lines")


if __name__ == "__main__":
    main()