#!/usr/bin/env python3
"""Transport probe for excel-mcp-server 2.6.1 (PyPI, 41,531/wk; github.com/haris-musa/excel-mcp-server).

Ledger row: clean over stdio (excel-mcp-server stdio, tools; started without Excel files present).
2.6.1 also ships `excel-mcp-server streamable-http`: --host (default 127.0.0.1), --port (default
8017), --allow-dir (default ./excel_files for HTTP), --read-only, --allow-unauthenticated, and
EXCEL_MCP_AUTH_TOKEN. excel_mcp/cli.py + server/http.py:

  * LOOPBACK_HOSTS = {"127.0.0.1", "localhost", "::1"}; a --host outside that set without
    EXCEL_MCP_AUTH_TOKEN (and without --allow-unauthenticated) -> exit "Refusing to listen on
    <host> without authentication. Set EXCEL_MCP_AUTH_TOKEN, or pass --allow-unauthenticated..."
  * token set -> BearerTokenMiddleware on every HTTP scope: scheme must be "bearer",
    hmac.compare_digest(credentials, token) else 401 {"error":"unauthorized"} + WWW-Authenticate: Bearer.
  * server.streamable_http_app(host=host) = MCP Python SDK streamable HTTP app; the SDK turns on DNS
    rebinding protection (Host allowlist -> 421) only for hosts its transport-security knows
    (127.0.0.1 / localhost / ::1); the comment in http.py says other loopbacks (127.0.0.2) and public
    hosts get no such guard and therefore need a token.
  * default HTTP --allow-dir is ./excel_files (cwd-relative), created on startup.

Probe layout (VM non-loopback IP 169.254.x.x; ports 3510-3515):
  A. 3510 default loopback, no token: headers, initialize, tools/list, Host rebind, Origin, OPTIONS,
     non-loopback connect refused
  B. 3511 0.0.0.0 without token -> startup refusal; 127.0.0.2 without token -> refusal;
     empty EXCEL_MCP_AUTH_TOKEN -> refusal
  C. 3511 0.0.0.0 --allow-unauthenticated: LAN IP request, Host rebind, Origin
  D. 3512 0.0.0.0 + EXCEL_MCP_AUTH_TOKEN=sekret: 401 none / 401 wrong / 200 right, LAN IP 401,
     OPTIONS with/without Origin, 401 body + WWW-Authenticate
  E. stdio mode stderr warning ("any Excel file on this computer can be opened")

Prereqs: uv venv /tmp/ex200 && uv pip install --python /tmp/ex200/bin/python excel-mcp-server==2.6.1
Run: python3 findings/excel-mcp-server.guard.py   (writes findings/excel-mcp-server.transport.txt)
"""
import datetime, http.client, json, os, socket, subprocess, time

BIN = os.environ.get("EXCEL_MCP_BIN", "/tmp/ex200/bin/excel-mcp-server")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "excel-mcp-server.transport.txt")
TOKEN = "sekret"
INIT = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
    "protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "probe", "version": "0"}}})
INITED = json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"})
TOOLS = json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}})
HDRS = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
XL = "/tmp/ex200/xl"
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
        return ""


IP = nonloopback()
AUTH = {b"authorization"}


def wait(port, host="127.0.0.1", t=40):
    end = time.time() + t
    while time.time() < end:
        try:
            socket.create_connection((host, port), 0.4).close()
            return True
        except OSError:
            time.sleep(0.3)
    return False


def listen(port):
    r = subprocess.run(["ss", "-ltnp"], capture_output=True, text=True).stdout
    return [l.split()[3] for l in r.splitlines() if (":%d " % port) in l or l.rstrip().endswith(":%d" % port)]


def req(port, method, path, hdrs=None, body=None, host="127.0.0.1", timeout=25):
    c = http.client.HTTPConnection(host, port, timeout=timeout)
    h = dict(hdrs or {})
    if body is not None and isinstance(body, str):
        body = body.encode()
    c.request(method, path, body=body, headers=h)
    r = c.getresponse()
    data = r.read().decode("utf8", "replace")
    hd = {k.lower(): v for k, v in r.getheaders()}
    c.close()
    return r.status, hd, data


def brief(t, n=200):
    t = " ".join((t or "").split())
    return t[:n]


def show(label, res, keep=("mcp-session-id", "www-authenticate", "access-control-allow-origin",
                         "content-type", "allow", "server")):
    st, hd, data = res
    picked = {k: hd[k] for k in keep if k in hd}
    out("  %-62s %s %s | %s" % (label, st, picked, brief(data, 150)))


def sse_payload(txt):
    for ln in (txt or "").splitlines():
        if ln.startswith("data:"):
            try:
                return json.loads(ln[5:].strip())
            except Exception:
                pass
    try:
        return json.loads(txt)
    except Exception:
        return None


