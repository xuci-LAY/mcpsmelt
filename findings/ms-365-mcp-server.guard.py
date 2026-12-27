#!/usr/bin/env python3
"""Transport probe for @softeria/ms-365-mcp-server 0.208.1 (npm, 110,250/week; github.com/softeria/ms-365-mcp-server).

Why this exists: the ledger row is `clean` on stdio (started without Microsoft credentials). The
README documents a Streamable HTTP mode: `npx @softeria/ms-365-mcp-server --http [address]`
(format `[host:]port`, "Default: all interfaces on port 3000"), and "When running with --http,
the server requires OAuth authentication" (401 + WWW-Authenticate resource_metadata, OAuth
endpoints under /auth/*, /.well-known/oauth-authorization-server). The bundle shows the Host
header check and the loopback Origin guard are attached ONLY when `isLoopbackOnlyHttp()` is true
(the parsed --http host is a loopback name and no public URL is set). This script boots the real
binary in HTTP mode on all interfaces and on an explicit loopback host, and records:

  --http 3409 (no host -> documented default, app.listen(port) with no hostname)
    * LISTEN *:3409 (log: "Server listening on all interfaces ([::]:3409)"); no warning about the
      all-interface bind
    * GET / -> 200 "Microsoft 365 MCP Server is running"; GET /health -> 200 {"status":"ok","version":
      "0.208.1",...}; GET /.well-known/oauth-authorization-server and /.well-known/oauth-protected-resource
      -> 200 JSON; GET /mcp -> 405
    * POST /mcp with no Authorization -> 401 + WWW-Authenticate resource_metadata=...; same 401 when
      Host is rebound (rebind.evil.example:3409) or Origin is http://evil.example (no Host/Origin guard
      on the all-interface bind: those bytes are answered by the auth middleware, not a 403)
    * any non-JWT bearer string passes the middleware (`presence check only`): with
      `Authorization: Bearer bogus` initialize -> 200 and tools/list -> 196 tools (0 empty descriptions),
      also from the non-loopback IP and with a foreign Origin (no 403, ACAO fixed)
    * tools/call list-mail-folders with that bogus bearer -> the Graph call is refused and the response
      is a 401 challenge (writeHead override) + WWW-Authenticate "rejected by Microsoft Graph" whose
      body is a JSON-RPC result text carrying _meta.http_status 401 / error_code InvalidAuthenticationToken
    * a 3-part JWT whose exp is in the past -> 401 "The access token has expired"
    * CORS: every response (200, 401, 405, preflight) carries Access-Control-Allow-Origin:
      http://localhost:3000 (hard-coded default, MS365_MCP_CORS_ORIGIN overrides), Allow-Methods
      GET, POST, PUT, DELETE, OPTIONS, Allow-Headers incl. Authorization; OPTIONS /mcp -> 200 before auth
    * helmet headers on all responses (HSTS, X-Content-Type-Options, X-Frame-Options, CORP...)
  --http 127.0.0.1:3410 (explicit loopback)
    * LISTEN 127.0.0.1:3410 only -> non-loopback IP: connection refused
    * Host header allowlist active: Host rebind.evil.example:3410 -> 403 (on /health, before auth)
    * Origin allowlist active: Origin http://evil.example -> 403 {"error":{"code":-32000,
      "message":"Invalid Origin: ..."}} on /health, /mcp and OPTIONS (before the CORS middleware)
    * loopback Origin http://localhost:3410 -> passes; ACAO still the hard-coded http://localhost:3000
  --http 0.0.0.0:3411 (explicit wildcard): same shape as the default - no Host/Origin guard

Prereqs (left in /tmp between shifts, not committed):
  npm i --prefix /tmp/ms365inst @softeria/ms-365-mcp-server@0.208.1

Run: python3 findings/ms-365-mcp-server.guard.py   (writes findings/ms-365-mcp-server.transport.txt)
"""
import datetime, http.client, json, os, re, shutil, socket, subprocess, sys, time

BIN = os.environ.get("MS365_BIN", "/tmp/ms365inst/node_modules/.bin/ms-365-mcp-server")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ms-365-mcp-server.transport.txt")
INIT = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
    "protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "probe", "version": "0"}}})
TOOLS = json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}})
CALL = json.dumps({"jsonrpc": "2.0", "id": 3, "method": "tools/call",
                   "params": {"name": "list-mail-folders", "arguments": {}}})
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


def expired_jwt():
    import base64
    def b64(o):
        return base64.urlsafe_b64encode(json.dumps(o).encode()).rstrip(b"=").decode()
    return b64({"alg": "none", "typ": "JWT"}) + "." + b64({"exp": 1700000000, "aud": "probe"}) + ".sig"


