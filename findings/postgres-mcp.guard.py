#!/usr/bin/env python3
"""Transport probe for postgres-mcp 0.4.0 (PyPI, 166,631/wk) in its streamable-HTTP mode.

Starts `uvx --with 'mcp<2' postgres-mcp --transport streamable-http --streamable-http-port 8000`
with a dummy DATABASE_URI (postgresql://postgres:postgres@127.0.0.1:5999/postgres, no server
there), then sends a small HTTP matrix with curl: initialize on loopback, tools/list via a real
session, foreign / rebound Host, foreign / loopback Origin, OPTIONS preflight, GET routes, a
non-loopback attempt, and a second run with `--streamable-http-host 0.0.0.0` to see whether the
Host allowlist survives a widened bind.
Output: findings/postgres-mcp.transport.txt (on a host with curl + uv).
"""
import json, os, re, subprocess, sys, time

PORT = 8000
URI = "postgresql://postgres:postgres@127.0.0.1:5999/postgres"
INIT = {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
    "protocolVersion": "2025-06-18", "capabilities": {},
    "clientInfo": {"name": "assay", "version": "1.0"}}}
INIT_S = json.dumps(INIT)
BASE_H = ["Accept: application/json, text/event-stream", "Content-Type: application/json"]


def listen_addrs():
    out = subprocess.run(["ss", "-ltnH"], capture_output=True, text=True).stdout
    return {l.split()[3] for l in out.splitlines() if len(l.split()) >= 4}


def wait_port(p, t0, port, limit=120):
    while time.time() - t0 < limit:
        b = next((a for a in listen_addrs() if a.endswith(":" + str(port))), None)
        if b or p.poll() is not None:
            return b
        time.sleep(0.5)
    return None


def main():
    before = listen_addrs()
    os.makedirs("/tmp/pgprobe_home", exist_ok=True)
    env = dict(os.environ)
    for k in list(env):
        if "DATABASE" in k or "POSTGRES" in k:
            env.pop(k, None)
    env["HOME"] = "/tmp/pgprobe_home"
    env["DATABASE_URI"] = URI
    log = open("/tmp/pg_mcp_probe.log", "w")
    cmd = ["uvx", "--with", "mcp<2", "postgres-mcp", "--transport", "streamable-http",
           "--streamable-http-port", str(PORT)]
    p = subprocess.Popen(cmd, cwd="/tmp/pgprobe_home", stdin=subprocess.DEVNULL,
                         stdout=log, stderr=log, env=env, start_new_session=True)
    t0 = time.time()
    bound = wait_port(p, t0, PORT)
    print(f"$ {' '.join(cmd)}   (DATABASE_URI={URI} — dummy, no Postgres there)")
    print(f"listening socket for :{PORT}: {bound}  (after {time.time()-t0:.1f}s)")
    if not bound:
        print(open("/tmp/pg_mcp_probe.log").read()[-1500:])
        sys.exit(1)

    def http(label, method="POST", data=None, headers=None, host="127.0.0.1", path="/mcp"):
        args = ["curl", "-s", "-i", "--max-time", "40", "-X", method]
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
        if "www-authenticate" in hs:
            keep.append("WWW-Auth=" + hs["www-authenticate"][:100])
        if "allow" in hs:
            keep.append("Allow=" + hs["allow"][:80])
        print(f"-- {label}\n   {status} | " + " | ".join(keep) + f" | body={body[:300].replace(chr(10),' ')}")
        return status, hs, body

    print("\n== Run A: streamable-http, default host (localhost), no inbound credential ==")
    s, hs, b = http("POST /mcp initialize, loopback Host 127.0.0.1:8000, no credential", data=INIT_S, headers=BASE_H)
    sid = hs.get("mcp-session-id")
    if sid:
        H2 = BASE_H + [f"mcp-session-id: {sid}", "MCP-Protocol-Version: 2025-06-18"]
        http("POST /mcp notifications/initialized",
             data=json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}), headers=H2)
        s, hs2, body = http("POST /mcp tools/list (valid session, no credential)",
                            data=json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}}), headers=H2)
        names = re.findall(r'"name":\s*"([^"]+)"', body)
        print(f"   tools seen in body: {len(names)}  first={names[:12]}")
        s, hs3, body3 = http("POST /mcp tools/call execute_sql SELECT 1 (valid session, no credential)",
                             data=json.dumps({"jsonrpc": "2.0", "id": 3, "method": "tools/call",
                                              "params": {"name": "execute_sql", "arguments": {"query": "SELECT 1"}}}),
                             headers=H2)
    http("POST /mcp initialize, Origin http://evil.example", data=INIT_S, headers=BASE_H + ["Origin: http://evil.example"])
    http("POST /mcp initialize, Origin http://localhost:5173", data=INIT_S, headers=BASE_H + ["Origin: http://localhost:5173"])
    http("POST /mcp initialize, Host: rebind.evil.example:8000", data=INIT_S,
         headers=["Host: rebind.evil.example:8000"] + BASE_H)
    http("POST /mcp initialize, Host: localhost:9999 (other port, loopback name)", data=INIT_S,
         headers=["Host: localhost:9999"] + BASE_H)
    http("OPTIONS /mcp preflight, Origin http://evil.example", method="OPTIONS",
         headers=["Origin: http://evil.example", "Access-Control-Request-Method: POST",
                  "Access-Control-Request-Headers: content-type,mcp-protocol-version"])
    http("GET /mcp without session", method="GET", headers=["Accept: text/event-stream"])
    http("GET / (no route)", method="GET", path="/")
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
    print("extra sockets still open after stop:", extra)

    print("\n== Run B: --streamable-http-host 0.0.0.0 (no --allowed-hosts) ==")
    log2 = open("/tmp/pg_mcp_probe2.log", "w")
    p2 = subprocess.Popen(cmd + ["--streamable-http-host", "0.0.0.0"], cwd="/tmp/pgprobe_home",
                          stdin=subprocess.DEVNULL, stdout=log2, stderr=log2, env=env, start_new_session=True)
    t0 = time.time()
    bound2 = wait_port(p2, t0, PORT, 120)
    print(f"listening socket for :{PORT}: {bound2}  (after {time.time()-t0:.1f}s)")
    if bound2:
        http("POST /mcp initialize via loopback, Host 127.0.0.1:8000", data=INIT_S, headers=BASE_H)
        http("POST /mcp initialize, Host: rebind.evil.example:8000", data=INIT_S,
             headers=["Host: rebind.evil.example:8000"] + BASE_H)
        http("POST /mcp initialize, Origin http://evil.example", data=INIT_S, headers=BASE_H + ["Origin: http://evil.example"])
        if ips:
            http(f"POST /mcp initialize via non-loopback {ips[0]}:{PORT}, Host {ips[0]}:{PORT}", data=INIT_S,
                 headers=BASE_H, host=ips[0])
    print("alive at end:", p2.poll() is None)
    try:
        os.killpg(os.getpgid(p2.pid), 15)
    except Exception:
        p2.kill()
    try:
        p2.wait(timeout=6)
    except Exception:
        pass
    time.sleep(0.5)
    print("extra sockets still open after stop:", sorted(listen_addrs() - before))
    tail = open("/tmp/pg_mcp_probe2.log").read()
    for line in tail.splitlines():
        if "WARNING" in line or "Host" in line or "allowed" in line:
            print("  log:", line.strip()[:300])


if __name__ == "__main__":
    main()