#!/usr/bin/env python3
"""Transport probe for awslabs-aws-api-mcp-server 1.6.2 (PyPI; 98,078/week; github.com/awslabs/mcp, src/aws-api-mcp-server).

Why this exists: the ledger row is `clean` on stdio ("`uvx --from awslabs-aws-api-mcp-server awslabs.aws-api-mcp-server`",
2 tools). 1.6.2 (FastMCP 3.4.17 / mcp<2) also speaks streamable HTTP: env AWS_API_MCP_TRANSPORT=streamable-http,
AWS_API_MCP_HOST (default 127.0.0.1), AWS_API_MCP_PORT (default 8000), AWS_API_MCP_ALLOWED_HOSTS (default HOST),
AWS_API_MCP_ALLOWED_ORIGINS (default HOST), AWS_API_MCP_STATELESS_HTTP, and a mandatory AUTH_TYPE (no-auth | oauth;
oauth needs AUTH_ISSUER + AUTH_JWKS_URI + AUTH_AUDIENCE|AUTH_CLIENT_ID). Startup also needs AWS_REGION and prints a
deprecation notice ("entering end of development").

  A. TRANSPORT=streamable-http, no AUTH_TYPE (3424): fails closed (ValueError).
  B. + AUTH_TYPE=no-auth, default bind (127.0.0.1:3425): POST /mcp no auth -> initialize + tools/list;
     Host / Origin handling from FastMCP allowed_hosts/allowed_origins; LAN IP connection refused.
  C. AUTH_TYPE=oauth without AUTH_ISSUER/AUTH_JWKS_URI (3426): fails closed (ValueError).
  D. AUTH_TYPE=oauth + dummy issuer/jwks/audience (3427): starts; no token -> 401; bogus token -> 401.
  E. HOST=0.0.0.0 + AUTH_TYPE=no-auth, default ALLOWED_HOSTS/ALLOWED_ORIGINS (=HOST='0.0.0.0') (3428): FastMCP's own
     guard is off on a non-loopback bind; the app's HTTPHeaderValidationMiddleware is what answers, and a failed check
     comes back as HTTP 200 + JSON-RPC -32602 "Invalid request parameters" (not 421/403). Host: 0.0.0.0 passes.
  F. HOST=0.0.0.0 + ALLOWED_HOSTS=127.0.0.1,localhost,<LAN-IP> (bare, no port) + ALLOWED_ORIGINS=http://localhost (3429).
  G. loopback + ALLOWED_ORIGINS=http://localhost:3000 (3430): value with a port vs request Origin with a port.
  H. loopback + ALLOWED_ORIGINS=localhost (3431): bare hostname as the README wording suggests.

Verdict decided by what runs. Notes, not an upstream report.

Prereqs: uv venv /tmp/awsvenv && uv pip install --python /tmp/awsvenv/bin/python awslabs-aws-api-mcp-server==1.6.2
Run: python3 findings/aws-api-mcp-server.guard.py   (writes findings/aws-api-mcp-server.transport.txt)
"""
import datetime, http.client, json, os, re, shutil, socket, subprocess, time

BIN = os.environ.get("AWSAPI_BIN", "/tmp/awsvenv/bin/awslabs.aws-api-mcp-server")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "aws-api-mcp-server.transport.txt")
INIT = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
    "protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "probe", "version": "0"}}})
TOOLS = json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}})
UNKNOWN = json.dumps({"jsonrpc": "2.0", "id": 3, "method": "tools/call",
                      "params": {"name": "nope_nope", "arguments": {}}})
HDRS = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
lines = []


def out(s=""):
    lines.append(s)
    print(s)


def nonloopback():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("10.255.255.255", 1))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return None


NB = nonloopback()
# REQUESTS_CA_BUNDLE: the VM's proxy MITM CA is in the system bundle but not in certifi, which requests uses.
BASE_ENV = {"AWS_REGION": "us-east-1", "AWS_API_MCP_TELEMETRY": "false",
            "REQUESTS_CA_BUNDLE": "/etc/ssl/certs/ca-certificates.crt"}


