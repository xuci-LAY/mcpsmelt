#!/usr/bin/env python3
"""Transport probe for mcp-atlassian 0.25.0 (PyPI, 268,735/week; github.com/sooperset/mcp-atlassian).

Why this exists: the ledger row is `clean` on stdio with dummy Atlassian env credentials (98 tools).
The package ships an HTTP mode: `--transport streamable-http` (or sse), `--host` documented
"(default: 0.0.0.0)", `--port` default 8000, streamable path default /mcp. Dependency: fastmcp>=3.4.7,<4
(3.4.17 resolved here) + mcp<2. This script boots the real CLI in three configurations and records
what the listener, the auth gate and the Host/Origin/CORS behaviour actually are:

  A. --transport streamable-http --port 3412 (no --host -> documented default 0.0.0.0)
     * LISTEN 0.0.0.0:3412, no warning about the all-interface bind
     * POST/GET/OPTIONS /mcp with no credential -> 401 {"error": "Authentication required: no
       Atlassian credentials were provided."} (UserTokenMiddleware rejects at the transport
       boundary before any fallback to the operator's env credentials; ALLOW_GLOBAL_CRED_FALLBACK off)
     * GET / -> 404; no Access-Control-* header on any response
     * Authorization: Bearer dummy -> 200 initialize (SSE, mcp-session-id), tools/list -> 98 tools
       (0 empty descriptions). The middleware extracts per-request Atlassian headers
       (Authorization: Bearer/Token/Basic, X-Atlassian-*-Token/-Url, X-Atlassian-Cloud-Id); token
       validity is checked upstream by Atlassian, not at initialize
     * Host rebind and Origin: http://evil.example / Origin: null are answered 200 on this bind:
       FastMCP 3.4.17 only turns its Host/Origin guard on by default for loopback binds
       (_resolve_host_origin_protection_for_run: "auto" if loopback else False)
     * reachable from the non-loopback IP with the same bearer header -> 200 initialize
  B. --transport streamable-http --host 127.0.0.1 --port 3413 (explicit loopback)
     * LISTEN 127.0.0.1:3413 only (non-loopback IP: connection refused)
     * FastMCP "auto" guard is on: Host: rebind.evil.example:3413 + bearer -> 421 Misdirected Request;
       Origin: http://evil.example -> 403 Forbidden Origin; Origin: null -> 403; loopback same-origin
       Origin -> 200; no credential -> 401 still
  C. ALLOW_GLOBAL_CRED_FALLBACK=true --transport streamable-http --port 3414 (all interfaces)
     * no credential -> 200 initialize + tools/list 98 tools: requests without a user header act with
       the operator's global env credentials. Because of that the Atlassian layer switches FastMCP to
       "auto" + a local-origin allowlist (_host_origin_defaults):
         loopback connection: Host rebind -> 421, Origin evil -> 403, Origin null -> 403,
           Origin http://localhost:3000 -> 200, Origin http://<non-loopback-ip>:3414 -> 403
         non-loopback IP connection: Host rebind -> 200 (auto mode checks Host only on loopback),
           Origin evil -> 403, Origin http://<non-loopback-ip>:3414 -> 403, no Origin -> 200
     * still no Access-Control-* response header anywhere
  (IGNORE_HEADER_AUTH=true takes the same branch in _host_origin_defaults: guard "auto" + no auth.)

Verdict: clean. The documented default bind is 0.0.0.0, but /mcp refuses unauthenticated requests at
the transport boundary (401, no header -> no session) and passes credentials per request; no CORS
headers; loopback binds get FastMCP's 421/403 guard; the 421/403 guard is off on the 0.0.0.0 bind
unless ALLOW_GLOBAL_CRED_FALLBACK / IGNORE_HEADER_AUTH is set (documented multi-user modes). Notes,
not an upstream report.

Prereqs (left in /tmp between shifts, not committed):
  uv venv /tmp/atlvenv && uv pip install --python /tmp/atlvenv/bin/python mcp-atlassian==0.25.0
Run: python3 findings/mcp-atlassian.guard.py   (writes findings/mcp-atlassian.transport.txt)
"""
import datetime, http.client, json, os, re, shutil, socket, subprocess, sys, time

BIN = os.environ.get("ATLASSIAN_BIN", "/tmp/atlvenv/bin/mcp-atlassian")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "mcp-atlassian.transport.txt")
INIT = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
    "protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "probe", "version": "0"}}})
