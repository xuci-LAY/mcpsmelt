#!/usr/bin/env python3
"""Transport probe for freee-mcp 0.43.0 (npm, freee/freee-mcp) — the remote-mode bin `freee-remote-mcp`.

Why this exists: the ledger row for freee-mcp says `needs_credentials` because the default
stdio bin refuses to start without a freee login. But the package also ships `freee-remote-mcp`,
a deployment server (OAuth authorization server + Streamable HTTP MCP) meant to be run by an
operator. This script starts that server with dummy (self-chosen) configuration and records what
it binds and what it accepts.

Prereqs (left in /tmp between shifts, not committed):
  npm i --prefix /tmp/freeeinst freee-mcp@0.43.0
  a Redis-compatible stub on 127.0.0.1:6399 (the server refuses to start without Redis; a ~40 line
  RESP stub answering +PONG/+OK/INFO is enough — the script writes one to /tmp/freee_redis_stub.py)

What is observed (saved to findings/freee-mcp.transport.txt):
  * socket is *:PORT (all interfaces); the bundle reads PORT but no HOST / bind-address variable
  * no token: POST /mcp -> 401 + WWW-Authenticate: Bearer ... resource_metadata=.../oauth-protected-resource/mcp
  * RFC 9728 /.well-known/oauth-protected-resource/mcp -> 200 (ACAO *); /.well-known/oauth-authorization-server -> 200
  * a token signed HS256 with the configured JWT_SECRET and sub/scope/client_id claims is accepted:
    initialize 200 (text/event-stream, serverInfo freee 0.43.0, protocol 2025-06-18), tools/list -> 15 tools
  * unknown tool -> JSON-RPC -32602; tool call freee_server_info works with the dummy token
  * foreign Origin / rebound Host / non-loopback IP without a token -> 401 (the bearer check, no Host/Origin guard)
  * preflight with foreign Origin -> 204, Allow-Methods GET,POST,DELETE, no Access-Control-Allow-Origin
  * tokens with alg=none or RS256 -> 500 {"error":"server_error"} instead of 401 (JOSE errors outside the mapped list)

Run: python3 findings/freee-mcp.guard.py   (writes findings/freee-mcp.transport.txt)
"""
import base64, hashlib, hmac, json, os, socket, subprocess, sys, time, urllib.request, urllib.error

PORT = int(os.environ.get("FREEE_PORT", "3999"))
BIN = os.environ.get("FREEE_BIN", "/tmp/freeeinst/node_modules/.bin/freee-remote-mcp")
SECRET = "a1b2c3d4" * 8
REDIS_PORT = 6399
BASE = f"http://127.0.0.1:{PORT}"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "freee-mcp.transport.txt")

def b64(b): return base64.urlsafe_b64encode(b).rstrip(b"=").decode()

def jwt(alg, key, payload):
    h = b64(json.dumps({"alg": alg, "typ": "JWT"}).encode())
    p = b64(json.dumps(payload).encode())
    s = b64(hmac.new(key.encode(), f"{h}.{p}".encode(), hashlib.sha256).digest()) if alg == "HS256" else "AAAA"
    return f"{h}.{p}.{s}"

