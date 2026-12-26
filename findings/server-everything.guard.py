#!/usr/bin/env python3
"""Transport probe for @modelcontextprotocol/server-everything 2026.8.31 (npm, 300,865/wk).

The official reference/"showcase" server. Installed with
  npm i --prefix /tmp/evinst @modelcontextprotocol/server-everything
then run as `node /tmp/evinst/node_modules/@modelcontextprotocol/server-everything/dist/index.js
streamableHttp` (and `sse`) with PORT=8000. Sends a curl matrix: initialize, tools/list,
foreign Origin, rebound Host, OPTIONS preflight, GET routes, non-loopback IP; then repeats the
listening-socket + first-response checks for `sse`.
Output: findings/server-everything.transport.txt (needs node + npm install above + curl + ss).
"""
import json, os, re, subprocess, sys, time

DIST = "/tmp/evinst/node_modules/@modelcontextprotocol/server-everything/dist/index.js"
PORT = 8000
INIT = {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
    "protocolVersion": "2025-06-18", "capabilities": {},
    "clientInfo": {"name": "assay", "version": "1.0"}}}
INIT_S = json.dumps(INIT)
BASE_H = ["Accept: application/json, text/event-stream", "Content-Type: application/json"]


def listen_addrs():
    out = subprocess.run(["ss", "-ltnH"], capture_output=True, text=True).stdout
    return {l.split()[3] for l in out.splitlines() if len(l.split()) >= 4}


def start(mode, logpath):
    env = dict(os.environ)
    env["PORT"] = str(PORT)
    log = open(logpath, "w")
    cmd = ["node", DIST, mode]
    p = subprocess.Popen(cmd, cwd="/tmp", stdin=subprocess.DEVNULL, stdout=log, stderr=log,
                         env=env, start_new_session=True)
    t0 = time.time()
    bound = None
    while time.time() - t0 < 20:
        bound = next((a for a in listen_addrs() if a.endswith(":" + str(PORT))), None)
        if bound or p.poll() is not None:
            break
        time.sleep(0.3)
    print(f"$ PORT={PORT} node {DIST} {mode}   -> listening socket for :{PORT}: {bound}  (after {time.time()-t0:.1f}s)")
    return p, bound


def stop(p):
    try:
        os.killpg(os.getpgid(p.pid), 15)
    except Exception:
        p.kill()
    try:
        p.wait(timeout=5)
    except Exception:
        pass
    time.sleep(0.4)


def main():
    before = listen_addrs()
    ips = subprocess.run(["hostname", "-I"], capture_output=True, text=True).stdout.split()

    def http(label, method="POST", data=None, headers=None, host="127.0.0.1", path="/mcp"):
        args = ["curl", "-s", "-i", "--max-time", "10", "-X", method]
        for h in headers or []:
            args += ["-H", h]
        if data is not None:
            args += ["--data", data]
        if host != "127.0.0.1":
            args = ["curl", "--noproxy", "*"] + args[1:]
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
        if "access-control-allow-methods" in hs:
            keep.append("ACAM=" + hs["access-control-allow-methods"])
        if "access-control-allow-headers" in hs:
            keep.append("ACAH=" + hs["access-control-allow-headers"][:60])
        if "www-authenticate" in hs:
            keep.append("WWW-Auth=" + hs["www-authenticate"][:100])
        print(f"-- {label}\n   {status} | " + " | ".join(keep) + f" | body={body[:260].replace(chr(10),' ')}")
        return status, hs, body

    print("== Run A: streamableHttp (PORT=8000), no inbound credential ==")
    p, bound = start("streamableHttp", "/tmp/ev_probe_stream.log")
    if bound:
        s, hs, b = http("POST /mcp initialize, loopback Host, no credential", data=INIT_S, headers=BASE_H)
        sid = hs.get("mcp-session-id")
        if sid:
            H2 = BASE_H + [f"mcp-session-id: {sid}", "MCP-Protocol-Version: 2025-06-18"]
            http("POST /mcp notifications/initialized",
                 data=json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}), headers=H2)
            s, hs2, body = http("POST /mcp tools/list (valid session, no credential)",
                                data=json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}}), headers=H2)
            names = re.findall(r'"name":\s*"([^"]+)"', body)
            print(f"   tools seen in body: {len(names)}  first={names[:14]}")
        http("POST /mcp initialize, Origin http://evil.example", data=INIT_S, headers=BASE_H + ["Origin: http://evil.example"])
        http("POST /mcp initialize, Host: rebind.evil.example:8000", data=INIT_S,
             headers=["Host: rebind.evil.example:8000"] + BASE_H)
        http("OPTIONS /mcp preflight, Origin http://evil.example", method="OPTIONS",
             headers=["Origin: http://evil.example", "Access-Control-Request-Method: POST",
                      "Access-Control-Request-Headers: content-type,mcp-protocol-version"])
        http("GET /mcp without session", method="GET", headers=["Accept: text/event-stream"])
        http("GET / (no route)", method="GET", path="/")
        if ips:
            http(f"POST /mcp initialize via non-loopback {ips[0]}:{PORT}, no credential",
                 data=INIT_S, headers=BASE_H, host=ips[0])
    print("alive at end:", p.poll() is None)
    stop(p)
    print("extra sockets still open after stop:", sorted(listen_addrs() - before))
    print("log head:", " // ".join(l.strip() for l in open("/tmp/ev_probe_stream.log").read().splitlines()[:3])[:300])

    print("\n== Run B: sse (PORT=8000), no inbound credential ==")
    p, bound = start("sse", "/tmp/ev_probe_sse.log")
    if bound:
        http("GET /sse?sessionId= (stream open, Origin http://evil.example)", method="GET", path="/sse",
             headers=["Accept: text/event-stream", "Origin: http://evil.example"])
        http("POST /message?sessionId=bogus (Origin http://evil.example)", path="/message?sessionId=bogus",
             data=INIT_S, headers=BASE_H + ["Origin: http://evil.example"])
        http("POST /message?sessionId=bogus (Host: rebind.evil.example:8000)", path="/message?sessionId=bogus",
             data=INIT_S, headers=["Host: rebind.evil.example:8000"] + BASE_H)
        if ips:
            http(f"GET /sse via non-loopback {ips[0]}:{PORT}", method="GET", path="/sse",
                 headers=["Accept: text/event-stream"], host=ips[0])
    print("alive at end:", p.poll() is None)
    stop(p)
    print("extra sockets still open after stop:", sorted(listen_addrs() - before))
    print("log head:", " // ".join(l.strip() for l in open("/tmp/ev_probe_sse.log").read().splitlines()[:4])[:300])

    print("\n== source check (dist/transports/streamableHttp.js, sse.js) ==")
    for f in ("streamableHttp.js", "sse.js"):
        path = os.path.join(os.path.dirname(DIST), "transports", f)
        for i, l in enumerate(open(path).read().splitlines(), 1):
            if "listen(" in l or "origin:" in l:
                print(f"  {f}:{i}: {l.strip()[:120]}")


if __name__ == "__main__":
    main()