def launch(args, port, home):
    """Start the binary with explicit `--http` argument text; wait for the listener."""
    shutil.rmtree(home, ignore_errors=True)
    os.makedirs(home, exist_ok=True)
    # keep NODE_EXTRA_CA_CERTS: with the VM proxy CA the Graph call is answered by Microsoft (401),
    # without it fetch fails before any HTTP status is seen
    env = dict(os.environ, HOME=home, PATH="/usr/local/bin:/usr/bin:/bin:" + os.path.dirname(BIN))
    log = open("/tmp/ms365_probe_%d.log" % port, "w")
    p = subprocess.Popen([BIN] + args, cwd=home, env=env, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
    for _ in range(60):
        time.sleep(0.25)
        s = subprocess.run(["ss", "-ltn"], capture_output=True, text=True).stdout
        if re.search(r":%d\s" % port, s):
            break
    time.sleep(0.8)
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
    for _ in range(20):
        time.sleep(0.2)
        s = subprocess.run(["ss", "-ltn"], capture_output=True, text=True).stdout
        if not re.search(r":%d\s" % port, s):
            break


def listen_line(port):
    s = subprocess.run(["ss", "-ltn"], capture_output=True, text=True).stdout
    return " | ".join(l.strip() for l in s.splitlines() if re.search(r":%d\s" % port, l)) or "(no listener)"


def server_log(home):
    path = os.path.join(home, ".ms-365-mcp-server", "logs", "mcp-server.log")
    if not os.path.exists(path):
        return []
    keep = []
    for l in open(path, encoding="utf-8", errors="replace"):
        if any(k in l for k in ("Server listening", "MCP endpoint", "OAuth", "WARN", "Warning", "warning", "Secrets Check", "read-only", "Mode")):
            keep.append(l.rstrip()[:260])
    return keep


def req(port, method, path, headers=None, body=None, host="127.0.0.1", timeout=15):
    """Raw HTTP request so Host can be overridden and bodies read verbatim."""
    h = dict(HDRS)
    if body is None:
        h.pop("Content-Type", None)
        h.pop("Accept", None)
    h.update(headers or {})
    conn = http.client.HTTPConnection(host, port, timeout=timeout)
    try:
        conn.putrequest(method, path, skip_host=True, skip_accept_encoding=True)
        hdrs = dict(h)
        hdrs.setdefault("Host", "%s:%d" % (host, port))
        for k, v in hdrs.items():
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


def summarize_headers(h):
    want = ["www-authenticate", "access-control-allow-origin", "access-control-allow-methods",
            "access-control-allow-headers", "ratelimit", "ratelimit-policy", "strict-transport-security",
            "x-content-type-options", "x-frame-options", "cross-origin-resource-policy", "content-type", "allow"]
    return "; ".join("%s=%s" % (k, h[k][:230]) for k in want if k in h)


def show(tag, res, body_chars=260):
    st, reason, h, raw = res
    n = len(raw) if raw is not None else 0
    out("%s -> %s %s [%d bytes]" % (tag, st, reason, n))
    hh = summarize_headers(h)
    if hh:
        out("    hdr: " + hh)
    if raw:
        out("    body: " + re.sub(r"\s+", " ", raw)[:body_chars])


def main():
    out("== ms-365-mcp-server 0.208.1 transport probe")
    out("date: %s +08  host: %s  non-loopback IP: %s" % (
        datetime.datetime.now().strftime("%Y-%m-%d %H:%M"), socket.gethostname(), NB))

    # ---------------- A. documented default: --http 3409 (all interfaces) ----------------
    out("\n=== A. --http 3409  (no host: documented default 'all interfaces on port 3000') ===")
    p, _, home = launch(["--http", "3409"], 3409, "/tmp/ms365home3409")
    try:
        out("listen: " + listen_line(3409))
        for l in server_log(home):
            out("log: " + l)
        show("GET /", req(3409, "GET", "/"))
        show("GET /health", req(3409, "GET", "/health"))
        st, _, _, raw = req(3409, "GET", "/.well-known/oauth-authorization-server")
        try:
            m = json.loads(raw)
            out("GET /.well-known/oauth-authorization-server -> %s keys=%s" % (st, list(m.keys())))
            out("    issuer=%s authorization_endpoint=%s token_endpoint=%s registration_endpoint=%s" % (
                m.get("issuer"), m.get("authorization_endpoint"), m.get("token_endpoint"), m.get("registration_endpoint")))
            out("    scopes_supported=%s" % (m.get("scopes_supported") or [])[:8])
        except Exception:
            show("GET /.well-known/oauth-authorization-server", (st, "", {}, raw))
        st, _, _, raw = req(3409, "GET", "/.well-known/oauth-protected-resource")
        try:
            m = json.loads(raw)
            out("GET /.well-known/oauth-protected-resource -> %s %s" % (st, json.dumps(m)[:360]))
        except Exception:
            show("GET /.well-known/oauth-protected-resource", (st, "", {}, raw))
        show("GET /mcp", req(3409, "GET", "/mcp"))
        show("OPTIONS /mcp (Origin http://evil.example, ACRM POST, ACRH authorization,content-type)",
             req(3409, "OPTIONS", "/mcp", headers={"Origin": "http://evil.example",
                 "Access-Control-Request-Method": "POST", "Access-Control-Request-Headers": "authorization,content-type"}))
        show("POST /mcp no Authorization", req(3409, "POST", "/mcp", body=INIT))
        show("POST /mcp no Authorization, Origin http://evil.example",
             req(3409, "POST", "/mcp", headers={"Origin": "http://evil.example"}, body=INIT))
        show("POST /mcp no Authorization, Host rebind.evil.example:3409",
             req(3409, "POST", "/mcp", headers={"Host": "rebind.evil.example:3409"}, body=INIT))
        out("-- presence check: any non-JWT bearer string passes the middleware --")
        show("POST /mcp Bearer bogus", req(3409, "POST", "/mcp", headers={"Authorization": "Bearer bogus"}, body=INIT), 200)
        st, _, h, raw = req(3409, "POST", "/mcp", headers={"Origin": "http://evil.example", "Authorization": "Bearer bogus"}, body=INIT)
        try:
            r = json.loads(raw)["result"]
            out("POST /mcp Bearer bogus + Origin http://evil.example -> %s ACAO=%s serverInfo=%s" % (
                st, h.get("access-control-allow-origin"), json.dumps(r.get("serverInfo"))))
        except Exception:
            show("POST /mcp Bearer bogus + Origin http://evil.example", (st, "", h, raw))
        if NB:
            st, _, h, raw = req(3409, "POST", "/mcp", headers={"Authorization": "Bearer bogus"}, body=INIT, host=NB)
            try:
                r = json.loads(raw)["result"]
                out("POST /mcp Bearer bogus via non-loopback %s:3409 -> %s ACAO=%s serverInfo=%s protocol=%s" % (
                    NB, st, h.get("access-control-allow-origin"), json.dumps(r.get("serverInfo")), r.get("protocolVersion")))
            except Exception:
                show("POST /mcp Bearer bogus via non-loopback %s" % NB, (st, "", h, raw))
        st, _, h, raw = req(3409, "POST", "/mcp", headers={"Authorization": "Bearer bogus"}, body=TOOLS)
        try:
            ts = json.loads(raw)["result"]["tools"]
            out("POST /mcp Bearer bogus tools/list -> %s tools=%d empty_desc=%d first=%s" % (
                st, len(ts), sum(1 for t in ts if not (t.get("description") or "").strip()), [t["name"] for t in ts[:6]]))
        except Exception:
            show("tools/list", (st, "", h, raw))
        show("POST /mcp Bearer bogus tools/call list-mail-folders (Graph answers 401)", req(3409, "POST", "/mcp", headers={"Authorization": "Bearer bogus"}, body=CALL), 420)
        st, _, h, raw = req(3409, "POST", "/mcp", headers={"Authorization": "Bearer " + expired_jwt()}, body=INIT)
        out("POST /mcp expired exp JWT -> %s hdr: %s body: %s" % (st, summarize_headers(h), re.sub(r"\s+", " ", raw)[:180]))
        show("POST /register (DCR default off)", req(3409, "POST", "/register", body=json.dumps({"client_name": "probe", "redirect_uris": ["http://localhost:1/cb"]})), 300)
        show("GET /authorize?response_type=code&client_id=probe&redirect_uri=http%3A%2F%2Flocalhost%3A1%2Fcb&state=x (no follow)", req(3409, "GET", "/authorize?response_type=code&client_id=probe&redirect_uri=http%3A%2F%2Flocalhost%3A1%2Fcb&state=x", timeout=25), 160)
        show("POST /token grant_type=authorization_code bogus", req(3409, "POST", "/token", headers={"Content-Type": "application/x-www-form-urlencoded"}, body="grant_type=authorization_code&code=bogus&redirect_uri=http%3A%2F%2Flocalhost%3A1%2Fcb&client_id=probe", timeout=25), 240)
    finally:
        stop(p, 3409)

    # ---------------- B. explicit loopback: --http 127.0.0.1:3410 ----------------
    out("\n=== B. --http 127.0.0.1:3410  (explicit loopback host) ===")
    p, _, home = launch(["--http", "127.0.0.1:3410"], 3410, "/tmp/ms365home3410")
    try:
        out("listen: " + listen_line(3410))
        for l in server_log(home):
            out("log: " + l)
        if NB:
            st, reason, _, _ = req(3410, "GET", "/health", host=NB, timeout=5)
            out("GET /health via non-loopback %s:3410 -> %s %s" % (NB, st, reason))
        show("GET /health Host localhost:3410", req(3410, "GET", "/health", headers={"Host": "localhost:3410"}))
        show("GET /health Host rebind.evil.example:3410", req(3410, "GET", "/health", headers={"Host": "rebind.evil.example:3410"}))
        show("GET /health Host 127.0.0.1.evil.example:3410", req(3410, "GET", "/health", headers={"Host": "127.0.0.1.evil.example:3410"}))
        show("GET /health Origin http://evil.example", req(3410, "GET", "/health", headers={"Origin": "http://evil.example"}))
        show("GET /health Origin http://localhost.evil.example", req(3410, "GET", "/health", headers={"Origin": "http://localhost.evil.example"}))
        show("GET /health Origin null", req(3410, "GET", "/health", headers={"Origin": "null"}))
        show("GET /health Origin http://localhost:3410", req(3410, "GET", "/health", headers={"Origin": "http://localhost:3410"}))
        show("OPTIONS /mcp Origin http://evil.example", req(3410, "OPTIONS", "/mcp", headers={"Origin": "http://evil.example", "Access-Control-Request-Method": "POST"}))
        show("OPTIONS /mcp Origin http://localhost:3410", req(3410, "OPTIONS", "/mcp", headers={"Origin": "http://localhost:3410", "Access-Control-Request-Method": "POST", "Access-Control-Request-Headers": "authorization,content-type"}))
        show("POST /mcp no Authorization (loopback Origin)", req(3410, "POST", "/mcp", headers={"Origin": "http://localhost:3410"}, body=INIT))
        show("POST /mcp Bearer bogus + Origin http://evil.example", req(3410, "POST", "/mcp", headers={"Origin": "http://evil.example", "Authorization": "Bearer bogus"}, body=INIT))
        show("POST /mcp Bearer bogus + Host rebind.evil.example:3410", req(3410, "POST", "/mcp", headers={"Host": "rebind.evil.example:3410", "Authorization": "Bearer bogus"}, body=INIT))
        st, _, h, raw = req(3410, "POST", "/mcp", headers={"Origin": "http://localhost:3410", "Authorization": "Bearer bogus"}, body=INIT)
        try:
            r = json.loads(raw)["result"]
            out("POST /mcp Bearer bogus + Origin http://localhost:3410 -> %s ACAO=%s serverInfo=%s" % (st, h.get("access-control-allow-origin"), json.dumps(r.get("serverInfo"))))
        except Exception:
            show("POST /mcp Bearer bogus + loopback Origin", (st, "", h, raw))
        st, _, _, raw = req(3410, "POST", "/mcp", headers={"Origin": "http://localhost:3410", "Authorization": "Bearer bogus"}, body=TOOLS)
        try:
            out("POST /mcp Bearer bogus tools/list (loopback Origin) -> %s tools=%d" % (st, len(json.loads(raw)["result"]["tools"])))
        except Exception:
            pass
    finally:
        stop(p, 3410)

    # ---------------- C. explicit wildcard: --http 0.0.0.0:3411 ----------------
    out("\n=== C. --http 0.0.0.0:3411  (explicit wildcard) ===")
    p, _, home = launch(["--http", "0.0.0.0:3411"], 3411, "/tmp/ms365home3411")
    try:
        out("listen: " + listen_line(3411))
        show("GET /health Host rebind.evil.example:3411", req(3411, "GET", "/health", headers={"Host": "rebind.evil.example:3411"}), 140)
        show("GET /health Origin http://evil.example", req(3411, "GET", "/health", headers={"Origin": "http://evil.example"}), 140)
        if NB:
            st, _, h, raw = req(3411, "GET", "/health", host=NB, timeout=5)
            out("GET /health via non-loopback %s:3411 -> %s %s" % (NB, st, raw[:120]))
    finally:
        stop(p, 3411)

    tail = subprocess.run(["ss", "-ltn"], capture_output=True, text=True).stdout
    left = [l.strip() for l in tail.splitlines() if re.search(r":34(09|10|11)\s", l)]
    out("\nresidual listeners on 3409-3411: %d" % len(left))
    out("date: %s +08" % datetime.datetime.now().strftime("%Y-%m-%d %H:%M"))
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    out("wrote " + OUT + " (%d lines)" % (len(lines) + 1))


if __name__ == "__main__":
    main()