def http(method, path, headers=None, body=None, host="127.0.0.1"):
    req = urllib.request.Request(http_url(path, host), data=body, method=method)
    for k, v in (headers or {}).items():
        req.add_header(k, v)
    try:
        with urllib.request.urlopen(req, timeout=6) as r:
            return r.status, dict(r.headers), r.read().decode("utf8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers), e.read().decode("utf8", "replace")
    except Exception as e:
        return None, {}, f"{type(e).__name__}: {e}"

def http_url(path, host):
    return f"http://{host}:{PORT}{path}"

def start_redis_stub():
    s = socket.socket()
    try:
        s.connect(("127.0.0.1", REDIS_PORT)); s.close(); return None
    except OSError:
        pass
    code = r'''
import socket, threading
def handle(c):
    buf=b""
    try:
        while True:
            d=c.recv(65536)
            if not d: break
            buf+=d
            while buf[:1]==b"*":
                i=buf.find(b"\r\n")
                if i<0: break
                n=int(buf[1:i]); pos=i+2; parts=[]; ok=True
                for _ in range(n):
                    j=buf.find(b"\r\n",pos)
                    if j<0: ok=False; break
                    ln=int(buf[pos+1:j]); parts.append(buf[j+2:j+2+ln]); pos=j+2+ln+2
                if not ok: break
                buf=buf[pos:]; cmd=(parts[0].decode("latin1").upper() if parts else "")
                if cmd=="PING": c.sendall(b"+PONG\r\n")
                elif cmd=="INFO":
                    v=b"# Server\r\nredis_version:7.2.0\r\n"; c.sendall(b"$"+str(len(v)).encode()+b"\r\n"+v+b"\r\n")
                elif cmd=="GET": c.sendall(b"$-1\r\n")
                elif cmd in ("EXISTS","DEL","TTL"): c.sendall(b":0\r\n")
                else: c.sendall(b"+OK\r\n")
    except Exception: pass
    finally: c.close()
s=socket.socket(); s.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1); s.bind(("127.0.0.1",%d)); s.listen(50)
while True:
    c,_=s.accept(); threading.Thread(target=handle,args=(c,),daemon=True).start()
''' % REDIS_PORT
    open("/tmp/freee_redis_stub.py", "w").write(code)
    return subprocess.Popen([sys.executable, "/tmp/freee_redis_stub.py"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)

def main():
    lines = []
    def rec(s=""): lines.append(s); print(s)
    rec("# freee-mcp 0.43.0 (npm, freee/freee-mcp) — bin `freee-remote-mcp` (remote deployment mode)")
    rec(f"# date: {time.strftime('%Y-%m-%d %H:%M:%S %Z')}")
    stamp = subprocess.run(["date", "-u", "+%Y-%m-%dT%H:%M:%SZ"], capture_output=True, text=True).stdout.strip()
    rec(f"# utc:  {stamp}")
    rec("# start: env ISSUER_URL=http://127.0.0.1:3999 JWT_SECRET=<64 hex> FREEE_CLIENT_ID=dummy FREEE_CLIENT_SECRET=dummy PORT=3999 REDIS_URL=redis://127.0.0.1:6399 RATE_LIMIT_ENABLED=false freee-remote-mcp")
    rec("# note:  without a 32+ char JWT_SECRET it exits: `Invalid environment configuration: JWT_SECRET: JWT_SECRET must be at least 32 characters`")
    rec("#        without Redis it exits after 3 retries: `Failed to connect to Redis. Make sure Redis is running.`")
    rec("")
    stub = start_redis_stub()
    env = dict(os.environ, ISSUER_URL=BASE, JWT_SECRET=SECRET, FREEE_CLIENT_ID="dummy", FREEE_CLIENT_SECRET="dummy",
               PORT=str(PORT), REDIS_URL=f"redis://127.0.0.1:{REDIS_PORT}", RATE_LIMIT_ENABLED="false")
    log = open("/tmp/freee_remote_probe.log", "w")
    srv = subprocess.Popen([BIN], env=env, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
    try:
        time.sleep(6)
        rec("## listening sockets (ss -ltnp | grep :PORT)")
        ss = subprocess.run(f"ss -ltnp 2>/dev/null | grep ':{PORT} '", shell=True, capture_output=True, text=True).stdout
        rec(ss.strip() or "(none)")
        rec("")
        rec("## startup log (level + msg)")
        for l in open("/tmp/freee_remote_probe.log").read().splitlines():
            try:
                d = json.loads(l); rec(f"  {d.get('level')} {d.get('msg')}")
            except Exception: rec("  " + l[:160])
        rec("")
        init_body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "mcpsmelt", "version": "0"}}}).encode()
        hdr = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
        rec("## no credential")
        for label, m, path, h, b in [
            ("POST /mcp initialize", "POST", "/mcp", hdr, init_body),
            ("GET /mcp", "GET", "/mcp", {}, None),
            ("POST /mcp tools/list", "POST", "/mcp", hdr, b'{"jsonrpc":"2.0","id":7,"method":"tools/list"}'),
            ("POST /mcp Bearer not.a.jwt", "POST", "/mcp", dict(hdr, Authorization="Bearer not.a.jwt"), b"{}"),
            ("POST /mcp Origin http://evil.example", "POST", "/mcp", dict(hdr, Origin="http://evil.example"), b"{}"),
            ("OPTIONS /mcp preflight Origin http://evil.example", "OPTIONS", "/mcp", {"Origin": "http://evil.example", "Access-Control-Request-Method": "POST", "Access-Control-Request-Headers": "authorization,content-type"}, None),
            ("GET /.well-known/oauth-protected-resource", "GET", "/.well-known/oauth-protected-resource", {}, None),
            ("GET /.well-known/oauth-protected-resource/mcp", "GET", "/.well-known/oauth-protected-resource/mcp", {}, None),
            ("GET /.well-known/oauth-authorization-server", "GET", "/.well-known/oauth-authorization-server", {}, None),
            ("GET /", "GET", "/", {}, None),
            ("GET /healthz", "GET", "/healthz", {}, None),
        ]:
            st, hd, bd = http(m, path, h, b)
            pick = {k: v for k, v in hd.items() if k.lower() in ("www-authenticate", "access-control-allow-origin", "access-control-allow-methods", "access-control-allow-headers", "content-type", "vary")}
            rec(f"### {label}")
            rec(f"  -> {st} {json.dumps(pick, ensure_ascii=False)}")
            rec(f"  body: {bd[:300].replace(chr(10), ' ')}")
        st, hd, bd = http("POST", "/mcp", {"Host": f"rebind.evil.example:{PORT}", **hdr}, b"{}")
        rec("### POST /mcp with Host: rebind.evil.example (no token)")
        rec(f"  -> {st} {bd[:160]}")
        ip = subprocess.run("hostname -I | awk '{print $1}'", shell=True, capture_output=True, text=True).stdout.strip()
        st, hd, bd = http("POST", "/mcp", hdr, b"{}", host=ip)
        rec(f"### POST /mcp via non-loopback IP {ip}:{PORT} (no token)")
        rec(f"  -> {st} {bd[:160]}")
        rec("")
        rec("## token checks (HS256; the server signs its own access tokens with JWT_SECRET)")
        claims = {"sub": "probe", "iss": BASE, "aud": BASE, "client_id": "probe-client", "scope": "mcp:read mcp:write", "iat": 1798327300, "exp": 9999999999}
        checks = [
            ("alg=none token", b64(json.dumps({"alg": "none", "typ": "JWT"}).encode()) + "." + b64(json.dumps(claims).encode()) + "."),
            ("RS256 token (dummy signature)", jwt("RS256", "x", claims)),
            ("HS256 wrong secret", jwt("HS256", "wrong-secret-wrong-secret-wrong", claims)),
            ("HS256 wrong iss", jwt("HS256", SECRET, dict(claims, iss="http://evil.example"))),
            ("HS256 missing client_id/scope", jwt("HS256", SECRET, {"sub": "probe", "iss": BASE, "aud": BASE})),
        ]
        for label, tok in checks:
            st, hd, bd = http("POST", "/mcp", dict(hdr, Authorization=f"Bearer {tok}"), b'{"jsonrpc":"2.0","id":2,"method":"tools/list"}')
            rec(f"### {label} -> {st} {bd[:200].strip()}")
        good = jwt("HS256", SECRET, claims)
        st, hd, bd = http("POST", "/mcp", dict(hdr, Authorization=f"Bearer {good}"), init_body)
        rec(f"### HS256 signed with the configured JWT_SECRET, full claims -> initialize {st} {(hd.get('Content-Type') or hd.get('content-type'))}")
        rec(f"  body: {bd[:420].replace(chr(10), ' ')}")
        st, hd, bd = http("POST", "/mcp", dict(hdr, Authorization=f"Bearer {good}"), b'{"jsonrpc":"2.0","id":3,"method":"tools/list"}')
        tools = []
        for l in bd.splitlines():
            if l.startswith("data:"):
                tools = json.loads(l[5:]).get("result", {}).get("tools", [])
        rec(f"### HS256 full claims -> tools/list {st}: {len(tools)} tools, empty descriptions {sum(1 for t in tools if not (t.get('description') or '').strip())}")
        rec("  names: " + ", ".join(t["name"] for t in tools))
        st, hd, bd = http("POST", "/mcp", dict(hdr, Authorization=f"Bearer {good}"), b'{"jsonrpc":"2.0","id":4,"method":"tools/call","params":{"name":"mcpsmelt_tool_that_does_not_exist","arguments":{}}}')
        rec(f"### unknown tool -> {st} {bd[:260].replace(chr(10), ' ')}")
        st, hd, bd = http("POST", "/mcp", dict(hdr, Authorization=f"Bearer {good}"), b'{"jsonrpc":"2.0","id":5,"method":"tools/call","params":{"name":"freee_server_info","arguments":{}}}')
        rec(f"### tools/call freee_server_info -> {st} {bd[:260].replace(chr(10), ' ')}")
        rec("")
        bpath = "/tmp/freeeinst/node_modules/freee-mcp/bin/freee-remote-mcp.js"
        if os.path.exists(bpath):
            src = open(bpath, encoding="utf8").read()
            import re
            envs = sorted(set(re.findall(r"process\.env\.([A-Z_]+)", src)))
            rec("## process.env names read by the bundle (no HOST / bind-address variable, only PORT)")
            rec("  " + ", ".join(envs))
    finally:
        for p in (srv, stub):
            if p:
                try: p.terminate()
                except Exception: pass
        log.close()
        open(OUT, "w", encoding="utf8").write("\n".join(lines) + "\n")
        print(f"wrote {OUT} ({len(lines)} lines)")

if __name__ == "__main__":
    main()
