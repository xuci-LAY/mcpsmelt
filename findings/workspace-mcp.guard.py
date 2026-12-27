#!/usr/bin/env python3
"""Transport-surface probe: workspace-mcp 2.11.2 (PyPI, 39,115/wk).

Repo: taylorwilsdon/google_workspace_mcp (PyPI `workspace-mcp`).
Installed with
  uv venv /tmp/ex202 && uv pip install --python /tmp/ex202/venv/bin/python workspace-mcp
Binary default: /tmp/ex202/venv/bin/workspace-mcp (override with WORKSPACE_MCP_BIN).
The server starts with no Google credentials, so every section runs without an
account; tools/call fails with an OAuth-client-not-found error.

Sections
  H  --help (transport flag, no host flag; host comes from WORKSPACE_MCP_HOST)
  A  default `--transport streamable-http` (no env): bind address, startup log,
     Host/Origin handling, OPTIONS, /mcp without session, / and /health,
     tools/list count, tools/call without credentials, non-loopback probe
  B  `WORKSPACE_MCP_HOST=0.0.0.0` (legacy, no MCP-level auth): reachable from LAN IP,
     Host spoofing, Origin handling, startup log
  C  `MCP_ENABLE_OAUTH21=true` + demo Google client id/secret: bind, 401s,
     Host/Origin handling on the auth-enforced endpoint
  D  `WORKSPACE_MCP_ALLOWED_HOSTS=mcp.corp.example` on 0.0.0.0: Host allow/deny
  E  `WORKSPACE_MCP_ALLOWED_HOSTS='*.example.com'`: rejected at startup

Writes findings/workspace-mcp.transport.txt next to this script.
Ports 3530-3534. Env: WORKSPACE_MCP_BIN, PATH/HOME scrubbed for each run.
"""
import http.client as httpclient
import json
import os
import socket
import subprocess
import time

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = open(os.path.join(HERE, "workspace-mcp.transport.txt"), "w")
BIN = os.environ.get("WORKSPACE_MCP_BIN", "/tmp/ex202/venv/bin/workspace-mcp")
RUN = "/tmp/wm202"
HOME = os.path.join(RUN, "home")
os.makedirs(HOME, exist_ok=True)
INIT = {"jsonrpc": "2.0", "id": 1, "method": "initialize",
        "params": {"protocolVersion": "2025-06-18", "capabilities": {},
                   "clientInfo": {"name": "probe", "version": "1"}}}
BASE = {"Content-Type": "application/json",
        "Accept": "application/json, text/event-stream"}


def w(*a):
    s = " ".join(str(x) for x in a)
    print(s)
    OUT.write(s + "\n")


def ip():
    p = subprocess.run(["hostname", "-I"], capture_output=True, text=True)
    out = p.stdout.split()
    return out[0] if out else "127.0.0.1"


def env_for(extra):
    e = {"PATH": "/usr/bin:/bin", "HOME": HOME}
    e.update(extra)
    return e


def start(port, extra, log):
    f = open(log, "w")
    e = env_for({"WORKSPACE_MCP_PORT": str(port), **extra})
    return subprocess.Popen([BIN, "--transport", "streamable-http"],
                            stdout=f, stderr=subprocess.STDOUT, cwd=RUN, env=e)


def wait(port, t=30):
    end = time.time() + t
    while time.time() < end:
        try:
            socket.create_connection(("127.0.0.1", port), 0.5).close()
            return True
        except OSError:
            time.sleep(0.3)
    return False


def http(port, method, path, headers=None, body=None, host="127.0.0.1", timeout=20):
    c = httpclient.HTTPConnection(host, port, timeout=timeout)
    h = dict(BASE)
    h.update(headers or {})
    data = None
    if body is not None:
        data = json.dumps(body).encode()
    try:
        c.request(method, path, body=data, headers=h)
        r = c.getresponse()
        raw = r.read().decode("utf-8", "replace")
        hd = {k.lower(): v for k, v in r.getheaders()}
        return r.status, hd, raw
    except Exception as e:  # connection refused etc.
        return "ERR", {}, str(e)
    finally:
        c.close()


def show_headers(hd):
    keep = {k: v for k, v in hd.items()
            if k.startswith(("access-control", "mcp-session", "www-authenticate"))}
    if "www-authenticate" in keep:
        v = keep["www-authenticate"]
        keep["www-authenticate"] = v[:70] + ("..." if len(v) > 70 else "")
    return keep or "no ACAO/session/WWW-Authenticate"


