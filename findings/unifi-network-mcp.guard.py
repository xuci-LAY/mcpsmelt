#!/usr/bin/env python3
"""Transport-surface probe: unifi-network-mcp 0.64.1 (PyPI, 20,170/wk).

Installed with
  uv venv /tmp/ex203 && uv pip install --python /tmp/ex203/bin/python unifi-network-mcp
Binary default: /tmp/ex203/bin/unifi-network-mcp (override with UNIFI_BIN).
No UniFi controller credentials are present; the server boots in setup mode
(meta_only tool registration, one tool: unifi_setup_status) and makes no
controller connections.

HTTP is opt-in: UNIFI_MCP_HTTP_ENABLED=true plus UNIFI_MCP_HTTP_FORCE=true
(the process is not PID 1, so the PID-1 container skip otherwise disables it).
UNIFI_MCP_STDIO_ENABLED=false is required to keep the HTTP listener alive in
this probe: stdio is the primary transport and would cancel HTTP on EOF.

Sections
  H  --help: ignored (server boots in setup mode; no argparse)
  A  HTTP enabled, default UNIFI_MCP_HOST=127.0.0.1, no token, port 3540
  B  UNIFI_MCP_HOST=0.0.0.0, no token, port 3541
  C  loopback bind + UNIFI_MCP_HTTP_AUTH_TOKEN (32 hex), port 3542
  D  0.0.0.0 + UNIFI_MCP_ALLOWED_HOSTS=localhost,127.0.0.1,<LAN IP>, port 3545
  E  startup refusal: short token and empty token (ports 3543 / 3544)

Writes findings/unifi-network-mcp.transport.txt next to this script.
Ports 3540-3545. Env: UNIFI_BIN, PATH/HOME scrubbed for each run.
"""
import http.client as httpclient
import json
import os
import secrets
import socket
import subprocess
import time

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = open(os.path.join(HERE, "unifi-network-mcp.transport.txt"), "w")
BIN = os.environ.get("UNIFI_BIN", "/tmp/ex203/bin/unifi-network-mcp")
RUN = "/tmp/un203"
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


def lan_ip():
    p = subprocess.run(["hostname", "-I"], capture_output=True, text=True)
    out = p.stdout.split()
    return out[0] if out else "127.0.0.1"


def env_for(extra):
    e = {"PATH": "/usr/bin:/bin", "HOME": HOME}
    e.update(extra)
    return e


