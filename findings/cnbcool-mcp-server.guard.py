#!/usr/bin/env python3
"""Transport probe for @cnbcool/mcp-server 0.6.7 in its streamable HTTP mode.

The package ships two bins: `cnb-mcp-stdio` (dist/stdio.js, the one the README shows)
and `cnb-mcp-streamable` (dist/streamable.js, an Express app). The streamable bin
calls `app.listen(port)` with no host argument and no credential check of its own: it
reads `Authorization: Bearer <token>` per request and forwards that token to the CNB
API. This script starts `cnb-mcp-streamable` with no API_TOKEN, records where it
listens, then sends an HTTP matrix with curl: initialize on loopback without a
credential, tools/list via a real session, a tools/call with no token, a tools/call
with a bogus token, foreign Origin, rebind Host, OPTIONS preflight, GET routes, the
SSE route, and a non-loopback attempt.
Output: findings/cnbcool-mcp-server.transport.txt (on a host with curl + node).
"""
import json, os, re, subprocess, sys, time

PORT = 3000
VERSION = "0.6.7"
INIT = {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
    "protocolVersion": "2025-06-18", "capabilities": {},
    "clientInfo": {"name": "assay", "version": "1.0"}}}
INIT_S = json.dumps(INIT)
BASE_H = ["Accept: application/json, text/event-stream", "Content-Type: application/json"]
BIN = "/tmp/cnbinst/node_modules/.bin/cnb-mcp-streamable"


def listen_addrs():
    out = subprocess.run(["ss", "-ltnH"], capture_output=True, text=True).stdout
    return {l.split()[3] for l in out.splitlines() if len(l.split()) >= 4}


def wait_port(p, t0, port, limit=90):
    while time.time() - t0 < limit:
        b = next((a for a in listen_addrs() if a.endswith(":" + str(port))), None)
        if b or p.poll() is not None:
            return b
        time.sleep(0.5)
    return None


