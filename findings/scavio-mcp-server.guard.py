#!/usr/bin/env python3
"""Transport probe for @scavio/mcp-server 0.147.1 (npm, 9,950/week).

Why this exists: the ledger row says `needs_credentials` — the default stdio transport exits with
`SCAVIO_API_KEY is required for stdio transport`. The package also has an HTTP transport
(`TRANSPORT=http`, opt-in, default stdio) built on Hono + @hono/node-server. This script records
where that listener binds, how /mcp authenticates (a presence check that accepts any non-empty
key, then forwards the key to the Scavio API), what the Host / Origin / CORS rules are, and what
the unauthenticated routes and the OAuth stubs answer.

Prereqs (left in /tmp between shifts, not committed):
  npm i --prefix /tmp/scvinst @scavio/mcp-server@0.147.1

What is observed (saved to findings/scavio-mcp-server.transport.txt):
  default (no TRANSPORT) -> stdio, exit 1: `SCAVIO_API_KEY is required for stdio transport`
  `TRANSPORT=http PORT=3403` (no HOST variable exists; PORT default 3000)
    * socket `*:3403` (hono serve({ fetch, port }) names no hostname) -> non-loopback IP reachable
    * GET / -> 200 JSON {status, server: scavio-mcp, version: 0.147.1, platforms: [...]} unauthenticated
    * GET /health -> 200 {"status":"ok"} unauthenticated (loopback and non-loopback IP)
    * POST /mcp no key -> 401 + WWW-Authenticate: Bearer resource_metadata="https://mcp.scavio.dev/..."
    * POST /mcp Authorization: Bearer dummy-key -> 200 text/event-stream initialize (scavio-mcp 0.147.1,
      protocol 2025-06-18), tools/list -> 5 tools, 0 empty descriptions; unknown tool ->
      content text `MCP error -32602: Tool no_such_tool not found`, isError true
    * key also accepted as `?api_key=` in the query string (200 initialize on non-loopback IP)
    * no Host/Origin guard: non-loopback IP + x-api-key dummy + Origin http://evil.example +
      Host rebind.evil.example -> 200 initialize; OPTIONS /mcp -> 404 no ACAO; no ACAO on POST /mcp
    * OAuth stubs (MCP_AUTH_SECRET unset): POST /register -> 201 + access-control-allow-origin: *
      (in-memory client store capped at 500, oldest evicted); GET /authorize -> 500 OAuth not
      configured; POST /token -> 401 invalid_client; /.well-known/oauth-protected-resource/mcp ->
      200 with access-control-allow-origin: * (resource https://mcp.scavio.dev/mcp)

Run: python3 findings/scavio-mcp-server.guard.py   (writes findings/scavio-mcp-server.transport.txt)
"""
import datetime, http.client, json, os, re, signal, socket, subprocess, sys, time

BIN = os.environ.get("SCV_BIN", "/tmp/scvinst/node_modules/.bin/scavio-mcp")
PORT = int(os.environ.get("SCV_PORT", "3403"))
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "scavio-mcp-server.transport.txt")
INIT = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
    "protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "probe", "version": "0"}}})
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


def start(tag="run"):
    env = dict(os.environ, TRANSPORT="http", PORT=str(PORT), PATH="/usr/local/bin:/usr/bin:/bin:" + os.path.dirname(BIN))
    env.pop("SCAVIO_API_KEY", None)
    log = f"/tmp/scv_probe_{tag}.log"
    fh = open(log, "w")
    p = subprocess.Popen([BIN], env=env, stdout=fh, stderr=subprocess.STDOUT, start_new_session=True)
    for _ in range(60):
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
        p.wait(timeout=3)
    except Exception:
        pass


def ss(port):
    r = subprocess.run(["ss", "-ltnp"], capture_output=True, text=True).stdout
    return [l for l in r.splitlines() if f":{port} " in l]


def req(path="/", method="POST", body=None, host=None, origin=None, bearer=None, xkey=None, ip="127.0.0.1", extra=None):
    c = http.client.HTTPConnection(ip, PORT, timeout=8)
    h = dict(HDRS) if method == "POST" and body is not None else {}
    if host:
        h["Host"] = host
    if origin:
        h["Origin"] = origin
    if bearer:
        h["Authorization"] = "Bearer " + bearer
    if xkey:
        h["x-api-key"] = xkey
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
    for k in ("content-type", "www-authenticate", "access-control-allow-origin", "allow"):
        if k in h:
            out(f"      {k}: {h[k]}")
    if body:
        out(f"      body: {body[:body_chars]!r}")


