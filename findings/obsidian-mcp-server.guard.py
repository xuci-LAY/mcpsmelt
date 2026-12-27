#!/usr/bin/env python3
"""Transport probe for obsidian-mcp-server 3.1.5 (npm, 9,289/week; github.com/cyanheads/obsidian-mcp-server).

Why this exists: the ledger row says `needs_credentials` — a stdio run exits rc=1 with
`OBSIDIAN_API_KEY required`. The README also documents a Streamable HTTP transport
(`MCP_TRANSPORT_TYPE=http`, built on `@cyanheads/mcp-ts-core` 0.8.18), whose defaults live inside
the framework package rather than this repo. This script boots the real binary in HTTP mode with a
dummy key and records: where it binds by default, whether it refuses to start without a key,
which auth mode it runs in when MCP_AUTH_MODE is unset, what the Origin guard / CORS / Host
handling answer, and what the open discovery routes expose.

Prereqs (left in /tmp between shifts, not committed):
  npm i --prefix /tmp/obsinst obsidian-mcp-server@3.1.5

What is observed (saved to findings/obsidian-mcp-server.transport.txt):
  stdio default (no key) -> exit 1: `OBSIDIAN_API_KEY environment variable is required`
  MCP_TRANSPORT_TYPE=http MCP_HTTP_PORT=3404 OBSIDIAN_API_KEY=dummy (MCP_AUTH_MODE unset = none)
    * binds 127.0.0.1:3404 (default MCP_HTTP_HOST 127.0.0.1) -> non-loopback IP refused
    * GET / -> 200 HTML landing page (unauthenticated)
    * GET /healthz -> 200 {"status":"ok"}
    * GET /mcp (no SSE accept) -> 200 JSON: server, capabilities, framework, auth {mode: none}
    * POST /mcp no Authorization, no Origin -> Streamable HTTP initialize works; tools/list -> 14 tools
    * Origin guard (core httpTransport.js, LOOPBACK_ORIGIN_RE): Origin http://evil.example -> 403
      {"error":"Invalid origin. DNS rebinding protection."}; http://localhost:3404 and
      http://127.0.0.1:3404 pass; http://localhost.evil.example -> 403; OPTIONS preflight still
      answers 204 with Access-Control-Allow-Origin: * (cors middleware runs before the guard)
    * Host header is not checked: Host: rebind.evil.example:3404 with no Origin -> initialize works
    * MCP_HTTP_HOST=0.0.0.0 -> starts with auth mode none, reachable on the non-loopback IP;
      Origin guard still loopback-only; Host rebind still passes
    * MCP_AUTH_MODE=jwt without MCP_AUTH_SECRET_KEY -> refuses to start (config error)
    * MCP_ALLOWED_ORIGINS='*' -> starts with a warning that DNS-rebinding protection is disabled;
      Origin http://evil.example -> accepted

Run: python3 findings/obsidian-mcp-server.guard.py   (writes findings/obsidian-mcp-server.transport.txt)
"""
import datetime, http.client, json, os, re, signal, socket, subprocess, sys, time

BIN = os.environ.get("OBS_BIN", "/tmp/obsinst/node_modules/.bin/obsidian-mcp-server")
PORT = int(os.environ.get("OBS_PORT", "3404"))
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "obsidian-mcp-server.transport.txt")
INIT = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
    "protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "probe", "version": "0"}}})
NOTIFY = json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"})
TOOLS = json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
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


def base_env(extra=None):
    env = dict(os.environ, PATH="/usr/local/bin:/usr/bin:/bin:" + os.path.dirname(BIN), HOME="/tmp/obshome",
               OBSIDIAN_API_KEY="dummy", MCP_HTTP_PORT=str(PORT))
    env.pop("NODE_EXTRA_CA_CERTS", None)
    env.pop("MCP_TRANSPORT_TYPE", None)
    env.pop("MCP_AUTH_MODE", None)
    env.pop("MCP_ALLOWED_ORIGINS", None)
    env.pop("MCP_HTTP_HOST", None)
    if extra:
        env.update(extra)
    return env