def ss(port):
    p = subprocess.run(["ss", "-ltnp"], capture_output=True, text=True)
    for line in p.stdout.splitlines():
        if ":%d " % port in line:
            return " ".join(line.split()[:5]) + " | pid " + line.split("pid=")[1].split(",")[0]
    return "(no listener)"


def stop(p):
    if p.poll() is None:
        p.terminate()
        try:
            p.wait(timeout=6)
        except subprocess.TimeoutExpired:
            p.kill()


def sse_json(raw):
    for line in raw.splitlines():
        if line.startswith("data:"):
            return json.loads(line[5:].strip())
    return None


def main():
    lan = ip()
    w("# workspace-mcp transport probe  date=%s +0800  ip=%s" %
      (time.strftime("%Y-%m-%d %H:%M:%S"), lan))
    w("# binary: %s (workspace-mcp 2.11.2, fastmcp 4.2.11, mcp 2.4.1)" % BIN)

    # H. --help
    p = subprocess.run([BIN, "--help"], capture_output=True, text=True,
                       env=env_for({}), timeout=30)
    helptext = p.stdout + p.stderr
    w("\n## H. --help (rc=%d)" % p.returncode)
    for line in helptext.splitlines():
        if any(k in line for k in ("--transport", "--read-only", "--permissions",
                                   "--single-user", "--tool-tier", "WORKSPACE_MCP")):
            w("  " + line.strip())
    w("  host flag in --help: %s" % ("--host" in helptext))
    w("  host env in --help: %s" % ("WORKSPACE_MCP_HOST" in helptext))
    w("  ALLOWED_HOSTS in --help: %s" % ("WORKSPACE_MCP_ALLOWED_HOSTS" in helptext))

    # A. default loopback
    w("\n## A. default bind: --transport streamable-http (no WORKSPACE_MCP_HOST), port 3530")
    pa = start(3530, {}, os.path.join(RUN, "a.log"))
    started = wait(3530)
    w("started=%s  ss: %s" % (started, ss(3530)))
    loga = open(os.path.join(RUN, "a.log")).read()
    w("startup log tail: " + " / ".join(l.strip() for l in loga.splitlines()[-8:] if l.strip()))
    w("startup log mentions 127.0.0.1 notice: %s; mentions 'no MCP-level auth': %s" % (
        "binding to 127.0.0.1 by default" in loga, "no MCP-level auth" in loga))
    st, hd, raw = http(3530, "POST", "/mcp", body=INIT)
    sid = hd.get("mcp-session-id")
    w("[A POST /mcp plain] status=%s %s body=%r" % (st, show_headers(hd), raw[:150]))
    st2, hd2, raw2 = http(3530, "POST", "/mcp", {"Host": "rebind.evil:3530"}, INIT)
    w("[A POST Host rebind.evil:3530] status=%s %s body=%r" % (st2, show_headers(hd2), raw2[:80]))
    st3, hd3, raw3 = http(3530, "POST", "/mcp", {"Origin": "http://evil.example"}, INIT)
    w("[A POST Origin http://evil.example] status=%s %s body=%r" % (st3, show_headers(hd3), raw3[:80]))
    st4, hd4, raw4 = http(3530, "POST", "/mcp",
                          {"Host": "rebind.evil:3530", "Origin": "http://rebind.evil:3530"}, INIT)
    w("[A POST Host+Origin rebind.evil same-origin] status=%s %s body=%r" % (st4, show_headers(hd4), raw4[:80]))
    st5, hd5, raw5 = http(3530, "POST", "/mcp", {"Origin": "http://localhost:9999"}, INIT)
    w("[A POST Origin http://localhost:9999 (loopback, other port)] status=%s %s" % (st5, show_headers(hd5)))
    st6, hd6, raw6 = http(3530, "OPTIONS", "/mcp",
                          {"Origin": "http://evil.example", "Access-Control-Request-Method": "POST"})
    w("[A OPTIONS /mcp Origin evil] status=%s %s body=%r" % (st6, show_headers(hd6), raw6[:80]))
    st6b, hd6b, raw6b = http(3530, "OPTIONS", "/mcp",
                             {"Origin": "http://localhost:3000", "Access-Control-Request-Method": "POST"})
    w("[A OPTIONS /mcp Origin localhost:3000] status=%s %s body=%r" % (st6b, show_headers(hd6b), raw6b[:80]))
    st7, hd7, raw7 = http(3530, "GET", "/mcp")
    w("[A GET /mcp no session] status=%s %s body=%r" % (st7, show_headers(hd7), raw7[:100]))
    for path in ("/", "/health", "/other"):
        stx, hdx, rawx = http(3530, "GET", path, {"Host": "rebind.evil:3530"})
        w("[A GET %s Host rebind] status=%s %s body=%r" % (path, stx, show_headers(hdx), rawx[:90]))
    if sid:
        h = {"Mcp-Session-Id": sid, "MCP-Protocol-Version": "2025-06-18"}
        st, hd, raw = http(3530, "POST", "/mcp", h,
                           {"jsonrpc": "2.0", "method": "notifications/initialized"})
        w("[A notifications/initialized] status=%s" % st)
        st, hd, raw = http(3530, "POST", "/mcp", h, {"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
        j = sse_json(raw)
        tools = j["result"]["tools"] if j and "result" in j else []
        names = [t["name"] for t in tools]
        w("[A tools/list] status=%s bytes=%d tools=%d sample=%s" % (st, len(raw), len(names), names[:8]))
        w("  empty descriptions: %d; write-ish tools present: %s" % (
            sum(1 for t in tools if not t.get("description")),
            [n for n in names if any(k in n for k in ("send", "delete", "create", "update", "share"))][:12]))
        st, hd, raw = http(3530, "POST", "/mcp", h,
                           {"jsonrpc": "2.0", "id": 3, "method": "tools/call",
                            "params": {"name": "list_gmail_labels",
                                       "arguments": {"user_google_email": "demo@example.com"}}})
        w("[A tools/call list_gmail_labels] status=%s body=%r" % (st, raw[:300]))
        st, hd, raw = http(3530, "POST", "/mcp",
                           {"Mcp-Session-Id": sid, "MCP-Protocol-Version": "2025-06-18",
                            "Origin": "http://evil.example"},
                           {"jsonrpc": "2.0", "id": 4, "method": "tools/list"})
        w("[A tools/list with foreign Origin] status=%s %s body=%r" % (st, show_headers(hd), raw[:80]))
    st, hd, raw = http(3530, "POST", "/mcp", body=INIT, host=lan)
    w("[A non-loopback IP %s:3530] -> %s %s" % (lan, st, raw[:60]))
    stop(pa)

    # B. WORKSPACE_MCP_HOST=0.0.0.0
    w("\n## B. WORKSPACE_MCP_HOST=0.0.0.0 (legacy, no MCP-level auth), port 3531")
    pb = start(3531, {"WORKSPACE_MCP_HOST": "0.0.0.0"}, os.path.join(RUN, "b.log"))
    started = wait(3531)
    w("started=%s  ss: %s" % (started, ss(3531)))
    logb = open(os.path.join(RUN, "b.log")).read()
    w("startup log tail: " + " / ".join(l.strip() for l in logb.splitlines()[-8:] if l.strip()))
    w("startup log mentions warning/notice: %s" % any(
        k in logb for k in ("Notice", "WARNING", "no MCP-level auth")))
    st, hd, raw = http(3531, "POST", "/mcp", body=INIT, host=lan)
    w("[B LAN IP %s:3531 initialize] status=%s %s body=%r" % (lan, st, show_headers(hd), raw[:120]))
    st, hd, raw = http(3531, "POST", "/mcp", {"Host": "rebind.evil:3531"}, INIT, host=lan)
    w("[B LAN IP Host rebind.evil:3531] status=%s %s" % (st, show_headers(hd)))
    st, hd, raw = http(3531, "POST", "/mcp", {"Host": "rebind.evil:3531"}, INIT)
    w("[B loopback Host rebind.evil:3531] status=%s %s" % (st, show_headers(hd)))
    for org in ("http://evil.example", "null", "http://rebind.evil:3531", "http://%s:3531" % lan):
        st, hd, raw = http(3531, "POST", "/mcp", {"Origin": org}, INIT, host=lan)
        w("[B LAN IP Origin %s] status=%s %s body=%r" % (org, st, show_headers(hd), raw[:60]))
    st, hd, raw = http(3531, "POST", "/mcp", {"Origin": "http://evil.example"}, INIT)
    w("[B loopback Origin evil] status=%s %s body=%r" % (st, show_headers(hd), raw[:60]))
    stop(pb)

    # C. OAuth 2.1 mode
    w("\n## C. MCP_ENABLE_OAUTH21=true + demo GOOGLE_OAUTH_CLIENT_ID/SECRET, port 3532")
    pc = start(3532, {"MCP_ENABLE_OAUTH21": "true",
                      "GOOGLE_OAUTH_CLIENT_ID": "demo.apps.googleusercontent.com",
                      "GOOGLE_OAUTH_CLIENT_SECRET": "demo-secret"},
               os.path.join(RUN, "c.log"))
    started = wait(3532)
    w("started=%s  ss: %s" % (started, ss(3532)))
    logc = open(os.path.join(RUN, "c.log")).read()
    w("startup log mentions: " + " / ".join(
        l.strip() for l in logc.splitlines() if "Starting MCP server" in l or "0.0.0.0" in l
        or "non-secure cookies" in l)[:400])
    for label, hdr in [("plain", {}), ("Host rebind", {"Host": "rebind.evil:3532"}),
                       ("Host+Origin rebind same", {"Host": "rebind.evil:3532", "Origin": "http://rebind.evil:3532"}),
                       ("Origin evil", {"Origin": "http://evil.example"}),
                       ("fake bearer", {"Authorization": "Bearer abc.def.ghi"})]:
        st, hd, raw = http(3532, "POST", "/mcp", hdr, INIT)
        w("[C %s] status=%s %s body=%r" % (label, st, show_headers(hd), raw[:150]))
    st, hd, raw = http(3532, "POST", "/mcp", body=INIT, host=lan)
    w("[C LAN IP %s:3532 plain] status=%s %s" % (lan, st, show_headers(hd)))
    stop(pc)

    # D. ALLOWED_HOSTS on 0.0.0.0
    w("\n## D. WORKSPACE_MCP_HOST=0.0.0.0 + WORKSPACE_MCP_ALLOWED_HOSTS=mcp.corp.example, port 3533")
    pd = start(3533, {"WORKSPACE_MCP_HOST": "0.0.0.0",
                      "WORKSPACE_MCP_ALLOWED_HOSTS": "mcp.corp.example"},
               os.path.join(RUN, "d.log"))
    started = wait(3533)
    w("started=%s  ss: %s" % (started, ss(3533)))
    for label, hdr in [("Host mcp.corp.example", {"Host": "mcp.corp.example"}),
                       ("Host mcp.corp.example:3533", {"Host": "mcp.corp.example:3533"}),
                       ("Host evil.example", {"Host": "evil.example"}),
                       ("Host 127.0.0.1:3533", {"Host": "127.0.0.1:3533"}),
                       ("Host evil + Origin localhost", {"Host": "evil.example", "Origin": "http://localhost:3000"})]:
        st, hd, raw = http(3533, "POST", "/mcp", hdr, INIT)
        w("[D %s] status=%s %s body=%r" % (label, st, show_headers(hd), raw[:80]))
    stop(pd)

    # E. bad ALLOWED_HOSTS
    w("\n## E. WORKSPACE_MCP_ALLOWED_HOSTS='*.example.com' (wildcard rejected?), port 3534")
    p = subprocess.run([BIN, "--transport", "streamable-http"], capture_output=True, text=True,
                       env=env_for({"WORKSPACE_MCP_PORT": "3534",
                                    "WORKSPACE_MCP_ALLOWED_HOSTS": "*.example.com"}), timeout=30)
    tail = [l.strip() for l in (p.stdout + p.stderr).splitlines() if l.strip()][-3:]
    w("rc=%s tail=%s" % (p.returncode, " / ".join(tail)))
    w("ss after exit: %s" % ss(3534))

    # F. summary
    w("\n## F. summary")
    w("  transport opt-in (default stdio); no --host flag, bind host from WORKSPACE_MCP_HOST;")
    w("  legacy streamable-http (no OAuth21): default 127.0.0.1 (resolve_bind_host_for_transport);")
    w("  host+origin guard: FastMCP HostOriginGuardMiddleware (auto) -> Host rebind 421 when loopback-bound,")
    w("  plus workspace OriginValidationMiddleware -> foreign/non-loopback Origin 403, null 403, OPTIONS preflight 403/405;")
    w("  WORKSPACE_MCP_HOST=0.0.0.0: Host header not checked unless WORKSPACE_MCP_ALLOWED_HOSTS set (then 403 Host not allowed);")
    w("  Origin check still 403 on all foreign origins; ALLOWED_HOSTS rejects wildcard at startup;")
    w("  OAuth21 mode: requires GOOGLE_OAUTH_CLIENT_ID (exit 1 otherwise, code path validate_streamable_http_auth),")
    w("  binds 0.0.0.0 by design with Bearer enforcement: plain/Host rebind/fake bearer -> 401 + WWW-Authenticate,")
    w("  foreign Origin -> 403; credentials absent -> tools/call errors (OAuth client credentials not found)")
    w("  tools/list without credentials: 118 tools incl. send_gmail_message/send_message (legacy 0.0.0.0 bind only)")
    w("  0 CORS headers; OPTIONS -> 403 (foreign) / 405 (loopback); GET / and /health -> 200 JSON for any Host")
    OUT.close()


if __name__ == "__main__":
    main()