#!/usr/bin/env python3
"""Transport probe for mongodb-mcp-server 3.6.0 in its HTTP mode (`--transport http`).

Starts `npx -y mongodb-mcp-server@3.6.0 --transport http --telemetry disabled` with no
MONGODB_URI credential, then sends a small HTTP matrix with curl: initialize on loopback,
tools/list via a real session, foreign Origin, rebind Host, OPTIONS preflight, GET routes,
a non-loopback attempt, and a second run with `--httpHost 0.0.0.0` to record the
refusal-without-`--dangerousHostBinding` path.
Output: findings/mongodb-mcp-server.transport.txt (on a host with curl + node).
"""
import json, os, re, subprocess, sys, time

PORT = 3000
VERSION = "3.6.0"
INIT = {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
    "protocolVersion": "2025-06-18", "capabilities": {},
    "clientInfo": {"name": "assay", "version": "1.0"}}}
INIT_S = json.dumps(INIT)
BASE_H = ["Accept: application/json, text/event-stream", "Content-Type: application/json"]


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
    log = open("/tmp/mdb_mcp_probe.log", "w")
    env = dict(os.environ)
    for k in list(env):
        if "MONGODB" in k:
            env.pop(k, None)
    env["HOME"] = "/tmp/mdbprobe_home"
    os.makedirs("/tmp/mdbprobe_home", exist_ok=True)
    cmd = ["npx", "-y", f"mongodb-mcp-server@{VERSION}", "--transport", "http", "--telemetry", "disabled"]
    p = subprocess.Popen(cmd, cwd="/tmp/mdbprobe_home", stdin=subprocess.DEVNULL,
                         stdout=log, stderr=log, env=env, start_new_session=True)
    t0 = time.time()
    bound = wait_port(p, t0, PORT)
    print(f"$ {' '.join(cmd)}   (no MONGODB_URI credential, no --httpHost/--httpPort)")
    print(f"listening socket for :{PORT}: {bound}  (after {time.time()-t0:.1f}s)")
    if not bound:
        print(open("/tmp/mdb_mcp_probe.log").read()[-1500:])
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
        print(f"-- {label}\n   {status} | " + " | ".join(keep) + f" | body={body[:300].replace(chr(10),' ')}")
        return status, hs, body

    print("\n== HTTP matrix ==")
    s, hs, b = http("POST /mcp initialize, loopback Host 127.0.0.1:3000, no credential", data=INIT_S, headers=BASE_H)
    sid = hs.get("mcp-session-id")
    if sid:
        H2 = BASE_H + [f"mcp-session-id: {sid}", "MCP-Protocol-Version: 2025-06-18"]
        http("POST /mcp notifications/initialized",
             data=json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}), headers=H2)
        s, hs2, body = http("POST /mcp tools/list (valid session, no credential)",
                            data=json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}}), headers=H2)
        names = re.findall(r'"name":\s*"([^"]+)"', body)
        print(f"   tools seen in body: {len(names)}  first={names[:6]}")
    http("POST /mcp initialize, Origin http://evil.example", data=INIT_S, headers=BASE_H + ["Origin: http://evil.example"])
    http("POST /mcp initialize, Host: rebind.evil.example:3000", data=INIT_S,
         headers=["Host: rebind.evil.example:3000"] + BASE_H)
    http("OPTIONS /mcp preflight, Origin http://evil.example", method="OPTIONS",
         headers=["Origin: http://evil.example", "Access-Control-Request-Method: POST",
                  "Access-Control-Request-Headers: content-type,mcp-protocol-version"])
    http("GET /mcp without session", method="GET", headers=["Accept: text/event-stream"])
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

    print("\n== --httpHost 0.0.0.0 without --dangerousHostBinding ==")
    log2 = open("/tmp/mdb_mcp_probe2.log", "w")
    p2 = subprocess.Popen(["npx", "-y", f"mongodb-mcp-server@{VERSION}", "--transport", "http", "--telemetry", "disabled",
                           "--httpHost", "0.0.0.0"], cwd="/tmp/mdbprobe_home", stdin=subprocess.DEVNULL,
                          stdout=log2, stderr=log2, env=env, start_new_session=True)
    t0 = time.time()
    while time.time() - t0 < 40 and p2.poll() is None:
        time.sleep(0.5)
    print("exit code:", p2.poll())
    txt = open("/tmp/mdb_mcp_probe2.log").read()
    for line in txt.splitlines():
        if "Refusing" in line or "dangerousHostBinding" in line:
            print(" ", line.strip()[:400])
    if p2.poll() is None:
        try:
            os.killpg(os.getpgid(p2.pid), 15)
        except Exception:
            p2.kill()


if __name__ == "__main__":
    main()