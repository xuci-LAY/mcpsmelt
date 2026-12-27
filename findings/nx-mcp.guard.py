#!/usr/bin/env python3
"""Transport probe for nx-mcp 0.25.5 (npm, 137,472/week; github.com/nrwl/nx-console, package `nx-mcp`).

Why this exists: the ledger row is `clean` on stdio (handshake + tools). The README also documents a
Streamable HTTP mode: `--transport http` (default port 9921), "The server has no authentication, so
it only listens on loopback (127.0.0.1 and ::1) and rejects requests whose Host or Origin header
isn't a local address. To reach it from outside ... pass --host 0.0.0.0". This script boots the real
binary in HTTP mode and records whether those claims hold, what `--host 0.0.0.0` and `--host <ip>`
change (in the bundle uV(): 0.0.0.0 / :: drop the Host allowlist entirely, keep Origin loopback-only,
and log a warning), whether any CORS headers are emitted, and what tools/list returns outside an
Nx workspace.

Prereqs (left in /tmp between shifts, not committed):
  npm i --prefix /tmp/nxinst nx-mcp@0.25.5

What is observed (saved to findings/nx-mcp.transport.txt):
  --transport http --port 3405 (no --host)
    * LISTEN 127.0.0.1:3405 and [::1]:3405 only -> non-loopback IP connection refused
    * log: "Nx MCP server (Streamable HTTP) listening on 127.0.0.1:3405" / "[::1]:3405"; no warning
    * POST /mcp, no auth header, no Origin -> 200 text/event-stream initialize (protocol 2025-06-18,
      mcp-session-id header); tools/list -> 1 tool (nx_docs) in minimal mode, 2 with --no-minimal
      (nx_docs, nx_available_plugins) because no Nx workspace is present
    * unknown tool -> 200 SSE event error -32602 "Tool no_such_tool not found"
    * Host guard: localhost:3405 / 127.0.0.1:3405 / [::1]:3405 -> 200; rebind.evil.example:3405,
      127.0.0.1.evil.example:3405, <lan-ip>:3405 -> 403 {"error":{"code":-32000,"message":"Invalid Host: ..."}}
    * Origin guard: http://evil.example, http://localhost.evil.example, null, :3405 on another host -> 403
      "Invalid Origin: ..."; http://localhost:3405, https://localhost:3405, http://[::1]:3405 -> 200
    * CORS: no Access-Control-Allow-Origin on 200, 403 or OPTIONS; OPTIONS with loopback Origin -> 200
      Allow: POST,GET,HEAD,DELETE; OPTIONS with foreign Origin -> 403
    * GET /mcp without session -> 400; GET / -> 404 (no landing page, nothing else exposed)
  --host 0.0.0.0 --port 3406
    * LISTEN 0.0.0.0:3406; warning "has no authentication and is reachable from other machines"
    * non-loopback IP, no Origin -> 200 initialize; Host: rebind.evil.example:3406 -> 200 (Host allowlist
      is dropped in this mode: allowedHostnames=undefined); Origin still loopback-only in HTTP mode:
      Origin: http://<lan-ip>:3406 -> 403, Origin: http://localhost:3406 -> 200
  --host <lan-ip> --port 3408
    * LISTEN <lan-ip>:3408 + warning; allowed hosts/origins = loopback + <lan-ip>
    * Origin: http://<lan-ip>:3408 -> 200; Origin: http://evil.example -> 403; Host: evil.example:3408 -> 403

Run: python3 findings/nx-mcp.guard.py   (writes findings/nx-mcp.transport.txt)
"""
import datetime, http.client, json, os, re, socket, subprocess, time

BIN = os.environ.get("NX_BIN", "/tmp/nxinst/node_modules/.bin/nx-mcp")
HOME = "/tmp/nxhome"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "nx-mcp.transport.txt")
INIT = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
    "protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "probe", "version": "0"}}})
