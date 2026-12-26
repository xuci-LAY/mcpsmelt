#!/usr/bin/env python3
"""Transport probe for @azure/mcp 4.0.0-beta.14 (`server start --transport http`).

Run 1 (defaults, no credential): starts `npx -y @azure/mcp server start --transport http`,
records the Kestrel listening sockets, then sends an HTTP matrix with curl: POST / without a
token (expects 401 + WWW-Authenticate), the OAuth protected-resource metadata document,
foreign Origin, a rebound Host, OPTIONS preflight, a fake Bearer token, /mcp, GET /, and a
POST to the non-loopback interface.
Run 2: re-starts with ASPNETCORE_URLS=http://0.0.0.0:<PORT2> to see whether the loopback
binding can be overridden by the standard Kestrel env var, and whether auth still applies.
Run 3: re-starts with `--dangerously-disable-http-incoming-auth` to see what the explicit
opt-out looks like (initialize + tools/list with no credential).

Output: findings/azure-mcp.transport.txt (run on a Linux host with curl + node >= 22).
"""
import json, os, re, subprocess, sys, time

PORT = 5000
PORT2 = 5099
PKG = "@azure/mcp@4.0.0-beta.14"
HOME = "/tmp/azprobe_home"
INIT = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
    "protocolVersion": "2025-06-18", "capabilities": {},
    "clientInfo": {"name": "assay", "version": "1.0"}}})
BASE_H = ["Content-Type: application/json", "Accept: application/json, text/event-stream"]


def listen_addrs():
    out = subprocess.run(["ss", "-ltnH"], capture_output=True, text=True).stdout
    return {l.split()[3] for l in out.splitlines() if len(l.split()) >= 4}


def wait_port(p, t0, port, limit=90):
    while time.time() - t0 < limit:
        socks = sorted(a for a in listen_addrs() if a.endswith(":" + str(port)))
        if socks or p.poll() is not None:
            return socks
        time.sleep(0.5)
    return []


def stop(p):
    try:
        os.killpg(os.getpgid(p.pid), 15)
    except Exception:
        p.kill()
    try:
        p.wait(timeout=6)
    except Exception:
        pass
    time.sleep(0.6)


def curl(method="POST", data=None, headers=None, host="127.0.0.1", port=PORT, path="/"):
    args = ["curl", "--noproxy", "*", "-s", "-i", "--max-time", "12", "-X", method]
    for h in headers or []:
        args += ["-H", h]
    if data is not None:
        args += ["--data", data]
    args.append(f"http://{host}:{port}{path}")
    r = subprocess.run(args, capture_output=True, text=True)
    out = r.stdout.replace("\r\n", "\n")
    if not out.strip():
        return "", {}, "", r.returncode
    head, _, body = out.partition("\n\n")
    lines = head.split("\n")
    status = lines[0] if lines else "(no response)"
    hs = {}
    for l in lines[1:]:
        if ":" in l:
            k, v = l.split(":", 1)
            hs[k.strip().lower()] = v.strip()
    return status, hs, body, r.returncode


def show(label, res):
    status, hs, body, rc = res
    if not status:
        print(f"-- {label}\n   (no response) curl rc={rc}")
        return
    keep = [f"ACAO={hs['access-control-allow-origin']}" if "access-control-allow-origin" in hs else "no ACAO"]
    if "mcp-session-id" in hs:
        keep.append("session-id=yes")
    if "www-authenticate" in hs:
        keep.append("WWW-Auth=" + hs["www-authenticate"][:140])
    if "allow" in hs:
        keep.append("Allow=" + hs["allow"][:60])
    if "access-control-allow-methods" in hs:
        keep.append("ACAM=" + hs["access-control-allow-methods"][:60])
    print(f"-- {label}\n   {status} | " + " | ".join(keep) + f" | body={body[:320].replace(chr(10), ' ')}")