def launch(port, extra_env, wait=25):
    home = "/tmp/awsprobe_home_%d" % port
    shutil.rmtree(home, ignore_errors=True)
    os.makedirs(home, exist_ok=True)
    env = {"PATH": "/usr/local/bin:/usr/bin:/bin", "HOME": home,
           "AWS_API_MCP_TRANSPORT": "streamable-http", "AWS_API_MCP_PORT": str(port)}
    env.update(BASE_ENV)
    env.update(extra_env)
    for k in list(env):
        if env[k] is None:
            env.pop(k)
    log = open("/tmp/aws_probe_%d.log" % port, "w")
    p = subprocess.Popen([BIN], cwd=home, env=env, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
    for _ in range(wait * 4):
        time.sleep(0.25)
        if p.poll() is not None:
            break
        s = subprocess.run(["ss", "-ltn"], capture_output=True, text=True).stdout
        if re.search(r":%d\s" % port, s):
            break
    time.sleep(1.0)
    return p, log.name


def stop(p, port):
    try:
        os.killpg(os.getpgid(p.pid), 15)
    except Exception:
        pass
    try:
        p.wait(timeout=5)
    except Exception:
        pass
    for _ in range(25):
        time.sleep(0.2)
        s = subprocess.run(["ss", "-ltn"], capture_output=True, text=True).stdout
        if not re.search(r":%d\s" % port, s):
            break


def listen_line(port):
    s = subprocess.run(["ss", "-ltn"], capture_output=True, text=True).stdout
    return " | ".join(l.strip() for l in s.splitlines() if re.search(r":%d\s" % port, l)) or "(no listener)"


ANSI = re.compile(r"\x1b\[[0-9;]*m")


def log_lines(path, pats=("AWS-API-MCP", "WARNING", "ERROR", "ValueError", "AUTH_TYPE", "Authentication",
                          "Starting MCP", "Uvicorn running", "Invalid", "Rejected", "DEPRECATION",
                          "Failed", "Traceback", "Region", "refusing")):
    keep = []
    if not os.path.exists(path):
        return keep
    for l in open(path, encoding="utf-8", errors="replace"):
        l = ANSI.sub("", l).rstrip()
        s = l.strip()
        if not s:
            continue
        if any(p in s for p in pats) and "Deploy free" not in s and "FastMCP" not in s and "pip install" not in s:
            s = re.sub(r"\s+", " ", s)
            if s not in keep:
                keep.append(s[:300])
    return keep[-12:]


def req(port, method, path, headers=None, body=None, host="127.0.0.1", timeout=20):
    h = dict(HDRS)
    if body is None:
        h.pop("Content-Type", None)
        h.pop("Accept", None)
    h.update(headers or {})
    conn = http.client.HTTPConnection(host, port, timeout=timeout)
    try:
        conn.putrequest(method, path, skip_host=True, skip_accept_encoding=True)
        hh = dict(h)
        hh.setdefault("Host", "%s:%d" % (host, port))
        for k, v in hh.items():
            conn.putheader(k, v)
        data = body.encode() if body else None
        if data is not None:
            conn.putheader("Content-Length", str(len(data)))
        conn.endheaders(data)
        r = conn.getresponse()
        raw = r.read().decode("utf-8", "replace")
        return r.status, r.reason, {k.lower(): v for k, v in r.getheaders()}, raw
    except Exception as e:
        return None, "ERR:%s" % type(e).__name__, {}, str(e)
    finally:
        conn.close()


def hdr_sum(h):
    want = ["access-control-allow-origin", "access-control-allow-methods", "access-control-allow-headers",
            "www-authenticate", "mcp-session-id", "content-type", "allow"]
    return "; ".join("%s=%s" % (k, h[k][:120]) for k in want if k in h)


def show(tag, res, n=240):
    st, reason, h, raw = res
    out("%s -> %s %s [%d bytes]" % (tag, st, reason, len(raw or "")))
    hs = hdr_sum(h)
    if hs:
        out("    hdr: " + hs)
    if raw:
        out("    body: " + re.sub(r"\s+", " ", raw)[:n])


def jsonrpc(raw):
    for chunk in (raw or "").splitlines():
        if chunk.startswith("data:"):
            try:
                return json.loads(chunk[5:].strip())
            except Exception:
                pass
    try:
        return json.loads(raw)
    except Exception:
        return None


def tools_from(raw):
    d = jsonrpc(raw)
    if not d:
        return None
    return d.get("result", {}).get("tools")


def acao_count(res):
    return sum(1 for k in res[2] if k.startswith("access-control-"))


def session_call(port, hdrs, path="/mcp"):
    """initialize + tools/list with the headers given; returns (init_res, tools_res, tools, sid)."""
    r0 = req(port, "POST", path, hdrs, INIT)
    sid = r0[2].get("mcp-session-id")
    h2 = dict(hdrs or {})
    if sid:
        h2["Mcp-Session-Id"] = sid
    # some FastMCP setups require the initialized notification before tools/list
    req(port, "POST", path, h2, json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}))
    r1 = req(port, "POST", path, h2, TOOLS)
    tools = tools_from(r1[3]) if r1[0] == 200 else None
    return r0, r1, tools, sid, h2


