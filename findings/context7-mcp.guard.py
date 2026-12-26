#!/usr/bin/env python3
"""Transport probe for @upstash/context7-mcp (4.9.20) `--transport http`.

Starts `npx -y @upstash/context7-mcp@4.9.20 --transport http --port 18925` with no
CONTEXT7_API_KEY / MCP_AUTH_ENFORCEMENT, then sends a small HTTP matrix with curl
(no auth, dummy Bearer, web Origins, rebind Host, OPTIONS preflight, non-loopback
interface) and one stateless initialize -> notifications/initialized -> tools/list
-> tools/call exchange with the dummy Bearer token.
Output: findings/context7-mcp.transport.txt (on a host with curl + npx).
"""
import json, os, socket, subprocess, sys, time

PORT = 18925
VERSION = "4.9.20"
INIT = {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
    "protocolVersion": "2025-06-18", "capabilities": {},
    "clientInfo": {"name": "assay", "version": "1.0"}}}
INIT_S = json.dumps(INIT)
BASE_H = ["Accept: application/json, text/event-stream"]
DUMMY = "Authorization: Bearer ctx7_dummy_key"


def listen_addrs():
    out = subprocess.run(["ss", "-ltnH"], capture_output=True, text=True).stdout
    return {l.split()[3] for l in out.splitlines() if len(l.split()) >= 4}


def main():
    before = listen_addrs()
    log = open("/tmp/context7_probe.log", "w")
    env = dict(os.environ)
    for k in ("CONTEXT7_API_KEY", "MCP_AUTH_ENFORCEMENT", "MCP_CLIENT_IP_ASSERTION_KEY"):
        env.pop(k, None)
    p = subprocess.Popen(["npx", "-y", f"@upstash/context7-mcp@{VERSION}",
                          "--transport", "http", "--port", str(PORT)],
                         stdin=subprocess.DEVNULL, stdout=log, stderr=log, env=env)
    t0 = time.time()
    bound = None
    while time.time() - t0 < 55:
        bound = next((a for a in listen_addrs() if a.endswith(":" + str(PORT))), None)
        if bound or p.poll() is not None:
            break
        time.sleep(0.5)
    print(f"$ npx -y @upstash/context7-mcp@{VERSION} --transport http --port {PORT}  (no CONTEXT7_API_KEY, no MCP_AUTH_ENFORCEMENT)")
    print(f"listening socket for :{PORT}: {bound}  (after {time.time()-t0:.1f}s)")
    if not bound:
        print(open("/tmp/context7_probe.log").read()[-1500:])
        sys.exit(1)
    time.sleep(1.0)

    def http(label, method="POST", data=None, headers=None, host="127.0.0.1", path="/mcp"):
        args = ["curl", "-s", "-i", "--max-time", "12", "-X", method]
        for h in headers or []:
            args += ["-H", h]
        if data is not None:
            args += ["-H", "Content-Type: application/json", "--data", data]
        args.append(f"http://{host}:{PORT}{path}")
        if host != "127.0.0.1":
            args[1:1] = ["--noproxy", "*"]
        out = subprocess.run(args, capture_output=True, text=True).stdout.replace("\r\n", "\n")
        head, _, body = out.partition("\n\n")
        lines = head.split("\n")
        status = lines[0] if lines else "(no response)"
        hs = {}
        for l in lines[1:]:
            if ":" in l:
                k, v = l.split(":", 1)
                hs[k.strip().lower()] = v.strip()
        keep = [f"ACAO={hs['access-control-allow-origin']}" if "access-control-allow-origin" in hs else "no ACAO",
                f"WWW-Auth={hs.get('www-authenticate','-')[:60]}"]
        if "access-control-allow-methods" in hs:
            keep.append("ACAM=" + hs["access-control-allow-methods"])
        if "access-control-allow-headers" in hs:
            keep.append("ACAH=" + hs["access-control-allow-headers"][:160])
        print(f"-- {label}\n   {status} | " + " | ".join(keep) + f" | body={body[:200].replace(chr(10),' ')}")
        return status, hs, body

    print("\n== HTTP matrix ==")
    http("POST /mcp initialize, no credential", data=INIT_S, headers=BASE_H)
    http("POST /mcp initialize, dummy Bearer", data=INIT_S, headers=BASE_H + [DUMMY])
    http("POST /mcp initialize, Origin http://evil.example + dummy Bearer", data=INIT_S,
         headers=BASE_H + [DUMMY, "Origin: http://evil.example"])
    http("POST /mcp initialize, Origin http://localhost:8080 + dummy Bearer", data=INIT_S,
         headers=BASE_H + [DUMMY, "Origin: http://localhost:8080"])
    http("POST /mcp initialize, Host: rebind.evil.example + dummy Bearer", data=INIT_S,
         headers=[f"Host: rebind.evil.example:{PORT}"] + BASE_H + [DUMMY])
    http("OPTIONS /mcp preflight, Origin http://evil.example, ACRH=authorization,content-type", method="OPTIONS",
         headers=["Origin: http://evil.example", "Access-Control-Request-Method: POST",
                  "Access-Control-Request-Headers: authorization,content-type,mcp-protocol-version"])
    http("GET /mcp, no credential", method="GET", headers=BASE_H)
    http("GET /mcp, dummy Bearer", method="GET", headers=BASE_H + [DUMMY])
    http("GET /, no credential", method="GET", path="/")
    http("GET /metrics on 9464 (if any)", method="GET", host="127.0.0.1", path="/metrics")
    # non-loopback interface
    ips = subprocess.run(["hostname", "-I"], capture_output=True, text=True).stdout.split()
    if ips:
        http(f"POST /mcp initialize on non-loopback {ips[0]}:{PORT}, dummy Bearer",
             data=INIT_S, headers=BASE_H + [DUMMY], host=ips[0])
        http(f"POST /mcp initialize on non-loopback {ips[0]}:{PORT}, no credential",
             data=INIT_S, headers=BASE_H, host=ips[0])

    print("\n== Stateless exchange with dummy Bearer ==")
    status, hs, body = http("tools/list, dummy Bearer", data=json.dumps(
        {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}}), headers=BASE_H + [DUMMY])
    payload = body
    if "data:" in body:
        payload = "\n".join(l[5:].strip() for l in body.splitlines() if l.startswith("data:"))
    try:
        m = json.loads(payload.splitlines()[0])
        tools = m.get("result", {}).get("tools", [])
        print(f"   tools: {len(tools)} -> {[t['name'] for t in tools]}")
        if tools:
            tname = tools[0]["name"]
            args = {"query": "test", "libraryName": "react"} if "resolve" in tname else {"libraryId": "/reactjs/react.dev", "query": "useEffect"}
            call = {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": tname, "arguments": args}}
            http(f"tools/call {tname} (dummy Bearer, 12 s cap)", data=json.dumps(call), headers=BASE_H + [DUMMY])
    except Exception as e:
        print("   parse failed:", e, "|", body[:300])
    http("tools/list, no credential", data=json.dumps(
        {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}}), headers=BASE_H)
    print("\nalive at end:", p.poll() is None)
    p.terminate()
    try:
        p.wait(timeout=5)
    except Exception:
        p.kill()
    print("extra sockets opened:", sorted(listen_addrs() - before))
    tail = open("/tmp/context7_probe.log").read()
    print("--- log tail ---")
    print("\n".join(tail.splitlines()[-12:]))


if __name__ == "__main__":
    main()