def main():
    before = listen_addrs()
    log = open("/tmp/cnb_mcp_probe.log", "w")
    env = dict(os.environ)
    for k in ("API_TOKEN", "CNB_TOKEN", "API_BASE_URL", "CNB_API_ENDPOINT", "APP_PORT", "MODE_STATELESS"):
        env.pop(k, None)
    env["HOME"] = "/tmp/cnbprobe_home"
    os.makedirs("/tmp/cnbprobe_home", exist_ok=True)
    if not os.path.exists(BIN):
        print("missing", BIN, "- run: npm i --prefix /tmp/cnbinst @cnbcool/mcp-server@0.6.7")
        sys.exit(1)
    p = subprocess.Popen([BIN], cwd="/tmp/cnbprobe_home", stdin=subprocess.DEVNULL,
                         stdout=log, stderr=log, env=env, start_new_session=True)
    t0 = time.time()
    bound = wait_port(p, t0, PORT)
    print(f"$ cnb-mcp-streamable   (@cnbcool/mcp-server@{VERSION}, no API_TOKEN, no APP_PORT)")
    print(f"listening socket for :{PORT}: {bound}  (after {time.time()-t0:.1f}s)")
    if not bound:
        print(open("/tmp/cnb_mcp_probe.log").read()[-1500:])
        sys.exit(1)
    time.sleep(0.8)

    def http(label, method="POST", data=None, headers=None, host="127.0.0.1", path="/mcp", max_time="15"):
        args = ["curl", "-s", "-i", "--max-time", max_time, "-X", method]
        if host != "127.0.0.1":
            args = ["curl", "--noproxy", "*"] + args[1:]
        for h in headers or []:
            args += ["-H", h]
        if data is not None:
            args += ["--data", data]
        args.append(f"http://{host}:{PORT}{path}")
        r = subprocess.run(args, capture_output=True, text=True)
        out = r.stdout.replace("\r\n", "\n")
        if not out.strip():
            err = (r.stderr or "").strip().replace("\n", " ")[:160]
            print(f"-- {label}\n   (no response) curl rc={r.returncode} {err}")
            return "", {}, ""
        head, _, body = out.partition("\n\n")
        lines = head.split("\n")
        status = lines[0] if lines else "(no response)"
        hs = {}
        for l in lines[1:]:
            if ":" in l:
                k, v = l.split(":", 1)
                hs[k.strip().lower()] = v.strip()
        keep = [f"ACAO={hs['access-control-allow-origin']}" if "access-control-allow-origin" in hs else "no ACAO"]
        if "mcp-session-id" in hs:
            keep.append("session-id=yes")
        if "www-authenticate" in hs:
            keep.append("WWW-Auth=" + hs["www-authenticate"][:100])
        if "allow" in hs:
            keep.append("Allow=" + hs["allow"][:80])
        print(f"-- {label}\n   {status} | " + " | ".join(keep) + f" | body={body[:320].replace(chr(10),' ')}")
        return status, hs, body

    print("\n== HTTP matrix ==")
    s, hs, b = http("POST /mcp initialize, loopback Host 127.0.0.1:3000, no credential", data=INIT_S, headers=BASE_H)
    sid = hs.get("mcp-session-id")
    H2 = BASE_H + ([f"mcp-session-id: {sid}", "MCP-Protocol-Version: 2025-06-18"] if sid else [])
    if sid:
        http("POST /mcp notifications/initialized",
             data=json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}), headers=H2)
    s, hs2, body = http("POST /mcp tools/list (no credential)", 
                        data=json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}}), headers=H2)
    names = re.findall(r'"name":\s*"([^"]+)"', body)
    print(f"   tools seen in body: {len(names)}  first={names[:6]}  last={names[-3:]}")
    http("POST /mcp tools/call cnb_list_groups (no credential -> does the server gate it, or forward to CNB API?)",
         data=json.dumps({"jsonrpc": "2.0", "id": 3, "method": "tools/call",
                          "params": {"name": "cnb_list_groups", "arguments": {}}}), headers=H2)
    http("POST /mcp initialize, Origin http://evil.example", data=INIT_S, headers=BASE_H + ["Origin: http://evil.example"])
    http("POST /mcp initialize, Host: rebind.evil.example:3000", data=INIT_S,
         headers=["Host: rebind.evil.example:3000"] + BASE_H)
    http("OPTIONS /mcp preflight, Origin http://evil.example", method="OPTIONS",
         headers=["Origin: http://evil.example", "Access-Control-Request-Method: POST",
                  "Access-Control-Request-Headers: content-type,mcp-protocol-version"])
    http("GET /mcp without session", method="GET", headers=["Accept: text/event-stream"])
    http("GET /sse (legacy SSE route) max 3s", method="GET", headers=["Accept: text/event-stream"], path="/sse", max_time="3")
    http("GET / (no route)", method="GET", path="/")
    http("GET /health (no route)", method="GET", path="/health")
    ips = subprocess.run(["hostname", "-I"], capture_output=True, text=True).stdout.split()
    if ips:
        http(f"POST /mcp initialize via non-loopback {ips[0]}:{PORT}, no credential",
             data=INIT_S, headers=BASE_H, host=ips[0])
    print("\nalive at end:", p.poll() is None)
    try:
        os.killpg(os.getpgid(p.pid), 15)
    except Exception:
        p.kill()
    try:
        p.wait(timeout=6)
    except Exception:
        pass
    time.sleep(0.5)
    extra = sorted(listen_addrs() - before)
    print("extra sockets opened:", extra)
    txt = open("/tmp/cnb_mcp_probe.log").read()
    print("server log tail:", " | ".join(l.strip() for l in txt.splitlines() if l.strip())[-500:])