TOOLS = json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}})
BADTOOL = json.dumps({"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "no_such_tool", "arguments": {}}})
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


def start(port, extra=None):
    env = dict(os.environ, HOME=HOME, PATH="/usr/local/bin:/usr/bin:/bin:" + os.path.dirname(BIN))
    env.pop("NODE_EXTRA_CA_CERTS", None)
    log = open("/tmp/nx_probe_%d.log" % port, "w")
    p = subprocess.Popen([BIN, "--transport", "http", "--port", str(port), "--disableTelemetry"] + (extra or []),
                         cwd=HOME, env=env, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
    for _ in range(60):
        time.sleep(0.25)
        s = subprocess.run(["ss", "-ltn"], capture_output=True, text=True).stdout
        if re.search(r":%d\s" % port, s):
            break
    time.sleep(0.5)
    return p, log.name


def stop(p, port):
    try:
        os.killpg(os.getpgid(p.pid), 15)
    except Exception:
        pass
    p.wait(timeout=5)
    for _ in range(20):
        time.sleep(0.2)
        s = subprocess.run(["ss", "-ltn"], capture_output=True, text=True).stdout
        if not re.search(r":%d\s" % port, s):
            break


def req(port, method, path, headers=None, body=None, host="127.0.0.1", timeout=8):
    """Raw HTTP request so Host can be overridden and bodies read verbatim."""
    h = dict(HDRS)
    if body is None:
        h.pop("Content-Type", None)
        h.pop("Accept", None)
    h.update(headers or {})
    conn = http.client.HTTPConnection(host, port, timeout=timeout)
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
    hd = [(k, v) for k, v in r.getheaders()]
    conn.close()
    return r.status, hd, raw


def sse_json(raw):
    m = re.search(r"data: (\{.*\})", raw)
    return json.loads(m.group(1)) if m else None


def show(tag, port, method, path, headers=None, body=None, host="127.0.0.1", brief=True):
    try:
        st, hd, raw = req(port, method, path, headers, body, host)
    except Exception as e:
        out("  %-64s -> %r" % (tag, e))
        return None, [], ""
    acao = [v for k, v in hd if k.lower() in ("access-control-allow-origin", "access-control-allow-headers", "access-control-allow-methods")]
    sid = [v for k, v in hd if k.lower() == "mcp-session-id"]
    line = "  %-64s -> %s" % (tag, st)
    if acao:
        line += "  | CORS: " + "; ".join(acao)
    if sid:
        line += "  | mcp-session-id: " + sid[0]
    out(line)
    if brief and raw:
        out("      body: " + repr(raw[:260]))
    return st, hd, raw


def section(title):
    out("\n## " + title)


def main():
    now = datetime.datetime.now().astimezone()
    out("# nx-mcp 0.25.5 (npm, 137,472/week) — Streamable HTTP transport (--transport http)")
    out("# date: " + now.strftime("%Y-%m-%d %H:%M:%S %z"))
    out("# utc:  " + datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"))
    out("# host: non-loopback IP %s" % NB)
    out("# prereq: npm i --prefix /tmp/nxinst nx-mcp@0.25.5")
    hlp = subprocess.run([BIN, "--help"], capture_output=True, text=True, env=dict(os.environ, HOME=HOME, PATH="/usr/local/bin:/usr/bin:/bin"))
    for ln in hlp.stdout.splitlines():
        if re.search(r"transport|--host|--port|minimal", ln):
            out("# help: " + ln.strip())

    # --- default loopback mode
    p, log = start(3405)
    section("--transport http --port 3405 (no --host)")
    out("  LISTEN " + " | ".join(l.strip() for l in subprocess.run(["ss", "-ltn"], capture_output=True, text=True).stdout.splitlines() if ":3405 " in l))
    out("  log:")
    for l in open(log).read().splitlines():
        out("      " + l)
    show("POST /mcp initialize (no auth, no Origin)", 3405, "POST", "/mcp", body=INIT)
    st, hd, raw = req(3405, "POST", "/mcp", None, INIT)
    sid = dict((k.lower(), v) for k, v in hd).get("mcp-session-id")
    sh = {"mcp-session-id": sid or "", "MCP-Protocol-Version": "2025-06-18"}
    st, hd, raw = show("POST /mcp tools/list (minimal, no Nx workspace)", 3405, "POST", "/mcp", dict(HDRS, **sh), TOOLS)
    if raw:
        d = sse_json(raw)
        if d and "result" in d:
            t = d["result"]["tools"]
            out("      tools=%d empty_desc=%d names=%s" % (len(t), sum(1 for x in t if not (x.get("description") or "").strip()), [x["name"] for x in t]))
    show("POST /mcp tools/call no_such_tool", 3405, "POST", "/mcp", dict(HDRS, **sh), BADTOOL)
    show("GET /mcp (no session)", 3405, "GET", "/mcp")
    show("GET /", 3405, "GET", "/")
    section("Host header guard (loopback mode, no Origin)")
    for h in ["localhost:3405", "127.0.0.1:3405", "[::1]:3405", "rebind.evil.example:3405", "127.0.0.1.evil.example:3405", "%s:3405" % NB]:
        show("Host: " + h, 3405, "POST", "/mcp", {"Host": h}, INIT)
    section("Origin header guard (loopback mode)")
    for o in ["http://localhost:3405", "https://localhost:3405", "http://127.0.0.1:3405", "http://[::1]:3405", "http://evil.example", "http://localhost.evil.example", "null"]:
        show("Origin: " + o, 3405, "POST", "/mcp", {"Origin": o}, INIT)
    section("CORS / OPTIONS (loopback mode)")
    for o in ["http://localhost:3405", "http://evil.example"]:
        show("OPTIONS /mcp Origin: %s (ACRM POST)" % o, 3405, "OPTIONS", "/mcp", {"Origin": o, "Access-Control-Request-Method": "POST"}, None)
    st, hd, raw = req(3405, "POST", "/mcp", {"Origin": "http://localhost:3405"}, INIT)
    out("  POST /mcp with loopback Origin: ACAO present=%s" % any(k.lower() == "access-control-allow-origin" for k, _ in hd))
    try:
        req(3405, "POST", "/mcp", None, INIT, host=NB, timeout=5)
        out("  POST http://%s:3405/mcp (non-loopback IP) -> ACCEPTED" % NB)
    except Exception as e:
        out("  POST http://%s:3405/mcp (non-loopback IP) -> %r" % (NB, e))
    stop(p, 3405)

    # --- --host 0.0.0.0
    p, log = start(3406, ["--host", "0.0.0.0"])
    section("--transport http --port 3406 --host 0.0.0.0")
    out("  LISTEN " + " | ".join(l.strip() for l in subprocess.run(["ss", "-ltn"], capture_output=True, text=True).stdout.splitlines() if ":3406 " in l))
    out("  log: " + " / ".join(l for l in open(log).read().splitlines() if "Warning" in l or "listening" in l))
    show("POST loopback no Origin", 3406, "POST", "/mcp", None, INIT)
    show("POST non-loopback IP %s no Origin" % NB, 3406, "POST", "/mcp", None, INIT, host=NB)
    show("POST loopback Host: rebind.evil.example:3406", 3406, "POST", "/mcp", {"Host": "rebind.evil.example:3406"}, INIT)
    show("POST non-loopback Origin: http://%s:3406" % NB, 3406, "POST", "/mcp", {"Origin": "http://%s:3406" % NB}, INIT, host=NB)
    show("POST non-loopback Origin: http://localhost:3406", 3406, "POST", "/mcp", {"Origin": "http://localhost:3406"}, INIT, host=NB)
    show("POST loopback Origin: http://evil.example", 3406, "POST", "/mcp", {"Origin": "http://evil.example"}, INIT)
    stop(p, 3406)

    # --- --host <lan ip>
    if NB:
        p, log = start(3408, ["--host", NB])
        section("--transport http --port 3408 --host %s" % NB)
        out("  LISTEN " + " | ".join(l.strip() for l in subprocess.run(["ss", "-ltn"], capture_output=True, text=True).stdout.splitlines() if ":3408 " in l))
        out("  log: " + " / ".join(l for l in open(log).read().splitlines() if "Warning" in l or "listening" in l))
        show("POST http://%s:3408/mcp no Origin" % NB, 3408, "POST", "/mcp", None, INIT, host=NB)
        show("Origin: http://%s:3408" % NB, 3408, "POST", "/mcp", {"Origin": "http://%s:3408" % NB}, INIT, host=NB)
        show("Origin: http://localhost:3408", 3408, "POST", "/mcp", {"Origin": "http://localhost:3408"}, INIT, host=NB)
        show("Origin: http://evil.example", 3408, "POST", "/mcp", {"Origin": "http://evil.example"}, INIT, host=NB)
        show("Host: evil.example:3408", 3408, "POST", "/mcp", {"Host": "evil.example:3408"}, INIT, host=NB)
        stop(p, 3408)

    # --- --no-minimal tool count (loopback)
    p, log = start(3407, ["--no-minimal"])
    section("--transport http --port 3407 --no-minimal (loopback)")
    st, hd, raw = req(3407, "POST", "/mcp", None, INIT)
    sid = dict((k.lower(), v) for k, v in hd).get("mcp-session-id")
    st, hd, raw = req(3407, "POST", "/mcp", dict(HDRS, **{"mcp-session-id": sid, "MCP-Protocol-Version": "2025-06-18"}), TOOLS)
    d = sse_json(raw)
    if d and "result" in d:
        t = d["result"]["tools"]
        out("  tools=%d empty_desc=%d names=%s" % (len(t), sum(1 for x in t if not (x.get("description") or "").strip()), [x["name"] for x in t]))
    stop(p, 3407)

    section("bundle notes (main.js)")
    s = open(os.path.join(os.path.dirname(BIN), "..", "nx-mcp", "main.js"), errors="ignore").read()
    i = s.find("function uV(t){")
    if i > 0:
        out("  uV(): " + s[max(0, i - 120):i + 760].replace("\n", " "))
    i = s.find("function p3(t,e){")
    if i > 0:
        out("  p3(): " + s[i:i + 640].replace("\n", " "))
    out("  " + ("OK: no listener left on 3405-3408" if not re.search(r":340[5-8]\s", subprocess.run(["ss", "-ltn"], capture_output=True, text=True).stdout) else "WARN: port still listening"))
    open(OUT, "w").write("\n".join(lines) + "\n")
    print("wrote", OUT, len(lines), "lines")


if __name__ == "__main__":
    main()