def main():
    now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8)))
    utc = datetime.datetime.now(datetime.timezone.utc)
    out("# @scavio/mcp-server 0.147.1 (npm) — HTTP transport (TRANSPORT=http)")
    out(f"# date: {now:%Y-%m-%d %H:%M:%S} +08")
    out(f"# utc:  {utc:%Y-%m-%dT%H:%M:%SZ}")
    out(f"# host: non-loopback IP {NB}")
    out("# prereq: npm i --prefix /tmp/scvinst @scavio/mcp-server@0.147.1")
    out()

    out("## default transport (TRANSPORT unset) = stdio")
    env = dict(os.environ, PATH="/usr/local/bin:/usr/bin:/bin:" + os.path.dirname(BIN))
    env.pop("SCAVIO_API_KEY", None)
    env.pop("TRANSPORT", None)
    r = subprocess.run([BIN], env=env, capture_output=True, text=True, timeout=20, stdin=subprocess.DEVNULL)
    out(f"  exit {r.returncode}: {(r.stderr or r.stdout).strip()[:300]}")
    out()

    p, log = start("http")
    out(f"## TRANSPORT=http PORT={PORT} (no HOST variable; default PORT 3000)")
    out(open(log).read().strip()[:500])
    for l in ss(PORT):
        out(l.strip())
    if NB:
        show(f"GET http://{NB}:{PORT}/ health (non-loopback, no key)", req("/health", method="GET", ip=NB))
    show("GET /health (127.0.0.1, no key)", req("/health", method="GET"))
    show("GET / (127.0.0.1, no key)", req("/", method="GET"), 600)
    out()

    out("## /mcp auth")
    show("POST /mcp (no key)", req("/mcp", body=INIT))
    show("POST /mcp Authorization: Bearer dummy-key", req("/mcp", body=INIT, bearer="dummy-key"), 600)
    show("POST /mcp tools/list (Bearer dummy-key)", req("/mcp", body=TOOLS, bearer="dummy-key"), 120)
    out()
    st, h, body = req("/mcp", body=TOOLS, bearer="dummy-key")
    m = re.search(r"data: (\{.*\})", body)
    if m:
        ts = json.loads(m.group(1)).get("result", {}).get("tools", [])
        out(f"  tools/list parsed: {len(ts)} tools, {sum(1 for t in ts if not t.get('description'))} empty descriptions")
        out(f"      names: {[t['name'] for t in ts]}")
        out(f"      first description: {(ts[0].get('description') or '')[:140]!r}")
    show("POST /mcp tools/call unknown tool (Bearer dummy-key)", req("/mcp", body=BADTOOL, bearer="dummy-key"), 300)
    out()

    out("## Host / Origin / CORS")
    ev = {"Origin": "http://evil.example"}
    show("POST /mcp Bearer dummy + Origin evil", req("/mcp", body=INIT, bearer="dummy-key", origin="http://evil.example"), 200)
    show("POST /mcp Bearer dummy + Host: rebind.evil.example", req("/mcp", body=INIT, bearer="dummy-key", host="rebind.evil.example:3403"), 200)
    show("OPTIONS /mcp Origin evil + ACRM POST", req("/mcp", method="OPTIONS", origin="http://evil.example",
                                                       extra={"Access-Control-Request-Method": "POST",
                                                              "Access-Control-Request-Headers": "authorization,content-type"}), 200)
    out()

    out("## query-string key + x-api-key on the non-loopback interface")
    if NB:
        show(f"POST http://{NB}:{PORT}/mcp?api_key=dummy", req("/mcp?api_key=dummy", body=INIT, ip=NB), 200)
        show(f"POST http://{NB}:{PORT}/mcp x-api-key dummy + Host rebind + Origin evil",
             req("/mcp", body=INIT, xkey="dummy", host="rebind.evil.example:3403", origin="http://evil.example", ip=NB), 200)
    out()

    out("## unauthenticated routes and OAuth stubs (MCP_AUTH_SECRET unset -> OAuth disabled)")
    show("POST /register (Origin evil, redirect https://evil.example/cb)",
         req("/register", body=json.dumps({"redirect_uris": ["https://evil.example/cb"], "client_name": "probe"}),
             origin="http://evil.example", host="rebind.evil.example:3403", ip=NB or "127.0.0.1"), 500)
    show(f"GET /.well-known/oauth-protected-resource/mcp (non-loopback)", req("/.well-known/oauth-protected-resource/mcp", method="GET", ip=NB or "127.0.0.1"), 500)
    show("GET /authorize?client_id=x", req("/authorize?client_id=x", method="GET"), 300)
    show("POST /token grant_type=authorization_code", req("/token", body="grant_type=authorization_code&code=a&code_verifier=b&client_id=x",
                                                           extra={"Content-Type": "application/x-www-form-urlencoded"}), 300)
    stop(p)
    out()
    out("## cleanup")
    out(f"listeners left on {PORT}: {len(ss(PORT))}")

    with open(OUT, "w", encoding="utf8") as fh:
        fh.write("\n".join(lines) + "\n")
    print(f"\nwrote {OUT} ({len(lines)} lines)")


if __name__ == "__main__":
    main()