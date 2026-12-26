#!/usr/bin/env python3
"""Transport probe for @trycompai/mcp-server 0.7.25 `serve` (Streamable HTTP).

The CLI has two subcommands: `start` (stdio) and `serve` (Streamable HTTP, default
127.0.0.1:2718). `serve` is built on the MCP SDK's `createMcpExpressApp({ host })`
plus its own guard in cli/serve/security.ts:
  * Origin, when present, must be http:// or https:// with hostname in
    {127.0.0.1, localhost, [::1]} -> else 403 "Origin not allowed";
  * non-loopback --host binds require an `apikey` request header on every request
    (401 "An apikey request header is required"), or `--disable-static-auth` forces
    that requirement on loopback too;
  * the CLI `--apikey` is only leant to loopback clients (not forwarded upstream
    for non-loopback binds).
This script runs three configurations and records the HTTP matrix with curl:
  A. default `serve` (loopback 127.0.0.1:2718, no --apikey)
  B. `serve --host 0.0.0.0 --apikey cli-secret-123`
  C. `serve --disable-static-auth` on loopback
Output: findings/trycompai-mcp-server.transport.txt (host with curl + node).
"""
import json, os, re, subprocess, sys, time

PORT = 2718
VERSION = "0.7.25"
INIT = {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
    "protocolVersion": "2025-06-18", "capabilities": {},
    "clientInfo": {"name": "assay", "version": "1.0"}}}
INIT_S = json.dumps(INIT)
BASE_H = ["Accept: application/json, text/event-stream", "Content-Type: application/json"]
BIN = "/tmp/tcinst/node_modules/.bin/mcp-server"
HOME = "/tmp/tcprobe_home"


def listen_addrs():
    out = subprocess.run(["ss", "-ltnH"], capture_output=True, text=True).stdout
    return {l.split()[3] for l in out.splitlines() if len(l.split()) >= 4}


def wait_port(p, t0, port, limit=60):
    while time.time() - t0 < limit:
        b = next((a for a in listen_addrs() if a.endswith(":" + str(port))), None)
        if b or p.poll() is not None:
            return b
        time.sleep(0.5)
    return None


def stop(p):
    try:
        os.killpg(os.getpgid(p.pid), 15)
    except Exception:
        p.kill()
    try:
        p.wait(timeout=6)
    except Exception:
        pass


def http(label, port=PORT, method="POST", data=None, headers=None, host="127.0.0.1", path="/mcp", max_time="15"):
    args = ["curl", "-s", "-i", "--max-time", max_time, "-X", method]
    if host != "127.0.0.1":
        args = ["curl", "--noproxy", "*"] + args[1:]
    for h in headers or []:
        args += ["-H", h]
    if data is not None:
        args += ["--data", data]
    args.append(f"http://{host}:{port}{path}")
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
    print(f"-- {label}\n   {status} | " + " | ".join(keep) + f" | body={body[:300].replace(chr(10),' ')}")
    return status, hs, body


def start(extra_args, logname):
    log = open(logname, "w")
    env = dict(os.environ)
    env["HOME"] = HOME
    os.makedirs(HOME, exist_ok=True)
    p = subprocess.Popen([BIN, "serve", "--port", str(PORT)] + extra_args, cwd=HOME,
                         stdin=subprocess.DEVNULL, stdout=log, stderr=log, env=env,
                         start_new_session=True)
    t0 = time.time()
    bound = wait_port(p, t0, PORT)
    return p, bound, t0


def logtail(logname):
    txt = open(logname).read()
    return " | ".join(l.strip() for l in txt.splitlines() if l.strip())[-500:]