def start(tag, extra):
    log = f"/tmp/obs_probe_{tag}.log"
    fh = open(log, "w")
    p = subprocess.Popen([BIN], env=base_env(extra), stdout=fh, stderr=subprocess.STDOUT, start_new_session=True)
    for _ in range(80):
        time.sleep(0.25)
        try:
            socket.create_connection(("127.0.0.1", PORT), 0.3).close()
            break
        except OSError:
            if p.poll() is not None:
                break
    return p, log


def stop(p):
    try:
        os.killpg(os.getpgid(p.pid), signal.SIGTERM)
    except Exception:
        pass
    try:
        p.wait(timeout=4)
    except Exception:
        pass
    time.sleep(0.3)


def ss(port):
    r = subprocess.run(["ss", "-ltnp"], capture_output=True, text=True).stdout
    return [re.sub(r"\s+", " ", l.strip()) for l in r.splitlines() if f":{port} " in l]


def req(path="/", method="POST", body=None, host=None, origin=None, bearer=None, ip="127.0.0.1", extra=None, port=None):
    c = http.client.HTTPConnection(ip, port or PORT, timeout=10)
    h = dict(HDRS) if method == "POST" and body is not None else {}
    if host:
        h["Host"] = host
    if origin:
        h["Origin"] = origin
    if bearer:
        h["Authorization"] = "Bearer " + bearer
    if extra:
        h.update(extra)
    try:
        c.request(method, path, body=body, headers=h)
        r = c.getresponse()
        data = r.read().decode("utf8", "replace")
        return r.status, dict((k.lower(), v) for k, v in r.getheaders()), data
    except Exception as e:
        return None, {}, f"<{type(e).__name__}: {e}>"
    finally:
        c.close()


def show(label, res, body_chars=400):
    st, h, body = res
    out(f"  {label} -> {st}")
    for k in ("content-type", "mcp-session-id", "www-authenticate", "access-control-allow-origin",
              "access-control-allow-methods", "access-control-allow-headers", "x-content-type-options"):
        if k in h:
            out(f"      {k}: {h[k]}")
    if body:
        out(f"      body: {body[:body_chars]!r}")


def summarize_log(log, keep=6):
    txt = open(log, errors="replace").read()
    msgs = []
    for ln in txt.splitlines():
        try:
            j = json.loads(ln)
            m = j.get("msg") or j.get("message") or ""
            lvl = j.get("level")
            if m and ("MCP_ALLOWED_ORIGINS" in m or "Starting" in m or "listening" in m.lower() or "Authentication" in m
                      or "landing" in m.lower() or lvl in (40, 50) or "Transport" in m):
                msgs.append(f"      [log {lvl}] {m[:220]}")
        except Exception:
            if ln.strip():
                msgs.append(f"      [log] {ln.strip()[:220]}")
    out("\n".join(msgs[:keep + 4]) if msgs else f"      [log] {txt.strip()[:400]!r}")


