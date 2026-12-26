#!/usr/bin/env python3
"""Transport probe for kubernetes-mcp-server v0.2.0 (npm wrapper `kubernetes-mcp-server` 0.2.0,
59,559/wk; Go binary from containers/kubernetes-mcp-server).

HTTP mode is opt-in through a TOML config: `port = "8000"` alone starts a Streamable HTTP
server at /mcp (plus /healthz, /stats, /metrics). The server needs a kubeconfig with a
current-context, so this probe writes a dummy one pointing at 127.0.0.1:6443 (nothing there;
the API calls just log connection-refused errors and the HTTP listener still serves MCP).

Run A: `port = "8000"` only (no bind_address, no TLS, no OAuth) -> what is the default surface?
Run B: `bind_address = "127.0.0.1"` -> does the opt-in loopback bind hold, and what happens to a
rebound Host / foreign Origin then?

Output: findings/kubernetes-mcp-server.transport.txt (needs curl, ss, the Go binary; set
KUBE_MCP_BIN or let it look in the npx cache).
"""
import glob, json, os, re, subprocess, sys, time

PORT = 8000
INIT = {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
    "protocolVersion": "2025-06-18", "capabilities": {},
    "clientInfo": {"name": "mcpsmelt", "version": "0.1.0"}}}
INIT_S = json.dumps(INIT)
BASE_H = ["Accept: application/json, text/event-stream", "Content-Type: application/json"]

KUBECONFIG = """apiVersion: v1
kind: Config
clusters:
- name: dummy
  cluster:
    server: https://127.0.0.1:6443
    insecure-skip-tls-verify: true
contexts:
- name: dummy
  context:
    cluster: dummy
    user: dummy
current-context: dummy
users:
- name: dummy
  user:
    token: dummy-token
"""


def find_bin():
    b = os.environ.get("KUBE_MCP_BIN")
    if b and os.path.exists(b):
        return b
    hits = glob.glob("/runtime/cache/npm/_npx/*/node_modules/kubernetes-mcp-server-linux-*/bin/*")
    hits += glob.glob(os.path.expanduser("~/.npm/_npx/*/node_modules/kubernetes-mcp-server-linux-*/bin/*"))
    return hits[0] if hits else None


def listen_addrs():
    out = subprocess.run(["ss", "-ltnH"], capture_output=True, text=True).stdout
    return {l.split()[3] for l in out.splitlines() if len(l.split()) >= 4}


def wait_port(p, t0, port, limit=40):
    while time.time() - t0 < limit:
        b = next((a for a in listen_addrs() if a.endswith(":" + str(port))), None)
        if b or p.poll() is not None:
            return b
        time.sleep(0.3)
    return None


def http(label, method="POST", data=None, headers=None, host="127.0.0.1", path="/mcp", port=PORT):
    args = ["curl", "-s", "-i", "--max-time", "15", "-X", method]
    for h in headers or []:
        args += ["-H", h]
    if data is not None:
        args += ["--data", data]
    if host != "127.0.0.1":
        args = ["curl", "--noproxy", "*"] + args[1:]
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
    for h in ("mcp-session-id", "www-authenticate", "allow", "content-type"):
        if h in hs:
            keep.append(h + "=" + hs[h][:70])
    print(f"-- {label}\n   {status} | " + " | ".join(keep) + f" | body={body[:260].replace(chr(10),' ')}")
    return status, hs, body