def run_default(ips):
    print("== Run A: `mcp-server serve` (no flags besides --port) -> loopback default, no --apikey ==")
    p, bound, t0 = start([], "/tmp/tc_probe_a.log")
    print(f"listening socket for :{PORT}: {bound}  (after {time.time()-t0:.1f}s)")
    if not bound:
        print(logtail("/tmp/tc_probe_a.log"))
        return
    time.sleep(0.6)
    s, hs, b = http("POST /mcp initialize, Host 127.0.0.1:2718, no credential", data=INIT_S, headers=BASE_H)
    sid = hs.get("mcp-session-id")
    H2 = BASE_H + ([f"mcp-session-id: {sid}", "MCP-Protocol-Version: 2025-06-18"] if sid else [])
    if sid:
        http("POST /mcp notifications/initialized", data=json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}), headers=H2)
    s, hs2, body = http("POST /mcp tools/list (no credential)", data=json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}}), headers=H2)
    names = re.findall(r'"name":\s*"([^"]+)"', body)
    print(f"   tools seen in body: {len(names)}  names={names[:12]}")
    http("POST /mcp tools/call list_scopes (no credential; local meta-tool)", data=json.dumps({"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "list_scopes", "arguments": {}}}), headers=H2)
    http("POST /mcp initialize, Origin http://evil.example", data=INIT_S, headers=BASE_H + ["Origin: http://evil.example"])
    http("POST /mcp initialize, Origin http://localhost:5173 (loopback browser)", data=INIT_S, headers=BASE_H + ["Origin: http://localhost:5173"])
    http("POST /mcp initialize, Host: rebind.evil.example:2718", data=INIT_S, headers=["Host: rebind.evil.example:2718"] + BASE_H)
    http("OPTIONS /mcp preflight, Origin http://evil.example", method="OPTIONS", headers=["Origin: http://evil.example", "Access-Control-Request-Method: POST", "Access-Control-Request-Headers: content-type,apikey,mcp-protocol-version"])
    http("OPTIONS /mcp preflight, Origin http://localhost:5173", method="OPTIONS", headers=["Origin: http://localhost:5173", "Access-Control-Request-Method: POST", "Access-Control-Request-Headers: content-type,apikey,mcp-protocol-version"])
    http("GET / (landing page)", method="GET", path="/")
    http("GET /mcp (no session)", method="GET", headers=["Accept: text/event-stream"])
    if ips:
        http(f"POST /mcp initialize via non-loopback {ips[0]}:{PORT}, no credential", data=INIT_S, headers=BASE_H, host=ips[0])
    print("alive at end:", p.poll() is None)
    stop(p)
    time.sleep(0.5)
    print("server log tail:", logtail("/tmp/tc_probe_a.log"))


def run_public(ips):
    print("\n== Run B: `mcp-server serve --host 0.0.0.0 --apikey cli-secret-123` ==")
    p, bound, t0 = start(["--host", "0.0.0.0", "--apikey", "cli-secret-123"], "/tmp/tc_probe_b.log")
    print(f"listening socket for :{PORT}: {bound}  (after {time.time()-t0:.1f}s)")
    if not bound:
        print(logtail("/tmp/tc_probe_b.log"))
        return
    time.sleep(0.6)
    http("POST /mcp initialize, 127.0.0.1, no apikey header", data=INIT_S, headers=BASE_H)
    http("POST /mcp initialize, 127.0.0.1, apikey: dummy-header-key", data=INIT_S, headers=BASE_H + ["apikey: dummy-header-key"])
    http("POST /mcp initialize, Origin http://evil.example, no apikey", data=INIT_S, headers=BASE_H + ["Origin: http://evil.example"])
    http("POST /mcp initialize, Origin http://evil.example, apikey: dummy-header-key", data=INIT_S, headers=BASE_H + ["Origin: http://evil.example", "apikey: dummy-header-key"])
    http("POST /mcp initialize, Host: rebind.evil.example:2718, apikey: dummy-header-key", data=INIT_S, headers=["Host: rebind.evil.example:2718"] + BASE_H + ["apikey: dummy-header-key"])
    s, hs, b = http("POST /mcp initialize, apikey: dummy-header-key (session for tools/list)", data=INIT_S, headers=BASE_H + ["apikey: dummy-header-key"])
    sid = hs.get("mcp-session-id")
    if sid:
        H2 = BASE_H + [f"mcp-session-id: {sid}", "MCP-Protocol-Version: 2025-06-18", "apikey: dummy-header-key"]
        http("POST /mcp notifications/initialized", data=json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}), headers=H2)
        s, hs2, body = http("POST /mcp tools/list (apikey: dummy-header-key)", data=json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}}), headers=H2)
        names = re.findall(r'"name":\s*"([^"]+)"', body)
        print(f"   tools seen in body: {len(names)}  names={names[:12]}")
    if ips:
        http(f"POST /mcp initialize via non-loopback {ips[0]}:{PORT}, no apikey", data=INIT_S, headers=BASE_H, host=ips[0])
        http(f"POST /mcp initialize via non-loopback {ips[0]}:{PORT}, apikey: dummy-header-key", data=INIT_S, headers=BASE_H + ["apikey: dummy-header-key"], host=ips[0])
    print("alive at end:", p.poll() is None)
    stop(p)
    time.sleep(0.5)
    print("server log tail:", logtail("/tmp/tc_probe_b.log")[-300:])


