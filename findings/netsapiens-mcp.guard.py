#!/usr/bin/env python3
"""Transport probe for netsapiens-mcp 3.5.0 in its HTTP mode (`MCP_TRANSPORT=http`).

Starts `npx -y netsapiens-mcp@3.5.0` with dummy operator env
(NETSAPIENS_API_URL=https://netsapiens.example.com, NETSAPIENS_API_TOKEN=dummy-token,
NETSAPIENS_AUTH_MODE=token, MCP_PORT=18926, MCP_BASE_URL=http://localhost:18926,
MCP_SESSION_SECRET=<48 a's>, MCP_PERSISTENCE=memory) and no MCP_HOST, then sends a
small HTTP matrix with curl: unauthenticated /health on loopback and the non-loopback
interface, /mcp with no credential / any dummy Bearer, web Origins, rebind Host,
OPTIONS preflight, OAuth discovery, / and /authorize.
Output: findings/netsapiens-mcp.transport.txt (on a host with curl + npx).
"""
import json, os, subprocess, sys, time

PORT = 18926
VERSION = "3.5.0"
INIT = {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
    "protocolVersion": "2025-06-18", "capabilities": {},
    "clientInfo": {"name": "assay", "version": "1.0"}}}
INIT_S = json.dumps(INIT)
BASE_H = ["Accept: application/json, text/event-stream"]


def listen_addrs():
    out = subprocess.run(["ss", "-ltnH"], capture_output=True, text=True).stdout
    return {l.split()[3] for l in out.splitlines() if len(l.split()) >= 4}


def main():
    before = listen_addrs()
    log = open("/tmp/netsapiens_probe.log", "w")
    env = dict(os.environ)
    for k in ("MCP_HOST", "NETSAPIENS_PLATFORMS", "NETSAPIENS_OAUTH_CLIENT_ID",
              "NETSAPIENS_OAUTH_CLIENT_SECRET", "MCP_CORS_ORIGIN", "MCP_TRUST_PROXY_HOPS"):
        env.pop(k, None)
    env.update({
        "MCP_TRANSPORT": "http",
        "NETSAPIENS_API_URL": "https://netsapiens.example.com",
        "NETSAPIENS_API_TOKEN": "dummy-token",
        "NETSAPIENS_AUTH_MODE": "token",
        "MCP_PORT": str(PORT),
        "MCP_BASE_URL": f"http://localhost:{PORT}",
        "MCP_SESSION_SECRET": "a" * 48,
        "MCP_PERSISTENCE": "memory",
    })
    p = subprocess.Popen(["npx", "-y", f"netsapiens-mcp@{VERSION}"], cwd="/tmp",
                         stdin=subprocess.DEVNULL, stdout=log, stderr=log, env=env)
    t0 = time.time()
    bound = None
    while time.time() - t0 < 60:
        bound = next((a for a in listen_addrs() if a.endswith(":" + str(PORT))), None)
        if bound or p.poll() is not None:
            break
        time.sleep(0.5)
    print(f"$ MCP_TRANSPORT=http NETSAPIENS_API_URL=https://netsapiens.example.com NETSAPIENS_API_TOKEN=dummy-token "
          f"NETSAPIENS_AUTH_MODE=token MCP_PORT={PORT} MCP_SESSION_SECRET=<48 chars> MCP_PERSISTENCE=memory "
          f"npx -y netsapiens-mcp@{VERSION}   (no MCP_HOST)")
    print(f"listening socket for :{PORT}: {bound}  (after {time.time()-t0:.1f}s)")
    if not bound:
        print(open("/tmp/netsapiens_probe.log").read()[-1500:])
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
                f"WWW-Auth={hs.get('www-authenticate','-')[:120]}"]
        if "access-control-allow-methods" in hs:
            keep.append("ACAM=" + hs["access-control-allow-methods"])
        if "access-control-allow-headers" in hs:
            keep.append("ACAH=" + hs["access-control-allow-headers"][:160])
        print(f"-- {label}\n   {status} | " + " | ".join(keep) + f" | body={body[:260].replace(chr(10),' ')}")
        return status, hs, body

    print("\n== HTTP matrix ==")
    http("GET /health on loopback (unauthenticated)", method="GET", path="/health")
    http("POST /mcp initialize, no credential", data=INIT_S, headers=BASE_H)
    http("POST /mcp initialize, dummy Bearer", data=INIT_S, headers=BASE_H + ["Authorization: Bearer dummy"])
    http("POST /mcp initialize, Origin http://evil.example, no credential", data=INIT_S,
         headers=BASE_H + ["Origin: http://evil.example"])
    http("POST /mcp initialize, Host: rebind.evil.example, no credential", data=INIT_S,
         headers=[f"Host: rebind.evil.example:{PORT}"] + BASE_H)
    http("OPTIONS /mcp preflight, Origin http://evil.example", method="OPTIONS",
         headers=["Origin: http://evil.example", "Access-Control-Request-Method: POST",
                  "Access-Control-Request-Headers: authorization,content-type,mcp-protocol-version"])
    http("GET /mcp, no credential", method="GET", headers=BASE_H)
    http("DELETE /mcp, no credential", method="DELETE")
    http("POST /mcp tools/list, dummy Bearer", data=json.dumps(
        {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}}),
         headers=BASE_H + ["Authorization: Bearer dummy"])
    http("POST /mcp authorize step, invalid Bearer", data=INIT_S,
         headers=BASE_H + ["Authorization: Bearer not.a.jwt"])
    http("GET /.well-known/oauth-protected-resource/mcp", method="GET", path="/.well-known/oauth-protected-resource/mcp")
    http("GET /", method="GET", path="/")
    http("GET /authorize (no params)", method="GET", path="/authorize")
    ips = subprocess.run(["hostname", "-I"], capture_output=True, text=True).stdout.split()
    if ips:
        http(f"GET /health on non-loopback {ips[0]}:{PORT} (unauthenticated)", method="GET", path="/health", host=ips[0])
        http(f"POST /mcp initialize on non-loopback {ips[0]}:{PORT}, no credential",
             data=INIT_S, headers=BASE_H, host=ips[0])
        http(f"POST /mcp initialize on non-loopback {ips[0]}:{PORT}, dummy Bearer",
             data=INIT_S, headers=BASE_H + ["Authorization: Bearer dummy"], host=ips[0])
    print("\nalive at end:", p.poll() is None)
    p.terminate()
    try:
        p.wait(timeout=5)
    except Exception:
        p.kill()
    time.sleep(0.5)
    extra = sorted(listen_addrs() - before)
    print("extra sockets opened:", extra)
    tail = open("/tmp/netsapiens_probe.log").read()
    print("--- log tail ---")
    print("\n".join(tail.splitlines()[-8:]))


if __name__ == "__main__":
    main()