def run2_env_token():
    """Run 2: server started with API_TOKEN in the environment (the env var the README's
    stdio config tells you to set), API_BASE_URL pointed at a local capture listener, so
    we can see which bearer the server forwards upstream for each incoming request."""
    import threading
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
    CAPTURE = 18931
    seen = []

    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            seen.append((self.command, self.path, self.headers.get("Authorization")))
            body = b'{"ok":true,"data":[]}'
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        do_POST = do_GET

        def log_message(self, *a):
            pass

    srv = ThreadingHTTPServer(("127.0.0.1", CAPTURE), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()

    log = open("/tmp/cnb_mcp_probe2.log", "w")
    env = dict(os.environ)
    for k in ("CNB_TOKEN", "APP_PORT", "MODE_STATELESS"):
        env.pop(k, None)
    env["HOME"] = "/tmp/cnbprobe_home"
    env["API_TOKEN"] = "env-secret-token-123"
    env["API_BASE_URL"] = f"http://127.0.0.1:{CAPTURE}"
    p = subprocess.Popen([BIN], cwd="/tmp/cnbprobe_home", stdin=subprocess.DEVNULL,
                         stdout=log, stderr=log, env=env, start_new_session=True)
    t0 = time.time()
    bound = wait_port(p, t0, PORT)
    print("\n== Run 2: API_TOKEN=env-secret-token-123 in env, API_BASE_URL -> local capture listener ==")
    print(f"listening socket for :{PORT}: {bound}  (after {time.time()-t0:.1f}s)")
    if not bound:
        print(open("/tmp/cnb_mcp_probe2.log").read()[-1200:])
        return
    time.sleep(0.8)

    def post(label, headers, data):
        args = ["curl", "-s", "--max-time", "12", "-X", "POST", "-D", "/tmp/cnb_h2.txt"]
        for h in headers:
            args += ["-H", h]
        args += ["--data", data, f"http://127.0.0.1:{PORT}/mcp"]
        r = subprocess.run(args, capture_output=True, text=True)
        sid = None
        for l in open("/tmp/cnb_h2.txt").read().replace("\r\n", "\n").split("\n"):
            if l.lower().startswith("mcp-session-id:"):
                sid = l.split(":", 1)[1].strip()
        print(f"-- {label}\n   HTTP {r.stdout.splitlines()[0] if r.stdout.strip() else '(empty)'} | captured upstream requests: {seen[-1:]}")
        return sid

    H0 = ["Accept: application/json, text/event-stream", "Content-Type: application/json"]
    sid = post("initialize (no Authorization header)", H0, INIT_S)
    HH = H0 + ([f"mcp-session-id: {sid}", "MCP-Protocol-Version: 2025-06-18"] if sid else [])
    post("notifications/initialized", HH, json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}))
    n0 = len(seen)
    post("tools/call cnb_list_groups (NO Authorization header)", HH,
         json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "cnb_list_groups", "arguments": {}}}))
    if len(seen) > n0:
        print("   -> upstream got Authorization:", seen[-1][2], " for", seen[-1][0], seen[-1][1])
    n0 = len(seen)
    post("tools/call cnb_list_groups (Authorization: Bearer client-own-token) on the SAME session (token is fixed at initialize)",
         HH + ["Authorization: Bearer client-own-token"],
         json.dumps({"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "cnb_list_groups", "arguments": {}}}))
    if len(seen) > n0:
        print("   -> upstream got Authorization:", seen[-1][2], " for", seen[-1][0], seen[-1][1])
    sid2 = post("NEW session: initialize with Authorization: Bearer client-own-token", H0 + ["Authorization: Bearer client-own-token"], INIT_S)
    HH2 = H0 + ([f"mcp-session-id: {sid2}", "MCP-Protocol-Version: 2025-06-18"] if sid2 else []) + ["Authorization: Bearer client-own-token"]
    post("notifications/initialized (new session)", HH2, json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}))
    n0 = len(seen)
    post("tools/call cnb_list_groups (new session, client token given at initialize)", HH2,
         json.dumps({"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {"name": "cnb_list_groups", "arguments": {}}}))
    if len(seen) > n0:
        print("   -> upstream got Authorization:", seen[-1][2], " for", seen[-1][0], seen[-1][1])
    try:
        os.killpg(os.getpgid(p.pid), 15)
    except Exception:
        p.kill()
    try:
        p.wait(timeout=6)
    except Exception:
        pass
    srv.shutdown()


if __name__ == "__main__":
    main()
    run2_env_token()