def run_disable_static():
    print("\n== Run C: `mcp-server serve --disable-static-auth` on loopback, no --apikey ==")
    p, bound, t0 = start(["--disable-static-auth"], "/tmp/tc_probe_c.log")
    print(f"listening socket for :{PORT}: {bound}  (after {time.time()-t0:.1f}s)")
    if not bound:
        print(logtail("/tmp/tc_probe_c.log"))
        return
    time.sleep(0.6)
    http("POST /mcp initialize, no apikey header", data=INIT_S, headers=BASE_H)
    http("POST /mcp initialize, apikey: dummy-header-key", data=INIT_S, headers=BASE_H + ["apikey: dummy-header-key"])
    stop(p)
    time.sleep(0.5)


def run_calls():
    print("\n== Run D: default loopback serve -> what does a tools/call do with / without an apikey header ==")
    p, bound, t0 = start([], "/tmp/tc_probe_d.log")
    print(f"listening socket for :{PORT}: {bound}  (after {time.time()-t0:.1f}s)")
    if not bound:
        print(logtail("/tmp/tc_probe_d.log"))
        return
    time.sleep(0.6)
    s, hs, b = http("POST /mcp initialize (no credential)", data=INIT_S, headers=BASE_H)
    sid = hs.get("mcp-session-id")
    H2 = BASE_H + ([f"mcp-session-id: {sid}", "MCP-Protocol-Version: 2025-06-18"] if sid else [])
    if sid:
        http("POST /mcp notifications/initialized", data=json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}), headers=H2)
    http("POST /mcp tools/call get-organization, no apikey header, no --apikey",
         data=json.dumps({"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "get-organization", "arguments": {}}}), headers=H2)
    http("POST /mcp tools/call get-organization, apikey: dummy-header-key (does the CompAi API check it?)",
         data=json.dumps({"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {"name": "get-organization", "arguments": {}}}), headers=H2 + ["apikey: dummy-header-key"])
    stop(p)
    time.sleep(0.5)


def main():
    if not os.path.exists(BIN):
        print("missing", BIN, "- run: npm i --prefix /tmp/tcinst @trycompai/mcp-server@" + VERSION)
        sys.exit(1)
    before = listen_addrs()
    ips = subprocess.run(["hostname", "-I"], capture_output=True, text=True).stdout.split()
    print(f"@trycompai/mcp-server@{VERSION}  `mcp-server serve`  host eth0={ips[:1]}")
    run_default(ips)
    run_public(ips)
    run_disable_static()
    run_calls()
    extra = sorted(listen_addrs() - before)
    print("\nextra sockets left open:", extra)


if __name__ == "__main__":
    main()