TOOLS = json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}})
HDRS = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
BASE_ENV = {
    "JIRA_URL": "https://example.atlassian.net", "JIRA_USERNAME": "dummy@example.com", "JIRA_API_TOKEN": "dummy",
    "CONFLUENCE_URL": "https://example.atlassian.net/wiki", "CONFLUENCE_USERNAME": "dummy@example.com",
    "CONFLUENCE_API_TOKEN": "dummy",
}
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
    home = "/tmp/atlprobe_home_%d" % port
    shutil.rmtree(home, ignore_errors=True)
    os.makedirs(home, exist_ok=True)
    env = {"PATH": "/usr/local/bin:/usr/bin:/bin", "HOME": home}
    env.update(BASE_ENV)
    env.update(extra_env)
    log = open("/tmp/atl_probe_%d.log" % port, "w")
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
        if any(k in l for k in ("WARNING", "Warning", "Starting server", "ERROR", "Auth", "0.0.0.0")):
            k = re.sub(r"\s+", " ", l).strip()[:300]
            if "Working directory is" in k or "AuthlibDeprecationWarning" in k:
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


def tools_from(raw):
    m = re.search(r"data: (\{.*\})", raw or "")
    if not m:
        return None
    try:
        d = json.loads(m.group(1))
    except Exception:
        return None
    return d.get("result", {}).get("tools", [])


def session_tools(port, headers, host="127.0.0.1"):
    st, _, h, raw = req(port, "POST", "/mcp", headers, INIT, host=host)
    sid = h.get("mcp-session-id")
    if st != 200 or not sid:
        return st, None, None
    hh = dict(headers or {})
    hh["mcp-session-id"] = sid
    st2, _, _, raw2 = req(port, "POST", "/mcp", hh, TOOLS, host=host)
    return st, st2, tools_from(raw2)


BEARER = {"Authorization": "Bearer dummy"}