def main():
    b = find_bin()
    if not b:
        sys.exit("kubernetes-mcp-server binary not found (set KUBE_MCP_BIN)")
    kc = "/tmp/kmcp_probe.kubeconfig"
    open(kc, "w").write(KUBECONFIG)
    env = dict(os.environ)
    env["KUBECONFIG"] = kc
    env["HOME"] = "/tmp/kmcp_probe_home"
    os.makedirs(env["HOME"], exist_ok=True)
    ver = subprocess.run([b, "--version"], capture_output=True, text=True).stdout.strip()
    print(f"binary: {b}\nversion: {ver}")

    for tag, cfg in (("A", 'port = "8000"\n'),
                     ("B", 'port = "8000"\nbind_address = "127.0.0.1"\n')):
        cfgp = f"/tmp/kmcp_probe_{tag}.toml"
        open(cfgp, "w").write(cfg)
        before = listen_addrs()
        logp = f"/tmp/kmcp_probe_{tag}.log"
        log = open(logp, "w")
        p = subprocess.Popen([b, "--config", cfgp], cwd="/tmp", stdin=subprocess.DEVNULL,
                             stdout=log, stderr=log, env=env, start_new_session=True)
        t0 = time.time()
        bound = wait_port(p, t0, PORT)
        print(f"\n== Run {tag}: config {cfg.strip()!r} ==")
        print(f"listening socket for :{PORT}: {bound}  (after {time.time()-t0:.1f}s)")
        if not bound:
            print(open(logp).read()[-1200:])
            sys.exit(1)
        for line in open(logp).read().splitlines():
            if "WARN" in line or "HTTP server starting" in line:
                print("  log:", line.strip()[:320])

        def section(t):
            print("\n-- " + t)

        section("no-credential MCP session on loopback")
        s, hs, body = http("POST /mcp initialize, Host 127.0.0.1:8000, no credential", data=INIT_S, headers=BASE_H)
        sid = hs.get("mcp-session-id")
        if sid:
            H2 = BASE_H + [f"mcp-session-id: {sid}", "MCP-Protocol-Version: 2025-06-18"]
            http("POST /mcp notifications/initialized",
                 data=json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}), headers=H2)
            s, hs2, body2 = http("POST /mcp tools/list (valid session, no credential)",
                                 data=json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}}), headers=H2)
            names = re.findall(r'"name":\s*"([^"]+)"', body2)
            print(f"   tools seen in body: {len(names)}  first={names[:14]}")
            if "error" in body2[:120]:
                print("   tools/list error body:", body2[:240].replace("\n", " "))
            http("POST /mcp tools/call pods_list (valid session, no credential)",
                 data=json.dumps({"jsonrpc": "2.0", "id": 3, "method": "tools/call",
                                  "params": {"name": "pods_list", "arguments": {}}}), headers=H2)

        section("Host / Origin matrix")
        http("POST /mcp initialize, Origin http://evil.example", data=INIT_S, headers=BASE_H + ["Origin: http://evil.example"])
        http("POST /mcp initialize, Origin http://localhost:5173", data=INIT_S, headers=BASE_H + ["Origin: http://localhost:5173"])
        http("POST /mcp initialize, Host: rebind.evil.example:8000", data=INIT_S,
             headers=["Host: rebind.evil.example:8000"] + BASE_H)
        http("POST /mcp initialize, Host: localhost:9999 (loopback name, other port)", data=INIT_S,
             headers=["Host: localhost:9999"] + BASE_H)
        http("OPTIONS /mcp preflight, Origin http://evil.example", method="OPTIONS",
             headers=["Origin: http://evil.example", "Access-Control-Request-Method: POST",
                      "Access-Control-Request-Headers: content-type,mcp-protocol-version"])

        section("other routes, no credential")
        http("GET /mcp without session", method="GET", headers=["Accept: text/event-stream"])
        http("GET /healthz", method="GET", path="/healthz")
        http("GET /stats", method="GET", path="/stats")
        http("GET /metrics (first 160 bytes)", method="GET", path="/metrics")

        section("non-loopback interface")
        ips = subprocess.run(["hostname", "-I"], capture_output=True, text=True).stdout.split()
        if ips:
            http(f"POST /mcp initialize via {ips[0]}:{PORT}, no credential", data=INIT_S, headers=BASE_H, host=ips[0])
            http(f"POST /mcp initialize via {ips[0]}:{PORT}, Host: rebind.evil.example:8000", data=INIT_S,
                 headers=["Host: rebind.evil.example:8000"] + BASE_H, host=ips[0])
            http(f"GET /stats via {ips[0]}:{PORT}, no credential", method="GET", path="/stats", host=ips[0])
        else:
            print("  (no non-loopback IP)")
        alive = p.poll() is None
        print("\nalive at end:", alive)
        try:
            os.killpg(os.getpgid(p.pid), 15)
        except Exception:
            p.kill()
        try:
            p.wait(timeout=6)
        except Exception:
            pass
        time.sleep(0.5)
        print("extra sockets still open after stop:", sorted(listen_addrs() - before))


if __name__ == "__main__":
    main()