def main():
    os.makedirs(HOME, exist_ok=True)
    env = dict(os.environ)
    env["HOME"] = HOME
    for k in list(env):
        if k.startswith("AZURE_") or k.startswith("ASPNETCORE_"):
            env.pop(k, None)
    ips = subprocess.run(["hostname", "-I"], capture_output=True, text=True).stdout.split()
    ip = ips[0] if ips else None

    # ---- Run 1: defaults ----
    print(f"$ npx -y {PKG} server start --transport http   (no Azure credential, defaults)")
    log = open("/tmp/azure_mcp_probe.log", "w")
    p = subprocess.Popen(["npx", "-y", PKG, "server", "start", "--transport", "http"],
                         cwd=HOME, stdin=subprocess.DEVNULL, stdout=log, stderr=log,
                         env=env, start_new_session=True)
    t0 = time.time()
    socks = wait_port(p, t0, PORT)
    print(f"listening sockets for :{PORT}: {socks}  (after {time.time()-t0:.1f}s)")
    for l in open("/tmp/azure_mcp_probe.log").read().splitlines():
        if "Now listening" in l or "Content root" in l:
            print("  log:", l.strip()[:200])
    if not socks:
        print(open("/tmp/azure_mcp_probe.log").read()[-1500:])
        sys.exit(1)

    print("\n== HTTP matrix (defaults: loopback bind, incoming auth on) ==")
    show("POST / initialize, loopback Host 127.0.0.1:5000, no credential",
         curl("POST", INIT, BASE_H))
    show("GET /.well-known/oauth-protected-resource/ (no credential)",
         curl("GET", None, [], path="/.well-known/oauth-protected-resource/"))
    show("POST / initialize, Origin http://evil.example",
         curl("POST", INIT, BASE_H + ["Origin: http://evil.example"]))
    show("POST / initialize, Host: rebind.evil.example:5000",
         curl("POST", INIT, ["Host: rebind.evil.example:5000"] + BASE_H))
    show("OPTIONS / preflight, Origin http://evil.example",
         curl("OPTIONS", None, ["Origin: http://evil.example", "Access-Control-Request-Method: POST",
                                "Access-Control-Request-Headers: content-type,authorization"]))
    show("POST / initialize, Authorization: Bearer abc.def.ghi (fake token)",
         curl("POST", INIT, ["Authorization: Bearer abc.def.ghi"] + BASE_H))
    show("POST /mcp initialize (no such route)", curl("POST", INIT, BASE_H, path="/mcp"))
    show("GET / (no route)", curl("GET", None, []))
    if ip:
        show(f"POST / initialize via non-loopback {ip}:{PORT}, no credential",
             curl("POST", INIT, BASE_H, host=ip))
    print("\nalive at end:", p.poll() is None)
    stop(p)
    print("sockets after stop:", sorted(a for a in listen_addrs() if a.endswith(":" + str(PORT))))

    # ---- Run 2: ASPNETCORE_URLS wildcard bind ----
    print(f"\n== ASPNETCORE_URLS=http://0.0.0.0:{PORT2} (default env var, no extra flag) ==")
    env2 = dict(env)
    env2["ASPNETCORE_URLS"] = f"http://0.0.0.0:{PORT2}"
    log2 = open("/tmp/azure_mcp_probe2.log", "w")
    p2 = subprocess.Popen(["npx", "-y", PKG, "server", "start", "--transport", "http"],
                          cwd=HOME, stdin=subprocess.DEVNULL, stdout=log2, stderr=log2,
                          env=env2, start_new_session=True)
    t0 = time.time()
    socks2 = wait_port(p2, t0, PORT2)
    print(f"listening sockets for :{PORT2}: {socks2}  (after {time.time()-t0:.1f}s)")
    for l in open("/tmp/azure_mcp_probe2.log").read().splitlines():
        if "Now listening" in l:
            print("  log:", l.strip()[:200])
    if socks2 and ip:
        show(f"POST / initialize via non-loopback {ip}:{PORT2}, no credential",
             curl("POST", INIT, BASE_H, host=ip, port=PORT2))
        show(f"GET metadata via non-loopback {ip}:{PORT2}, no credential",
             curl("GET", None, [], host=ip, port=PORT2, path="/.well-known/oauth-protected-resource/"))
    stop(p2)
    print("sockets after stop:", sorted(a for a in listen_addrs() if a.endswith(":" + str(PORT2))))

    # ---- Run 3: explicit dangerous opt-out ----
    print("\n== --transport http --dangerously-disable-http-incoming-auth ==")
    log3 = open("/tmp/azure_mcp_probe3.log", "w")
    p3 = subprocess.Popen(["npx", "-y", PKG, "server", "start", "--transport", "http",
                           "--dangerously-disable-http-incoming-auth"],
                          cwd=HOME, stdin=subprocess.DEVNULL, stdout=log3, stderr=log3,
                          env=env, start_new_session=True)
    t0 = time.time()
    socks3 = wait_port(p3, t0, PORT)
    print(f"listening sockets for :{PORT}: {socks3}  (after {time.time()-t0:.1f}s)")
    warn = [l.strip()[:200] for l in open("/tmp/azure_mcp_probe3.log").read().splitlines()
            if re.search(r"danger|incoming|WARNING|warn:", l, re.I)]
    print(f"warning lines in startup log mentioning danger/auth: {len(warn)}  {warn[:3]}")
    if socks3:
        show("POST / initialize, no credential, auth disabled by the flag", curl("POST", INIT, BASE_H))
        st, hs, body, rc = curl("POST", json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}}), BASE_H)
        n = 0
        for line in body.splitlines():
            if line.startswith("data:"):
                try:
                    d = json.loads(line[5:])
                    n = len(d.get("result", {}).get("tools", [])) or n
                except Exception:
                    pass
        names = re.findall(r'"name":"([^"]+)"', body)
        print(f"   tools/list status: {st} | tools={n} | names in body={len(names)} first={names[:5]}")
    stop(p3)
    print("sockets after stop:", sorted(a for a in listen_addrs() if a.endswith(":" + str(PORT))))


if __name__ == "__main__":
    main()