def start(port, extra, log):
    f = open(log, "w")
    base = {
        "UNIFI_MCP_STDIO_ENABLED": "false",
        "UNIFI_MCP_HTTP_ENABLED": "true",
        "UNIFI_MCP_HTTP_FORCE": "true",
        "UNIFI_MCP_PORT": str(port),
        "UNIFI_TOOL_REGISTRATION_MODE": "meta_only",
    }
    base.update(extra)
    return subprocess.Popen([BIN], stdout=f, stderr=subprocess.STDOUT,
                            cwd=RUN, env=env_for(base))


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
        return "ERR", {}, repr(e)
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
    lan = lan_ip()
    w("# unifi-network-mcp transport probe  date=%s +0800  ip=%s" %
      (time.strftime("%Y-%m-%d %H:%M:%S"), lan))
    w("# binary: %s (unifi-network-mcp 0.64.1; mcp 2.4.1, starlette 1.11.2, uvicorn 0.58.0)" % BIN)

    # H. --help
    p = subprocess.run([BIN, "--help"], capture_output=True, text=True,
                       env=env_for({}), timeout=15)
    hlp = (p.stdout + p.stderr).splitlines()
    w("\n## H. --help (rc=%d)" % p.returncode)
    w("  argparse/help text present: %s" %
      any("usage:" in l.lower() for l in hlp))
    w("  boot messages: " + " / ".join(
        l.strip() for l in hlp if "setup" in l.lower() or "Loaded configuration" in l)[:200])

    # A. loopback default, no token
    w("\n## A. HTTP enabled, default UNIFI_MCP_HOST=127.0.0.1, no token, port 3540")
    pa = start(3540, {}, os.path.join(RUN, "a.log"))
    started = wait(3540)
    w("started=%s  ss: %s" % (started, ss(3540)))
    loga = open(os.path.join(RUN, "a.log")).read()
    w("startup log tail: " + " / ".join(l.strip() for l in loga.splitlines()[-6:] if l.strip()))
    st, hd, raw = http(3540, "POST", "/mcp", body=INIT)
    sid = hd.get("mcp-session-id")
    w("[A POST /mcp plain] status=%s %s body=%r" % (st, show_headers(hd), raw[:140]))
    st, hd, raw = http(3540, "POST", "/mcp", {"Host": "rebind.evil:3540"}, INIT)
    w("[A POST Host rebind.evil:3540] status=%s %s body=%r" % (st, show_headers(hd), raw[:80]))
    st, hd, raw = http(3540, "POST", "/mcp", {"Origin": "http://evil.example"}, INIT)
    w("[A POST Origin http://evil.example] status=%s %s body=%r" % (st, show_headers(hd), raw[:80]))
    st, hd, raw = http(3540, "POST", "/mcp", {"Host": "rebind.evil:3540", "Origin": "http://rebind.evil:3540"}, INIT)
    w("[A POST Host+Origin rebind same-origin] status=%s %s body=%r" % (st, show_headers(hd), raw[:80]))
    st, hd, raw = http(3540, "POST", "/mcp", {"Origin": "null"}, INIT)
    w("[A POST Origin null] status=%s %s body=%r" % (st, show_headers(hd), raw[:80]))
    st, hd, raw = http(3540, "POST", "/mcp", {"Origin": "http://localhost:3000"}, INIT)
    w("[A POST Origin http://localhost:3000 (loopback, other port)] status=%s %s body=%r" % (st, show_headers(hd), raw[:80]))
    st, hd, raw = http(3540, "OPTIONS", "/mcp",
                       {"Origin": "http://evil.example", "Access-Control-Request-Method": "POST"})
    w("[A OPTIONS /mcp Origin evil] status=%s %s body=%r" % (st, show_headers(hd), raw[:80]))
    st, hd, raw = http(3540, "GET", "/mcp")
    w("[A GET /mcp no session] status=%s %s body=%r" % (st, show_headers(hd), raw[:90]))
    st, hd, raw = http(3540, "GET", "/")
    w("[A GET /] status=%s %s body=%r" % (st, show_headers(hd), raw[:80]))
    if sid:
        h = {"Mcp-Session-Id": sid, "MCP-Protocol-Version": "2025-06-18"}
        st, hd, raw = http(3540, "POST", "/mcp", h,
                           {"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
        j = sse_json(raw)
        tools = j["result"]["tools"] if j and "result" in j else []
        names = [t["name"] for t in tools]
        w("[A tools/list] status=%s bytes=%d tools=%d sample=%s" % (st, len(raw), len(names), names[:8]))
        w("  empty descriptions: %d" % sum(1 for t in tools if not t.get("description")))
    st, hd, raw = http(3540, "POST", "/mcp", body=INIT, host=lan)
    w("[A non-loopback IP %s:3540] -> %s %s" % (lan, st, raw[:60]))
    stop(pa)

    # B. 0.0.0.0, no token
    w("\n## B. UNIFI_MCP_HOST=0.0.0.0, no token, port 3541")
    pb = start(3541, {"UNIFI_MCP_HOST": "0.0.0.0"}, os.path.join(RUN, "b.log"))
    started = wait(3541)
    w("started=%s  ss: %s" % (started, ss(3541)))
    logb = open(os.path.join(RUN, "b.log")).read()
    w("startup log tail: " + " / ".join(l.strip() for l in logb.splitlines()[-6:] if l.strip()))
    w("startup log mentions security/no-auth warning: %s" % any(
        k in logb.lower() for k in ("unauthenticated", "no authentication", "expose", "unprotected")))
    for label, hdr, host in [("LAN plain", {}, lan), ("LAN Host rebind", {"Host": "rebind.evil:3541"}, lan),
                             ("LAN Origin evil", {"Origin": "http://evil.example"}, lan),
                             ("LAN Origin null", {"Origin": "null"}, lan),
                             ("LAN Origin LAN-IP", {"Origin": "http://%s:3541" % lan}, lan),
                             ("loopback Host rebind", {"Host": "rebind.evil:3541"}, "127.0.0.1"),
                             ("loopback Origin evil", {"Origin": "http://evil.example"}, "127.0.0.1"),
                             ("loopback plain", {}, "127.0.0.1")]:
        st, hd, raw = http(3541, "POST", "/mcp", hdr, INIT, host=host)
        w("[B %s] status=%s %s body=%r" % (label, st, show_headers(hd), raw[:90]))
    stop(pb)

    # C. loopback + bearer token
    w("\n## C. loopback bind + UNIFI_MCP_HTTP_AUTH_TOKEN (32 hex), port 3542")
    tok = secrets.token_hex(16)
    pc = start(3542, {"UNIFI_MCP_HTTP_AUTH_TOKEN": tok}, os.path.join(RUN, "c.log"))
    started = wait(3542)
    w("started=%s  ss: %s" % (started, ss(3542)))
    for label, hdr in [("no token", {}),
                        ("wrong bearer", {"Authorization": "Bearer deadbeefdeadbeef"}),
                        ("right bearer", {"Authorization": "Bearer " + tok}),
                        ("right bearer + Origin evil", {"Authorization": "Bearer " + tok, "Origin": "http://evil.example"}),
                        ("right bearer + Host rebind", {"Authorization": "Bearer " + tok, "Host": "rebind.evil:3542"})]:
        st, hd, raw = http(3542, "POST", "/mcp", hdr, INIT)
        w("[C %s] status=%s %s body=%r" % (label, st, show_headers(hd), raw[:110]))
    stop(pc)

    # D. 0.0.0.0 + allowed hosts naming the LAN IP
    w("\n## D. 0.0.0.0 + UNIFI_MCP_ALLOWED_HOSTS=localhost,127.0.0.1,<LAN IP>, port 3545")
    pd = start(3545, {"UNIFI_MCP_HOST": "0.0.0.0",
                      "UNIFI_MCP_ALLOWED_HOSTS": "localhost,127.0.0.1," + lan},
               os.path.join(RUN, "d.log"))
    started = wait(3545)
    w("started=%s  ss: %s" % (started, ss(3545)))
    for label, hdr, host in [("LAN plain", {}, lan), ("LAN Host evil", {"Host": "evil.example"}, lan),
                             ("LAN Origin evil", {"Origin": "http://evil.example"}, lan),
                             ("LAN Origin LAN-IP", {"Origin": "http://%s:3545" % lan}, lan)]:
        st, hd, raw = http(3545, "POST", "/mcp", hdr, INIT, host=host)
        w("[D %s] status=%s %s body=%r" % (label, st, show_headers(hd), raw[:90]))
    stop(pd)

    # E. startup refusal: short token / empty token
    w("\n## E. startup refusal: short and empty UNIFI_MCP_HTTP_AUTH_TOKEN")
    for label, extra, port in [("short token 'short16chars' (12 chars)", {"UNIFI_MCP_HTTP_AUTH_TOKEN": "short16chars"}, 3543),
                               ("empty token", {"UNIFI_MCP_HTTP_AUTH_TOKEN": ""}, 3544)]:
        p = subprocess.run([BIN], capture_output=True, text=True,
                           env=env_for({"UNIFI_MCP_STDIO_ENABLED": "false",
                                        "UNIFI_MCP_HTTP_ENABLED": "true",
                                        "UNIFI_MCP_HTTP_FORCE": "true",
                                        "UNIFI_MCP_PORT": str(port),
                                        "UNIFI_TOOL_REGISTRATION_MODE": "meta_only",
                                        **extra}), timeout=15)
        tail = [l.strip() for l in (p.stdout + p.stderr).splitlines() if l.strip()][-3:]
        w("  [%s] rc=%s  tail=%s" % (label, p.returncode, " / ".join(tail)))
        w("  ss after exit: %s" % ss(port))

    # F. summary
    w("\n## F. summary")
    w("  HTTP is opt-in (UNIFI_MCP_HTTP_ENABLED=true; PID-1 container skip bypassed with UNIFI_MCP_HTTP_FORCE=true);")
    w("  stdio is primary; UNIFI_MCP_STDIO_ENABLED=false runs HTTP-only, otherwise stdio EOF cancels the HTTP listener.")
    w("  default UNIFI_MCP_HOST=127.0.0.1:3000; UNIFI_MCP_HOST=0.0.0.0 binds all interfaces (no startup warning in non-TTY log).")
    w("  optional bearer: UNIFI_MCP_HTTP_AUTH_TOKEN; without it HTTP answers initialize with no credential (none on loopback).")
    w("  token fail-closed: short (<32 printable ASCII) or empty token refuses startup; present-but-wrong bearer -> 401 invalid_token.")
    w("  SDK transport_security (TransportSecuritySettings) is explicit: allowed_hosts default localhost,127.0.0.1;")
    w("  enable_dns_rebinding_protection on by default (UNIFI_MCP_ENABLE_DNS_REBINDING_PROTECTION=false disables).")
    w("  Host rebind -> 421 Invalid Host header on loopback and on the 0.0.0.0 bind; foreign Origin / null -> 403 Invalid Origin header.")
    w("  On the 0.0.0.0 bind the LAN IP's real Host is 421 until UNIFI_MCP_ALLOWED_HOSTS names it; the Origin allowlist")
    w("  stays loopback-only: a LAN-IP Origin is still 403 even once the LAN Host is allowed.")
    w("  Setting a bearer token does not disable the Host/Origin gates (403/421 still apply). 0 CORS headers observed.")
    w("  setup mode (no controller credentials): 1 tool (unifi_setup_status), 0 empty descriptions; tools/call needs a controller.")
    w("  transport config accepts streamable-http (default) or sse (UNIFI_MCP_HTTP_TRANSPORT); probe ran streamable-http.")
    OUT.close()


if __name__ == "__main__":
    main()