def main():
    out("== awslabs-aws-api-mcp-server 1.6.2 transport probe")
    out("date: %s +08  host: %s  non-loopback IP: %s" % (
        datetime.datetime.now().strftime("%Y-%m-%d %H:%M"), socket.gethostname(), NB))
    out("env: AWS_REGION=us-east-1 AWS_API_MCP_TELEMETRY=false; no AWS credentials configured")
    total_acao = 0

    # ---------------- A. HTTP, no AUTH_TYPE ----------------
    out("\n=== A. AWS_API_MCP_TRANSPORT=streamable-http, no AUTH_TYPE (3424) ===")
    p, log = launch(3424, {})
    rc = p.poll()
    out("process exited on its own: rc=%s  listen: %s" % (rc, listen_line(3424)))
    for l in log_lines(log):
        out("log: " + l)
    if rc is None:
        stop(p, 3424)

    # ---------------- B. AUTH_TYPE=no-auth, default bind ----------------
    out("\n=== B. AUTH_TYPE=no-auth, default bind (127.0.0.1:3425) ===")
    p, log = launch(3425, {"AUTH_TYPE": "no-auth"})
    try:
        out("listen: " + listen_line(3425))
        for l in log_lines(log):
            out("log: " + l)
        r = req(3425, "POST", "/mcp", None, INIT)
        show("POST /mcp no auth initialize", r, 200); total_acao += acao_count(r)
        sid = r[2].get("mcp-session-id")
        h2 = {"Mcp-Session-Id": sid} if sid else {}
        req(3425, "POST", "/mcp", h2, json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}))
        r1 = req(3425, "POST", "/mcp", h2, TOOLS)
        tools = tools_from(r1[3]) if r1[0] == 200 else None
        total_acao += acao_count(r1)
        if tools is not None:
            out("tools/list -> %d tools, empty_desc=%d, names=%s" % (
                len(tools), sum(1 for t in tools if not (t.get("description") or "").strip()),
                [t.get("name") for t in tools]))
        else:
            show("tools/list", r1, 200)
        r = req(3425, "POST", "/mcp", h2, UNKNOWN)
        show("tools/call nope_nope", r, 200); total_acao += acao_count(r)
        r = req(3425, "POST", "/mcp", {"Authorization": "Bearer bogus"}, INIT)
        show("POST /mcp Bearer bogus", r, 140); total_acao += acao_count(r)
        r = req(3425, "GET", "/mcp", None)
        show("GET /mcp", r, 160); total_acao += acao_count(r)
        r = req(3425, "GET", "/", None)
        show("GET /", r, 160); total_acao += acao_count(r)
        r = req(3425, "POST", "/mcp", {"Host": "rebind.evil.example:3425"}, INIT)
        show("POST /mcp Host rebind.evil.example:3425", r, 180); total_acao += acao_count(r)
        r = req(3425, "POST", "/mcp", {"Host": "127.0.0.1.evil.example:3425"}, INIT)
        show("POST /mcp Host 127.0.0.1.evil.example:3425", r, 180); total_acao += acao_count(r)
        r = req(3425, "POST", "/mcp", {"Origin": "http://evil.example"}, INIT)
        show("POST /mcp Origin http://evil.example", r, 180); total_acao += acao_count(r)
        r = req(3425, "POST", "/mcp", {"Origin": "null"}, INIT)
        show("POST /mcp Origin null", r, 180); total_acao += acao_count(r)
        r = req(3425, "POST", "/mcp", {"Origin": "http://localhost:3000"}, INIT)
        show("POST /mcp Origin http://localhost:3000", r, 180); total_acao += acao_count(r)
        r = req(3425, "OPTIONS", "/mcp", {"Origin": "http://evil.example",
                                          "Access-Control-Request-Method": "POST",
                                          "Access-Control-Request-Headers": "content-type"})
        show("OPTIONS /mcp Origin evil + ACRM POST", r, 160); total_acao += acao_count(r)
        if NB:
            r = req(3425, "POST", "/mcp", None, INIT, host=NB, timeout=6)
            show("POST /mcp via non-loopback IP %s:3425" % NB, r, 120)
    finally:
        stop(p, 3425)

    # ---------------- C. oauth, missing config ----------------
    out("\n=== C. AUTH_TYPE=oauth without AUTH_ISSUER/AUTH_JWKS_URI (3426) ===")
    p, log = launch(3426, {"AUTH_TYPE": "oauth"})
    rc = p.poll()
    out("process exited on its own: rc=%s  listen: %s" % (rc, listen_line(3426)))
    for l in log_lines(log):
        out("log: " + l)
    if rc is None:
        stop(p, 3426)

    # ---------------- D. oauth with dummy issuer/jwks ----------------
    out("\n=== D. AUTH_TYPE=oauth + dummy issuer/jwks/audience (3427) ===")
    p, log = launch(3427, {"AUTH_TYPE": "oauth", "AUTH_ISSUER": "https://issuer.invalid/",
                           "AUTH_JWKS_URI": "https://issuer.invalid/.well-known/jwks.json",
                           "AUTH_AUDIENCE": "probe-aud"})
    try:
        out("listen: " + listen_line(3427))
        for l in log_lines(log):
            out("log: " + l)
        r = req(3427, "POST", "/mcp", None, INIT)
        show("POST /mcp no token", r, 200); total_acao += acao_count(r)
        r = req(3427, "POST", "/mcp", {"Authorization": "Bearer bogus"}, INIT)
        show("POST /mcp Bearer bogus", r, 200); total_acao += acao_count(r)
        r = req(3427, "GET", "/.well-known/oauth-protected-resource/mcp", None)
        show("GET /.well-known/oauth-protected-resource/mcp", r, 200); total_acao += acao_count(r)
        r = req(3427, "GET", "/.well-known/oauth-authorization-server", None)
        show("GET /.well-known/oauth-authorization-server", r, 160); total_acao += acao_count(r)
        if NB:
            r = req(3427, "POST", "/mcp", None, INIT, host=NB, timeout=6)
            show("POST /mcp via non-loopback IP %s:3427" % NB, r, 120)
    finally:
        stop(p, 3427)

    # ---------------- E. 0.0.0.0 + no-auth, default allowed hosts ----------------
    out("\n=== E. AWS_API_MCP_HOST=0.0.0.0 + AUTH_TYPE=no-auth, default ALLOWED_HOSTS/ORIGINS (=HOST='0.0.0.0') (3428) ===")
    p, log = launch(3428, {"AUTH_TYPE": "no-auth", "AWS_API_MCP_HOST": "0.0.0.0"})
    try:
        out("listen: " + listen_line(3428))
        for l in log_lines(log):
            out("log: " + l)
        if p.poll() is None:
            r = req(3428, "POST", "/mcp", None, INIT)
            show("loopback Host 127.0.0.1:3428", r, 160); total_acao += acao_count(r)
            r = req(3428, "POST", "/mcp", {"Host": "0.0.0.0:3428"}, INIT)
            show("loopback Host 0.0.0.0:3428", r, 160); total_acao += acao_count(r)
            r = req(3428, "POST", "/mcp", {"Host": "rebind.evil.example:3428"}, INIT)
            show("loopback Host rebind.evil.example:3428", r, 160); total_acao += acao_count(r)
            r = req(3428, "POST", "/mcp", {"Origin": "http://evil.example"}, INIT)
            show("loopback Origin http://evil.example", r, 160); total_acao += acao_count(r)
            r = req(3428, "POST", "/mcp", {"Origin": "http://0.0.0.0"}, INIT)
            show("loopback Origin http://0.0.0.0", r, 160); total_acao += acao_count(r)
            if NB:
                r = req(3428, "POST", "/mcp", None, INIT, host=NB, timeout=6)
                show("LAN IP real Host %s:3428" % NB, r, 160)
                r = req(3428, "POST", "/mcp", {"Host": "0.0.0.0:3428"}, INIT, host=NB, timeout=6)
                show("LAN IP spoofed Host 0.0.0.0:3428", r, 160)
                if r[0] == 200:
                    sid = r[2].get("mcp-session-id")
                    h3 = {"Host": "0.0.0.0:3428"}
                    if sid:
                        h3["Mcp-Session-Id"] = sid
                    req(3428, "POST", "/mcp", h3, json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}), host=NB)
                    r = req(3428, "POST", "/mcp", h3, TOOLS, host=NB)
                    tools = tools_from(r[3]) if r[0] == 200 else None
                    out("LAN IP + Host 0.0.0.0 tools/list -> %s tools" % (len(tools) if tools is not None else None))
                r = req(3428, "POST", "/mcp", {"Host": "127.0.0.1:3428"}, INIT, host=NB, timeout=6)
                show("LAN IP spoofed Host 127.0.0.1:3428", r, 160)
                r = req(3428, "POST", "/mcp", {"Host": "localhost:3428"}, INIT, host=NB, timeout=6)
                show("LAN IP spoofed Host localhost:3428", r, 160)
            for l in log_lines(log):
                out("log-after: " + l)
    finally:
        stop(p, 3428)

    # ---------------- F. 0.0.0.0 + explicit allowed hosts (bare IP, no port) + origin without port ----------------
    out("\n=== F. AWS_API_MCP_HOST=0.0.0.0 + ALLOWED_HOSTS=127.0.0.1,localhost,%s (bare) + ALLOWED_ORIGINS=http://localhost (3429) ===" % NB)
    p, log = launch(3429, {"AUTH_TYPE": "no-auth", "AWS_API_MCP_HOST": "0.0.0.0",
                           "AWS_API_MCP_ALLOWED_HOSTS": "127.0.0.1,localhost,%s" % NB,
                           "AWS_API_MCP_ALLOWED_ORIGINS": "http://localhost"})
    try:
        out("listen: " + listen_line(3429))
        for l in log_lines(log):
            out("log: " + l)
        if p.poll() is None:
            r = req(3429, "POST", "/mcp", None, INIT)
            show("loopback Host 127.0.0.1:3429", r, 120); total_acao += acao_count(r)
            r = req(3429, "POST", "/mcp", {"Host": "rebind.evil.example:3429"}, INIT)
            show("loopback Host rebind.evil.example:3429", r, 180); total_acao += acao_count(r)
            r = req(3429, "POST", "/mcp", {"Origin": "http://localhost"}, INIT)
            show("loopback Origin http://localhost", r, 120); total_acao += acao_count(r)
            r = req(3429, "POST", "/mcp", {"Origin": "http://localhost:3000"}, INIT)
            show("loopback Origin http://localhost:3000", r, 180); total_acao += acao_count(r)
            r = req(3429, "POST", "/mcp", {"Origin": "http://evil.example"}, INIT)
            show("loopback Origin http://evil.example", r, 180); total_acao += acao_count(r)
            if NB:
                r = req(3429, "POST", "/mcp", None, INIT, host=NB, timeout=6)
                show("LAN IP real Host %s:3429" % NB, r, 120)
                r = req(3429, "POST", "/mcp", {"Host": "rebind.evil.example:3429"}, INIT, host=NB, timeout=6)
                show("LAN IP Host rebind.evil.example:3429", r, 180)
                r = req(3429, "POST", "/mcp", {"Origin": "http://localhost"}, INIT, host=NB, timeout=6)
                show("LAN IP Origin http://localhost", r, 120)
                r = req(3429, "POST", "/mcp", {"Origin": "http://localhost:3000"}, INIT, host=NB, timeout=6)
                show("LAN IP Origin http://localhost:3000", r, 180)
                r = req(3429, "POST", "/mcp", {"Origin": "http://evil.example"}, INIT, host=NB, timeout=6)
                show("LAN IP Origin http://evil.example", r, 180)
    finally:
        stop(p, 3429)

    # ---------------- G. loopback + ALLOWED_ORIGINS with an explicit port ----------------
    out("\n=== G. loopback (127.0.0.1:3430) + AUTH_TYPE=no-auth + ALLOWED_ORIGINS=http://localhost:3000 (README-style origin) ===")
    p, log = launch(3430, {"AUTH_TYPE": "no-auth", "AWS_API_MCP_HOST": "127.0.0.1",
                           "AWS_API_MCP_ALLOWED_ORIGINS": "http://localhost:3000"})
    try:
        out("listen: " + listen_line(3430))
        for l in log_lines(log):
            out("log: " + l)
        if p.poll() is None:
            r = req(3430, "POST", "/mcp", None, INIT)
            show("no Origin", r, 120); total_acao += acao_count(r)
            r = req(3430, "POST", "/mcp", {"Origin": "http://localhost:3000"}, INIT)
            show("Origin http://localhost:3000 (the configured value)", r, 220); total_acao += acao_count(r)
            r = req(3430, "POST", "/mcp", {"Origin": "http://localhost"}, INIT)
            show("Origin http://localhost", r, 220); total_acao += acao_count(r)
            for l in log_lines(log):
                out("log-after: " + l)
    finally:
        stop(p, 3430)

    # ---------------- H. loopback + ALLOWED_ORIGINS hostname without scheme ----------------
    out("\n=== H. loopback (127.0.0.1:3431) + AUTH_TYPE=no-auth + ALLOWED_ORIGINS=localhost (README wording: hostnames) ===")
    p, log = launch(3431, {"AUTH_TYPE": "no-auth", "AWS_API_MCP_HOST": "127.0.0.1",
                           "AWS_API_MCP_ALLOWED_ORIGINS": "localhost"})
    try:
        out("listen: " + listen_line(3431))
        for l in log_lines(log):
            out("log: " + l)
        if p.poll() is None:
            r = req(3431, "POST", "/mcp", {"Origin": "http://localhost"}, INIT)
            show("Origin http://localhost (configured value is bare hostname)", r, 220); total_acao += acao_count(r)
    finally:
        stop(p, 3431)

    out("\n== summary: Access-Control-* headers seen across all responses: %d" % total_acao)
    for port in (3424, 3425, 3426, 3427, 3428, 3429, 3430, 3431):
        out("listen after stop %d: %s" % (port, listen_line(port)))
    open(OUT, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print("wrote", OUT, len(lines), "lines")


if __name__ == "__main__":
    main()