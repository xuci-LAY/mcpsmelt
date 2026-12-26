#!/usr/bin/env python3
"""Transport probe for dbt-mcp 2.10.4 in its HTTP mode (`MCP_TRANSPORT=streamable-http`).

Starts `uvx --from dbt-mcp==2.10.4 dbt-mcp` with MCP_TRANSPORT=streamable-http and no
DBT_* credentials (the server still starts; cluster tool calls fail later), then sends
a small HTTP matrix with curl: initialize on loopback, foreign Origin, rebind Host,
OPTIONS preflight, tools/list via a real session, and a non-loopback attempt.
Also records FASTMCP_HOST/FASTMCP_PORT behaviour: dbt-mcp builds FastMCP() without
host/port arguments, so the SDK defaults (127.0.0.1:8000, DNS-rebinding protection on)
apply regardless of those env vars.
Output: findings/dbt-mcp.transport.txt (on a host with curl + uvx).
"""
import json, os, re, subprocess, sys, time

PORT = 8000
VERSION = "2.10.4"
INIT = {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
    "protocolVersion": "2025-06-18", "capabilities": {},
    "clientInfo": {"name": "assay", "version": "1.0"}}}
INIT_S = json.dumps(INIT)
BASE_H = ["Accept: application/json, text/event-stream", "Content-Type: application/json"]


def listen_addrs():
    out = subprocess.run(["ss", "-ltnH"], capture_output=True, text=True).stdout
    return {l.split()[3] for l in out.splitlines() if len(l.split()) >= 4}


def main():
    before = listen_addrs()
    log = open("/tmp/dbt_mcp_probe.log", "w")
    env = dict(os.environ)
    for k in list(env):
        if k.startswith("DBT_") or k.startswith("FASTMCP_"):
            env.pop(k, None)
    env.update({
        "MCP_TRANSPORT": "streamable-http",
        "DBT_SEND_ANONYMOUS_USAGE_STATS": "false",
        "HOME": "/tmp/dbtprobe_home",
    })
    os.makedirs("/tmp/dbtprobe_home", exist_ok=True)
    p = subprocess.Popen(
        ["uvx", "--from", f"dbt-mcp=={VERSION}", "dbt-mcp"], cwd="/tmp/dbtprobe_home",
        stdin=subprocess.DEVNULL, stdout=log, stderr=log, env=env, start_new_session=True)
    t0 = time.time()
    bound = None
    while time.time() - t0 < 120:
        bound = next((a for a in listen_addrs() if a.endswith(":" + str(PORT))), None)
        if bound or p.poll() is not None:
            break
        time.sleep(0.5)
    print(f"$ MCP_TRANSPORT=streamable-http DBT_SEND_ANONYMOUS_USAGE_STATS=false uvx --from dbt-mcp=={VERSION} dbt-mcp"
          f"   (no DBT_* credentials, no FASTMCP_HOST/PORT)")
    print(f"listening socket for :{PORT}: {bound}  (after {time.time()-t0:.1f}s)")
    if not bound:
        print(open("/tmp/dbt_mcp_probe.log").read()[-1500:])
        sys.exit(1)
    time.sleep(0.8)

    def http(label, method="POST", data=None, headers=None, host="127.0.0.1", path="/mcp"):
        args = ["curl", "-s", "-i", "--max-time", "12", "-X", method]
        for h in headers or []:
            args += ["-H", h]
        if data is not None:
            args += ["--data", data]
        args.append(f"http://{host}:{PORT}{path}")
        if host != "127.0.0.1":
            args = ["curl", "--noproxy", "*", "-s", "-i", "--max-time", "12", "-X", method] + \
                   sum([["-H", h] for h in (headers or [])], []) + \
                   (["--data", data] if data is not None else []) + [f"http://{host}:{PORT}{path}"]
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
        if "vary" in hs:
            keep.append("Vary=" + hs["vary"][:60])
        print(f"-- {label}\n   {status} | " + " | ".join(keep) + f" | body={body[:300].replace(chr(10),' ')}")
        return status, hs, body

    print("\n== HTTP matrix ==")
    # 1) plain initialize from loopback with proper Host
    s, hs, b = http("POST /mcp initialize, loopback Host 127.0.0.1:8000, no credential", data=INIT_S, headers=BASE_H)
    sid = hs.get("mcp-session-id")
    if sid:
        H2 = BASE_H + [f"mcp-session-id: {sid}", "MCP-Protocol-Version: 2025-06-18"]
        http("POST /mcp notifications/initialized", data=json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}), headers=H2)
        s, hs2, body = http("POST /mcp tools/list (valid session, no credential)", data=json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}}), headers=H2)
        names = re.findall(r'"name":\s*"([^"]+)"', body)
        print(f"   tools seen in body: {len(names)}  first={names[:6]}")
    # 2) guarded conditions
    http("POST /mcp initialize, Origin http://evil.example", data=INIT_S, headers=BASE_H + ["Origin: http://evil.example"])
    http("POST /mcp initialize, Host: rebind.evil.example:8000", data=INIT_S, headers=["Host: rebind.evil.example:8000"] + BASE_H)
    http("POST /mcp initialize, Origin http://localhost:3000 (non-listed loopback port)", data=INIT_S,
         headers=BASE_H + ["Origin: http://localhost:3000"])
    http("OPTIONS /mcp preflight, Origin http://evil.example", method="OPTIONS",
         headers=["Origin: http://evil.example", "Access-Control-Request-Method: POST",
                  "Access-Control-Request-Headers: content-type,mcp-protocol-version"])
    http("GET /mcp without session", method="GET", headers=["Accept: text/event-stream"])
    http("GET / (no route)", method="GET", path="/")
    http("GET /health (no route)", method="GET", path="/health")
    ips = subprocess.run(["hostname", "-I"], capture_output=True, text=True).stdout.split()
    if ips:
        http(f"POST /mcp initialize via non-loopback {ips[0]}:{PORT}, no credential", data=INIT_S, headers=BASE_H, host=ips[0])
        http(f"GET / via non-loopback {ips[0]}:{PORT}", method="GET", path="/", host=ips[0])
    print("\nallowlisted Host with wrong port: ", end="")
    http("POST /mcp initialize, Host: localhost:9999", data=INIT_S, headers=["Host: localhost:9999"] + BASE_H)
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
    tail = open("/tmp/dbt_mcp_probe.log").read()
    print("--- log tail ---")
    print("\n".join(tail.splitlines()[-8:]))


if __name__ == "__main__":
    main()