def start(args, env_extra=None, port=0, host="127.0.0.1", wait_for=40):
    env = {"PATH": "/usr/local/bin:/usr/bin:/bin", "HOME": "/tmp", "EXCEL_FILES_PATH": ""}
    env.update(env_extra or {})
    p = subprocess.Popen([BIN] + args, cwd="/tmp", env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    ok = wait(port, host, wait_for) if port else True
    return p, ok


def stop(p):
    if p.poll() is None:
        p.terminate()
        try:
            p.wait(5)
        except Exception:
            p.kill()


def run_or_exit(label, args, env_extra=None, t=8):
    env = {"PATH": "/usr/local/bin:/usr/bin:/bin", "HOME": "/tmp"}
    env.update(env_extra or {})
    try:
        r = subprocess.run([BIN] + args, cwd="/tmp", env=env, capture_output=True, text=True, timeout=t)
        m = brief((r.stdout or "") + " " + (r.stderr or ""), 220)
        out("  %-58s rc=%s  %s" % (label, r.returncode, m))
    except subprocess.TimeoutExpired as ex:
        m = brief((ex.stdout or b"").decode("utf8", "replace") if isinstance(ex.stdout, bytes) else (ex.stdout or ""), 200)
        out("  %-58s TIMEOUT(%ss, still running)  %s" % (label, t, m))


def main():
    os.makedirs(XL, exist_ok=True)
    out("excel-mcp-server transport probe  %s  IP=%s" % (datetime.datetime.now().strftime("%Y-%m-%d %H:%M %z"), IP))
    out(subprocess.run([BIN, "--version"], capture_output=True, text=True).stdout.strip())
    out("")

    # ------------------------------------------------------------------ A
    out("== A. 3510 default: streamable-http (host 127.0.0.1, no token)")
    p, ok = start(["streamable-http", "--port", "3510", "--allow-dir", XL], port=3510)
    out("  started=%s listen=%s" % (ok, listen(3510)))
    if ok:
        out("  GET /mcp (no body)"); show("GET /mcp", req(3510, "GET", "/mcp", {"Accept": "text/event-stream"}), keep=("content-type",))
        show("POST /mcp initialize (no Origin)", req(3510, "POST", "/mcp", HDRS, INIT))
        st, hd, data = req(3510, "POST", "/mcp", HDRS, INIT)
        sid = hd.get("mcp-session-id")
        if sid:
            H = dict(HDRS, **{"Mcp-Session-Id": sid})
            req(3510, "POST", "/mcp", H, INITED)
            st2, hd2, d2 = req(3510, "POST", "/mcp", H, TOOLS)
            j = sse_payload(d2) or {}
            names = [t.get("name") for t in ((j.get("result") or {}).get("tools") or [])]
            out("  tools/list -> %s tools: %s" % (len(names), ", ".join(names[:30])))
            show("POST tools/list with Host: rebind.evil:3510", req(3510, "POST", "/mcp", dict(H, Host="rebind.evil:3510"), TOOLS), keep=("content-type",))
            show("POST tools/list with Origin: http://evil.example", req(3510, "POST", "/mcp", dict(H, Origin="http://evil.example"), TOOLS), keep=("content-type", "access-control-allow-origin"))
            show("POST initialize text/plain body", req(3510, "POST", "/mcp", {"Content-Type": "text/plain", "Accept": "application/json, text/event-stream"}, INIT), keep=("content-type",))
            show("OPTIONS /mcp Origin evil + Access-Control-Request-Method POST", req(3510, "OPTIONS", "/mcp", {"Origin": "http://evil.example", "Access-Control-Request-Method": "POST", "Access-Control-Request-Headers": "content-type, mcp-session-id"}), keep=("access-control-allow-origin", "access-control-allow-methods", "access-control-allow-headers", "allow"))
            show("POST /other (unknown path)", req(3510, "POST", "/other", HDRS, INIT), keep=("content-type",))
        if IP:
            try:
                st, hd, d = req(3510, "POST", "/mcp", HDRS, INIT, host=IP)
                out("  non-loopback %s:3510 POST -> %s %s" % (IP, st, brief(d, 100)))
            except Exception as ex:
                out("  non-loopback %s:3510 connect -> %s" % (IP, type(ex).__name__ + " " + str(ex)[:60]))
    stop(p)
    out("")

    # ------------------------------------------------------------------ B
    out("== B. startup refusals (non-loopback host without token)")
    run_or_exit("--host 0.0.0.0 (no token)", ["streamable-http", "--port", "3511", "--host", "0.0.0.0", "--allow-dir", XL])
    run_or_exit("--host 0.0.0.0 EXCEL_MCP_AUTH_TOKEN='' (empty)", ["streamable-http", "--port", "3511", "--host", "0.0.0.0", "--allow-dir", XL], {"EXCEL_MCP_AUTH_TOKEN": ""})
    run_or_exit("--host 127.0.0.2 (loopback literal, not in set)", ["streamable-http", "--port", "3511", "--host", "127.0.0.2", "--allow-dir", XL])
    run_or_exit("--host localhost (in LOOPBACK_HOSTS, no token)", ["streamable-http", "--port", "3511", "--host", "localhost", "--allow-dir", XL], t=6)
    out("")

    # ------------------------------------------------------------------ C
    out("== C. 3511 --host 0.0.0.0 --allow-unauthenticated (explicitly no token)")
    p, ok = start(["streamable-http", "--port", "3511", "--host", "0.0.0.0", "--allow-unauthenticated", "--allow-dir", XL], port=3511)
    out("  started=%s listen=%s" % (ok, listen(3511)))
    if ok:
        show("POST initialize via loopback Host 127.0.0.1:3511", req(3511, "POST", "/mcp", HDRS, INIT))
        if IP:
            try:
                show("POST initialize via %s:3511 (Host: %s:3511)" % (IP, IP), req(3511, "POST", "/mcp", HDRS, INIT, host=IP))
                show("POST initialize via %s, Host: evil.example" % IP, req(3511, "POST", "/mcp", dict(HDRS, Host="evil.example"), INIT, host=IP))
            except Exception as ex:
                out("  non-loopback POST -> %s" % (type(ex).__name__ + " " + str(ex)[:80]))
        show("POST initialize Host: rebind.evil:3511 (loopback)", req(3511, "POST", "/mcp", dict(HDRS, Host="rebind.evil:3511"), INIT))
        show("OPTIONS /mcp Origin http://evil.example", req(3511, "OPTIONS", "/mcp", {"Origin": "http://evil.example", "Access-Control-Request-Method": "POST"}), keep=("access-control-allow-origin", "access-control-allow-methods", "allow"))
    stop(p)
    out("")

    # ------------------------------------------------------------------ D
    out("== D. 3512 --host 0.0.0.0 + EXCEL_MCP_AUTH_TOKEN=sekret")
    p, ok = start(["streamable-http", "--port", "3512", "--host", "0.0.0.0", "--allow-dir", XL], {"EXCEL_MCP_AUTH_TOKEN": TOKEN}, port=3512)
    out("  started=%s listen=%s" % (ok, listen(3512)))
    if ok:
        show("POST initialize, no Authorization", req(3512, "POST", "/mcp", HDRS, INIT), keep=("www-authenticate", "content-type"))
        show("POST initialize, Bearer wrong", req(3512, "POST", "/mcp", dict(HDRS, Authorization="Bearer nope"), INIT), keep=("www-authenticate", "content-type"))
        show("POST initialize, Basic sekret (not Bearer)", req(3512, "POST", "/mcp", dict(HDRS, Authorization="Basic sekret"), INIT), keep=("www-authenticate", "content-type"))
        show("GET /mcp no auth", req(3512, "GET", "/mcp", {"Accept": "text/event-stream"}), keep=("www-authenticate",))
        show("POST initialize Bearer sekret (loopback)", req(3512, "POST", "/mcp", dict(HDRS, Authorization="Bearer " + TOKEN), INIT))
        st, hd, d = req(3512, "POST", "/mcp", dict(HDRS, Authorization="Bearer " + TOKEN), INIT)
        sid = hd.get("mcp-session-id")
        if sid:
            H = dict(HDRS, Authorization="Bearer " + TOKEN, **{"Mcp-Session-Id": sid})
            req(3512, "POST", "/mcp", H, INITED)
            st2, hd2, d2 = req(3512, "POST", "/mcp", H, TOOLS)
            j = sse_payload(d2) or {}
            names = [t.get("name") for t in ((j.get("result") or {}).get("tools") or [])]
            out("  tools/list with token -> %s tools" % len(names))
            show("POST tools/list with token, no Mcp-Session-Id", req(3512, "POST", "/mcp", dict(HDRS, Authorization="Bearer " + TOKEN), TOOLS), keep=("content-type",))
            show("POST tools/list with token, Host evil + Origin evil", req(3512, "POST", "/mcp", dict(H, Host="evil.example", Origin="http://evil.example"), TOOLS))
        if IP:
            try:
                show("POST initialize via %s, no auth" % IP, req(3512, "POST", "/mcp", HDRS, INIT, host=IP), keep=("www-authenticate", "content-type"))
                show("POST initialize via %s, Bearer sekret" % IP, req(3512, "POST", "/mcp", dict(HDRS, Authorization="Bearer " + TOKEN), INIT, host=IP))
            except Exception as ex:
                out("  non-loopback POST -> %s" % (type(ex).__name__ + " " + str(ex)[:80]))
        show("OPTIONS /mcp Origin evil, no auth", req(3512, "OPTIONS", "/mcp", {"Origin": "http://evil.example", "Access-Control-Request-Method": "POST"}), keep=("www-authenticate", "access-control-allow-origin", "allow"))
    stop(p)
    out("")

    # ------------------------------------------------------------------ E
    out("== E. stdio mode (default) stderr note")
    try:
        p = subprocess.Popen([BIN, "stdio"], cwd="/tmp", stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        time.sleep(2.5)
        p.terminate()
        try:
            _, err = p.communicate(timeout=4)
        except Exception:
            p.kill()
            _, err = p.communicate()
        out("  stderr: %s" % brief(err, 260))
    except Exception as ex:
        out("  stdio probe error: %s" % ex)
    out("")
    open(OUT, "w").write("\n".join(lines) + "\n")
    print("\nwrote %s (%d lines)" % (OUT, len(lines)))


if __name__ == "__main__":
    main()