def main():
    os.makedirs("/tmp/obshome", exist_ok=True)
    now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8)))
    utc = datetime.datetime.now(datetime.timezone.utc)
    out("# obsidian-mcp-server 3.1.5 (npm) — Streamable HTTP transport (MCP_TRANSPORT_TYPE=http, @cyanheads/mcp-ts-core 0.8.18)")
    out(f"# date: {now:%Y-%m-%d %H:%M:%S} +08")
    out(f"# utc:  {utc:%Y-%m-%dT%H:%M:%SZ}")
    out(f"# host: non-loopback IP {NB}")
    out("# prereq: npm i --prefix /tmp/obsinst obsidian-mcp-server@3.1.5")
    out()

    out("## default transport (MCP_TRANSPORT_TYPE unset) = stdio, no OBSIDIAN_API_KEY")
    env = base_env()
    env.pop("OBSIDIAN_API_KEY", None)
    r = subprocess.run([BIN], env=env, capture_output=True, text=True, timeout=25, stdin=subprocess.DEVNULL)
    out(f"  exit {r.returncode}: {(r.stderr or r.stdout).strip()[:400]!r}")
    out()

    p, log = start("http", {"MCP_TRANSPORT_TYPE": "http"})
    out(f"## MCP_TRANSPORT_TYPE=http MCP_HTTP_PORT={PORT} (MCP_HTTP_HOST unset -> default), MCP_AUTH_MODE unset, OBSIDIAN_API_KEY=dummy")
    for l in ss(PORT):
        out("  LISTEN " + l)
    summarize_log(log)
    if NB:
        show(f"GET http://{NB}:{PORT}/healthz (non-loopback, no auth)", req("/healthz", method="GET", ip=NB))
    show("GET /healthz", req("/healthz", method="GET"))
    st, h, body = req("/", method="GET")
    out(f"  GET / -> {st} {h.get('content-type')} {len(body)} bytes; title={re.search(r'<title>(.*?)</title>', body).group(1) if '<title>' in body else None!r}; "
        f"mentions obsidian_get_note={'obsidian_get_note' in body}")
    show("GET /.well-known/mcp.json (server card)", req("/.well-known/mcp.json", method="GET"), 500)
    show("GET /.well-known/oauth-protected-resource", req("/.well-known/oauth-protected-resource", method="GET"), 300)
    show("GET /mcp (no Accept SSE, no auth)", req("/mcp", method="GET"), 700)
    out()

    out("## /mcp handshake (MCP_AUTH_MODE unset -> none, no Authorization header)")
    st, h, body = req("/mcp", body=INIT)
    out(f"  POST /mcp initialize -> {st}")
    for k in ("content-type", "mcp-session-id", "access-control-allow-origin"):
        if k in h:
            out(f"      {k}: {h[k]}")
    out(f"      body: {body[:500]!r}")
    sid = h.get("mcp-session-id")
    sh = {"Mcp-Session-Id": sid} if sid else {}
    st, h2, body2 = req("/mcp", body=TOOLS, extra=sh)
    out(f"  POST /mcp tools/list (session {('yes' if sid else 'none')}) -> {st}")
    out(f"      body: {body2[:300]!r}")
    m = re.search(r"data: (\{.*\})", body2) or re.search(r"^(\{.*\})$", body2.strip())
    ts = []
    try:
        j = json.loads(m.group(1)) if m else json.loads(body2)
        ts = j.get("result", {}).get("tools", [])
    except Exception:
        pass
    if ts:
        out(f"  tools/list parsed: {len(ts)} tools, {sum(1 for t in ts if not t.get('description'))} empty descriptions")
        out(f"      names: {[t['name'] for t in ts]}")
    show("POST /mcp tools/call unknown tool", req("/mcp", body=BADTOOL, extra=sh), 400)
    out()

    out("## Host / Origin / CORS")
    show("POST /mcp init + Origin http://evil.example", req("/mcp", body=INIT, origin="http://evil.example"), 200)
    show("POST /mcp init + Origin http://localhost.evil.example", req("/mcp", body=INIT, origin="http://localhost.evil.example"), 200)
    show("POST /mcp init + Origin http://localhost:3404", req("/mcp", body=INIT, origin="http://localhost:3404"), 160)
    show("POST /mcp init + Origin http://127.0.0.1:3404", req("/mcp", body=INIT, origin="http://127.0.0.1:3404"), 160)
    show("POST /mcp init + Host: rebind.evil.example:3404 (no Origin)", req("/mcp", body=INIT, host="rebind.evil.example:3404"), 160)
    show("GET /healthz + Origin evil", req("/healthz", method="GET", origin="http://evil.example"))
    show("OPTIONS /mcp Origin evil + ACRM POST", req("/mcp", method="OPTIONS", origin="http://evil.example",
                                                     extra={"Access-Control-Request-Method": "POST",
                                                            "Access-Control-Request-Headers": "content-type, mcp-session-id"}), 200)
    stop(p)
    out()

    out("## MCP_HTTP_HOST=0.0.0.0, MCP_AUTH_MODE unset")
    p, log = start("bind0", {"MCP_TRANSPORT_TYPE": "http", "MCP_HTTP_HOST": "0.0.0.0"})
    for l in ss(PORT):
        out("  LISTEN " + l)
    summarize_log(log, keep=3)
    if p.poll() is not None:
        out(f"  exited rc={p.returncode}: {open(log, errors='replace').read().strip()[-300:]!r}")
    else:
        if NB:
            show(f"GET http://{NB}:{PORT}/healthz (non-loopback)", req("/healthz", method="GET", ip=NB))
            show(f"POST http://{NB}:{PORT}/mcp init (non-loopback, no auth)", req("/mcp", body=INIT, ip=NB), 160)
            show(f"POST http://{NB}:{PORT}/mcp init + Origin evil", req("/mcp", body=INIT, origin="http://evil.example", ip=NB), 160)
            show(f"POST http://{NB}:{PORT}/mcp init + Host rebind (no Origin)", req("/mcp", body=INIT, host="rebind.evil.example:3404", ip=NB), 160)
        stop(p)
    out()

    out("## MCP_AUTH_MODE=jwt without MCP_AUTH_SECRET_KEY (DEBUG=true for the detail line)")
    p, log = start("jwt", {"MCP_TRANSPORT_TYPE": "http", "MCP_AUTH_MODE": "jwt", "DEBUG": "true"})
    time.sleep(1.0)
    if p.poll() is not None:
        txt = open(log, errors="replace").read()
        out(f"  exited rc={p.returncode}")
        hit = [l.strip() for l in txt.splitlines() if "MCP_AUTH_SECRET_KEY" in l or "Invalid application configuration" in l]
        out(f"  detail: {hit[:3]}")
        if not hit:
            out(f"  tail: {txt.strip()[-400:]!r}")
    else:
        out("  still running (unexpected)")
        stop(p)
    out()

    out("## OBSIDIAN_ENABLE_COMMANDS=true (command-palette pair is opt-in)")
    p, log = start("cmds", {"MCP_TRANSPORT_TYPE": "http", "OBSIDIAN_ENABLE_COMMANDS": "true"})
    st, h, body = req("/mcp", body=INIT)
    sid = h.get("mcp-session-id")
    st, h2, body2 = req("/mcp", body=TOOLS, extra={"Mcp-Session-Id": sid} if sid else {})
    try:
        j = json.loads(re.search(r"data: (\{.*\})", body2).group(1))
        names = [t["name"] for t in j.get("result", {}).get("tools", [])]
        out(f"  initialize -> {st}; tools/list -> {len(names)} tools: {names}")
    except Exception:
        out(f"  initialize -> {st}; tools/list raw: {body2[:300]!r}")
    stop(p)
    out()

    out("## MCP_ALLOWED_ORIGINS='*' (explicit opt-out of the Origin guard)")
    p, log = start("wild", {"MCP_TRANSPORT_TYPE": "http", "MCP_ALLOWED_ORIGINS": "*"})
    summarize_log(log, keep=3)
    show("POST /mcp init + Origin http://evil.example", req("/mcp", body=INIT, origin="http://evil.example"), 160)
    stop(p)
    out()

    out("## cleanup")
    out(f"listeners left on {PORT}: {len(ss(PORT))}")

    with open(OUT, "w", encoding="utf8") as fh:
        fh.write("\n".join(lines) + "\n")
    print(f"\nwrote {OUT} ({len(lines)} lines)")


if __name__ == "__main__":
    main()