def main():
    out("== mcp-atlassian 0.25.0 transport probe")
    out("date: %s +08  host: %s  non-loopback IP: %s" % (
        datetime.datetime.now().strftime("%Y-%m-%d %H:%M"), socket.gethostname(), NB))

    # ---------------- A. documented default: --transport streamable-http (no --host) ----------------
    out("\n=== A. --transport streamable-http --port 3412  (no --host: CLI default 0.0.0.0) ===")
    p, log, _ = launch(["--transport", "streamable-http", "--port", "3412"], 3412, {})
    try:
        out("listen: " + listen_line(3412))
        for l in log_lines(log):
            out("log: " + l)
        show("GET /", req(3412, "GET", "/"))
        show("POST /mcp no credential", req(3412, "POST", "/mcp", None, INIT))
        show("GET /mcp no credential", req(3412, "GET", "/mcp"))
        show("OPTIONS /mcp no credential, Origin http://evil.example",
             req(3412, "OPTIONS", "/mcp", {"Origin": "http://evil.example", "Access-Control-Request-Method": "POST"}))
        show("POST /mcp Bearer dummy", req(3412, "POST", "/mcp", BEARER, INIT), 300)
        st, st2, tools = session_tools(3412, BEARER)
        out("session initialize=%s tools/list=%s tools=%s empty_desc=%s" % (
            st, st2, len(tools) if tools is not None else None,
            sum(1 for t in (tools or []) if not (t.get("description") or "").strip())))
        if tools:
            out("    first: " + ", ".join(t["name"] for t in tools[:6]))
        show("POST /mcp Host rebind.evil.example:3412 + Bearer",
             req(3412, "POST", "/mcp", dict(BEARER, Host="rebind.evil.example:3412"), INIT), 120)
        show("POST /mcp Origin http://evil.example + Bearer",
             req(3412, "POST", "/mcp", dict(BEARER, Origin="http://evil.example"), INIT), 120)
        show("POST /mcp Origin null + Bearer",
             req(3412, "POST", "/mcp", dict(BEARER, Origin="null"), INIT), 120)
        if NB:
            r = req(3412, "POST", "/mcp", dict(BEARER, Host="%s:3412" % NB), INIT, host=NB)
            show("POST /mcp via non-loopback IP %s + Bearer" % NB, r, 120)
            r = req(3412, "POST", "/mcp", None, INIT, host=NB)
            show("POST /mcp via non-loopback IP %s, no credential" % NB, r, 120)
    finally:
        stop(p, 3412)

    # ---------------- B. explicit loopback ----------------
    out("\n=== B. --transport streamable-http --host 127.0.0.1 --port 3413 ===")
    p, log, _ = launch(["--transport", "streamable-http", "--host", "127.0.0.1", "--port", "3413"], 3413, {})
    try:
        out("listen: " + listen_line(3413))
        if NB:
            r = req(3413, "POST", "/mcp", BEARER, INIT, host=NB, timeout=4)
            out("POST /mcp via non-loopback IP %s -> %s %s" % (NB, r[0], r[1]))
        show("POST /mcp Host rebind.evil.example:3413 + Bearer",
             req(3413, "POST", "/mcp", dict(BEARER, Host="rebind.evil.example:3413"), INIT), 160)
        show("POST /mcp Host 127.0.0.1.evil.example:3413 + Bearer",
             req(3413, "POST", "/mcp", dict(BEARER, Host="127.0.0.1.evil.example:3413"), INIT), 160)
        show("POST /mcp Origin http://evil.example + Bearer",
             req(3413, "POST", "/mcp", dict(BEARER, Origin="http://evil.example"), INIT), 160)
        show("POST /mcp Origin null + Bearer",
             req(3413, "POST", "/mcp", dict(BEARER, Origin="null"), INIT), 160)
        show("POST /mcp Origin http://localhost:3413 + Bearer",
             req(3413, "POST", "/mcp", dict(BEARER, Origin="http://localhost:3413"), INIT), 120)
        show("POST /mcp no credential", req(3413, "POST", "/mcp", None, INIT), 160)
    finally:
        stop(p, 3413)

    # ---------------- C. ALLOW_GLOBAL_CRED_FALLBACK=true on the all-interface bind ----------------
    out("\n=== C. ALLOW_GLOBAL_CRED_FALLBACK=true --transport streamable-http --port 3414 (all interfaces) ===")
    p, log, _ = launch(["--transport", "streamable-http", "--port", "3414"], 3414,
                       {"ALLOW_GLOBAL_CRED_FALLBACK": "true"})
    try:
        out("listen: " + listen_line(3414))
        show("POST /mcp no credential", req(3414, "POST", "/mcp", None, INIT), 200)
        st, st2, tools = session_tools(3414, None)
        out("no-credential session initialize=%s tools/list=%s tools=%s empty_desc=%s" % (
            st, st2, len(tools) if tools is not None else None,
            sum(1 for t in (tools or []) if not (t.get("description") or "").strip())))
        show("POST /mcp Origin http://evil.example, no credential",
             req(3414, "POST", "/mcp", {"Origin": "http://evil.example"}, INIT), 160)
        show("POST /mcp Origin null, no credential",
             req(3414, "POST", "/mcp", {"Origin": "null"}, INIT), 160)
        show("POST /mcp Origin http://localhost:3000, no credential",
             req(3414, "POST", "/mcp", {"Origin": "http://localhost:3000"}, INIT), 120)
        show("POST /mcp Host rebind.evil.example:3414 (loopback connection)",
             req(3414, "POST", "/mcp", {"Host": "rebind.evil.example:3414"}, INIT), 160)
        if NB:
            show("POST /mcp Origin http://%s:3414 (same-origin IP), loopback connection" % NB,
                 req(3414, "POST", "/mcp", {"Origin": "http://%s:3414" % NB}, INIT), 160)
            show("POST /mcp via non-loopback IP %s, no credential" % NB,
                 req(3414, "POST", "/mcp", {"Host": "%s:3414" % NB}, INIT, host=NB), 120)
            show("POST /mcp via non-loopback IP %s, Origin http://evil.example" % NB,
                 req(3414, "POST", "/mcp", {"Host": "%s:3414" % NB, "Origin": "http://evil.example"}, INIT, host=NB), 160)
            show("POST /mcp via non-loopback IP %s, Host rebind.evil.example:3414" % NB,
                 req(3414, "POST", "/mcp", {"Host": "rebind.evil.example:3414"}, INIT, host=NB), 160)
    finally:
        stop(p, 3414)

    out("\nresidual listeners on 3412-3414: %d" % sum(1 for _ in range(1) if any(
        re.search(r":%d\s" % pt, l) for l in subprocess.run(["ss", "-ltn"], capture_output=True, text=True).stdout.splitlines()
        for pt in (3412, 3413, 3414))))
    out("date: %s +08" % datetime.datetime.now().strftime("%Y-%m-%d %H:%M"))
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("wrote", OUT, len(lines), "lines")


if __name__ == "__main__":
    main()