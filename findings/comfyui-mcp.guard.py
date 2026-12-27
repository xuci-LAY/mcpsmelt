#!/usr/bin/env python3
"""Transport probe for comfyui-mcp 1.3.0 (npm; github.com/artokun/comfyui-mcp).

Ledger already lists comfyui-mcp (69,312/wk) as clean over stdio (41 tools at 1.1.0); it was never
transport-probed. 1.3.0 ships dist/transport/http.js: an opt-in streamable-HTTP lane (`--http` or
`--transport http` or env MCP_TRANSPORT=http; default stdio). CLI defaults: --host 127.0.0.1
(env MCP_HOST), --port 9100 (env MCP_PORT), token from --token or env COMFYUI_MCP_HTTP_TOKEN.

Source-read guard model (dist/transport/http.js):
  * `if (!token && !loopback) throw` — hard refusal on a non-loopback bind without a token, unless
    --allow-unauthenticated-non-loopback / COMFYUI_MCP_ALLOW_UNAUTH=1 (then only a WARN).
  * When no token AND loopback: any request carrying an Origin header is 403 ("Forbidden host or
    browser origin"), and Host must be one of loopbackAuthorities(port) (localhost/127.0.0.1/[::1]/
    [::ffff:127.0.0.1] + ":" + actual socket port); the SDK StreamableHTTPServerTransport is also
    created with enableDnsRebindingProtection + allowedHosts=loopbackAuthorities, allowedOrigins=[].
  * When a token is set the Origin/Host gate is skipped entirely (comment: token-authenticated
    clients can use a public reverse proxy) and the auth gate is Bearer <token> or X-API-Key <token>
    (timingSafeEqual) -> 401 otherwise.
  * Non-loopback without token via the explicit opt-in: allowedHosts undefined (no Host check) but
    Origin header still 403.
  * Unknown/missing session: unknown id -> 404; no id + non-initialize -> 400; path != /mcp -> 404.

  A. 3438 `--http` default loopback, no token: open on loopback, Origin 403, Host allowlist, no CORS
  B. 3439 `--http --host 0.0.0.0` no token: must refuse to start
  C. 3440 `--http --host 0.0.0.0 --token s3cret`: 401 without token over LAN, token -> tools; Origin/Host?
  D. 3441 `--http --host 0.0.0.0 --allow-unauthenticated-non-loopback`: WARN + open, Origin still 403
  E. 3442 `--http --token s3cret` loopback: 401 no token, token ok, Origin skipped, unknown session 404
  F. 3443 env only: MCP_TRANSPORT=http MCP_HOST=0.0.0.0 MCP_PORT=3443 COMFYUI_MCP_HTTP_TOKEN=s3cret

Prereqs: npm install comfyui-mcp@1.3.0 into /tmp/comfyinst (npm install --prefix /tmp/comfyinst comfyui-mcp@1.3.0)
Run: python3 findings/comfyui-mcp.guard.py   (writes findings/comfyui-mcp.transport.txt)
"""
import datetime, http.client, json, os, re, shutil, socket, subprocess, time

BIN = os.environ.get("COMFYUI_BIN", "/tmp/comfyinst/node_modules/.bin/comfyui-mcp")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "comfyui-mcp.transport.txt")
INIT = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
    "protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "probe", "version": "0"}}})
READY = json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"})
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


def launch(port, args, extra_env=None, wait=40):
    home = "/tmp/comfyprobe_home_%d" % port
    shutil.rmtree(home, ignore_errors=True)
    os.makedirs(home, exist_ok=True)
    env = {"PATH": "/usr/local/bin:/usr/bin:/bin", "HOME": home}
    env.update(extra_env or {})
    log = open("/tmp/comfy_probe_%d.log" % port, "w")
    p = subprocess.Popen([BIN] + args, cwd="/tmp", env=env, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
    for _ in range(wait * 4):
        time.sleep(0.25)
        if p.poll() is not None:
            break
        s = subprocess.run(["ss", "-ltn"], capture_output=True, text=True).stdout
        if re.search(r":%d\s" % port, s):
            break
    time.sleep(1.5)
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


def log_lines(path, pats=("running on", "Refusing", "OPEN", "WARNING", "warn", "ERROR", "Error", "not detected",
                          "Traceback", "comfyui-mcp", "HTTP MCP", "token", "Forbidden", "Unauthorized")):
    keep = []
    if not os.path.exists(path):
        return keep
    for l in open(path, encoding="utf-8", errors="replace"):
        l = ANSI.sub("", l).rstrip()
        s = l.strip()
        if not s:
            continue
        if any(p in s for p in pats):
            s = re.sub(r"\s+", " ", s)
            if s not in keep:
                keep.append(s[:300])
    return keep[-14:]


def req(port, method, path, headers=None, body=None, host="127.0.0.1", timeout=25):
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


def handshake(port, headers=None, host="127.0.0.1", timeout=25):
    r = req(port, "POST", "/mcp", headers, INIT, host=host, timeout=timeout)
    sid = r[2].get("mcp-session-id")
    sch = dict(headers or {})
    if sid:
        sch["Mcp-Session-Id"] = sid
    if r[0] == 200 and sid:
        req(port, "POST", "/mcp", sch, READY, host=host, timeout=timeout)
    return r, sch


def list_tools(port, sch, host="127.0.0.1"):
    r = req(port, "POST", "/mcp", sch, TOOLS, host=host)
    tools = tools_from(r[3]) if r[0] == 200 else None
    out("tools/list -> %s tools=%s empty_desc=%s" % (
        r[0], len(tools) if tools is not None else None,
        sum(1 for t in (tools or []) if not (t.get("description") or "").strip())))
    if tools:
        out("    tools: " + ", ".join(t["name"] for t in tools[:60]))
    return tools, r


def main():
    out("== comfyui-mcp 1.3.0 transport probe")
    out("date: %s +08  host: %s  non-loopback IP: %s" % (
        datetime.datetime.now().strftime("%Y-%m-%d %H:%M"), socket.gethostname(), NB))
    out("env: no ComfyUI running; no COMFYUI_MCP_* env; node %s" % subprocess.run(
        ["node", "-v"], capture_output=True, text=True).stdout.strip())
    total_acao = 0
    pts = []

    # ---------------- A. loopback default ----------------
    pts.append(3438)
    out("\n=== A. --http (default host 127.0.0.1, port 3438), no token ===")
    p, log = launch(3438, ["--http", "--port", "3438"])
    try:
        out("listen: " + listen_line(3438))
        for l in log_lines(log):
            out("log: " + l)
        r, sch = handshake(3438)
        show("POST /mcp initialize, no credentials", r, 300); total_acao += acao_count(r)
        _, r = list_tools(3438, sch); total_acao += acao_count(r)
        r = req(3438, "POST", "/mcp", sch, UNKNOWN)
        show("POST /mcp tools/call unknown tool", r, 260)
        r = req(3438, "POST", "/mcp", dict(sch, Host="rebind.evil.example:3438"), INIT)
        show("POST /mcp + Host rebind.evil.example:3438", r, 140); total_acao += acao_count(r)
        r = req(3438, "POST", "/mcp", {"Host": "localhost:3438"}, INIT)
        show("POST /mcp + Host localhost:3438 (fresh, no session header)", r, 140); total_acao += acao_count(r)
        r = req(3438, "POST", "/mcp", {"Host": "127.0.0.1:9100"}, INIT)
        show("POST /mcp + Host 127.0.0.1:9100 (wrong port, fresh)", r, 140); total_acao += acao_count(r)
        r = req(3438, "POST", "/mcp", dict(sch, Origin="http://evil.example"), INIT)
        show("POST /mcp + Origin http://evil.example", r, 140); total_acao += acao_count(r)
        r = req(3438, "POST", "/mcp", dict(sch, Origin="null"), INIT)
        show("POST /mcp + Origin null", r, 140); total_acao += acao_count(r)
        r = req(3438, "POST", "/mcp", dict(sch, Origin="http://localhost:3438"), INIT)
        show("POST /mcp + Origin http://localhost:3438 (same origin)", r, 140); total_acao += acao_count(r)
        r = req(3438, "OPTIONS", "/mcp", {"Origin": "http://evil.example", "Access-Control-Request-Method": "POST"})
        show("OPTIONS /mcp Origin http://evil.example + ACRM POST", r, 140); total_acao += acao_count(r)
        r = req(3438, "GET", "/mcp"); show("GET /mcp (no session)", r, 120); total_acao += acao_count(r)
        r = req(3438, "GET", "/"); show("GET /", r, 120)
        r = req(3438, "POST", "/mcp", {"Authorization": "Bearer bogus"}, INIT)
        show("POST /mcp + Authorization: Bearer bogus (no token configured)", r, 140); total_acao += acao_count(r)
        r = req(3438, "POST", "/mcp", {"Mcp-Session-Id": "00000000-0000-0000-0000-000000000000"}, TOOLS)
        show("POST /mcp + unknown mcp-session-id", r, 140)
        r = req(3438, "POST", "/mcp", None, TOOLS)
        show("POST /mcp tools/list without session", r, 120)
        if NB:
            r = req(3438, "POST", "/mcp", None, INIT, host=NB, timeout=5)
            out("POST /mcp via non-loopback IP %s -> %s %s" % (NB, r[0], r[1]))
    finally:
        stop(p, 3438)

    # ---------------- B. non-loopback, no token: refusal ----------------
    pts.append(3439)
    out("\n=== B. --http --host 0.0.0.0 --port 3439, no token (expect refusal) ===")
    p, log = launch(3439, ["--http", "--host", "0.0.0.0", "--port", "3439"], wait=15)
    try:
        out("listen: " + listen_line(3439))
        out("exit code: %s" % p.poll())
        if p.poll() is None:
            r, sch = handshake(3439)
            show("POST /mcp initialize (still running!)", r, 140)
        for l in log_lines(log):
            out("log: " + l)
    finally:
        stop(p, 3439)

    # ---------------- C. wildcard + token ----------------
    pts.append(3440)
    out("\n=== C. --http --host 0.0.0.0 --port 3440 --token s3cret ===")
    p, log = launch(3440, ["--http", "--host", "0.0.0.0", "--port", "3440", "--token", "s3cret"])
    try:
        out("listen: " + listen_line(3440))
        for l in log_lines(log):
            out("log: " + l)
        if NB:
            r = req(3440, "POST", "/mcp", None, INIT, host=NB)
            show("LAN IP initialize, no credentials", r, 160); total_acao += acao_count(r)
            r = req(3440, "POST", "/mcp", {"Authorization": "Bearer wrong"}, INIT, host=NB)
            show("LAN IP initialize, Bearer wrong", r, 160); total_acao += acao_count(r)
            r, sch = handshake(3440, {"Authorization": "Bearer s3cret"}, host=NB)
            show("LAN IP initialize, Bearer s3cret", r, 260); total_acao += acao_count(r)
            if r[0] == 200:
                _, r = list_tools(3440, sch, host=NB); total_acao += acao_count(r)
                r = req(3440, "POST", "/mcp", {"Authorization": "Bearer s3cret", "Origin": "http://evil.example"}, INIT, host=NB)
                show("LAN IP + Bearer s3cret + Origin http://evil.example (fresh initialize)", r, 140); total_acao += acao_count(r)
                r = req(3440, "POST", "/mcp", {"Authorization": "Bearer s3cret", "Host": "rebind.evil.example:3440"}, INIT, host=NB)
                show("LAN IP + Bearer s3cret + Host rebind.evil.example:3440 (fresh initialize)", r, 140); total_acao += acao_count(r)
                r = req(3440, "POST", "/mcp", {"Authorization": "Bearer s3cret", "Origin": "null"}, INIT, host=NB)
                show("LAN IP + Bearer s3cret + Origin null (fresh initialize)", r, 140); total_acao += acao_count(r)
            r = req(3440, "POST", "/mcp", {"X-API-Key": "s3cret"}, INIT, host=NB)
            show("LAN IP initialize, X-API-Key s3cret (no Bearer)", r, 160); total_acao += acao_count(r)
            r = req(3440, "OPTIONS", "/mcp", {"Origin": "http://evil.example", "Access-Control-Request-Method": "POST"}, host=NB)
            show("LAN IP OPTIONS /mcp Origin http://evil.example", r, 140); total_acao += acao_count(r)
            r = req(3440, "GET", "/"); show("LAN IP GET /", r, 120)
            r = req(3440, "POST", "/other", {"Authorization": "Bearer s3cret"}, INIT, host=NB)
            show("LAN IP POST /other + Bearer s3cret", r, 140)
        r = req(3440, "POST", "/mcp", {"Authorization": "Bearer s3cret", "Mcp-Session-Id": "00000000-0000-0000-0000-000000000000"}, TOOLS)
        show("Bearer s3cret + unknown mcp-session-id", r, 160)
    finally:
        stop(p, 3440)

    # ---------------- D. explicit open opt-in ----------------
    pts.append(3441)
    out("\n=== D. --http --host 0.0.0.0 --port 3441 --allow-unauthenticated-non-loopback ===")
    p, log = launch(3441, ["--http", "--host", "0.0.0.0", "--port", "3441", "--allow-unauthenticated-non-loopback"])
    try:
        out("listen: " + listen_line(3441))
        for l in log_lines(log):
            out("log: " + l)
        if NB:
            r, sch = handshake(3441, host=NB)
            show("LAN IP initialize, no credentials", r, 260); total_acao += acao_count(r)
            r = req(3441, "POST", "/mcp", {"Origin": "http://evil.example"}, INIT, host=NB)
            show("LAN IP + Origin http://evil.example (no token, fresh initialize)", r, 140); total_acao += acao_count(r)
            r = req(3441, "POST", "/mcp", {"Host": "rebind.evil.example:3441"}, INIT, host=NB)
            show("LAN IP + Host rebind.evil.example:3441 (no token, fresh initialize)", r, 140); total_acao += acao_count(r)
            r = req(3441, "POST", "/mcp", {"Origin": "null"}, INIT, host=NB)
            show("LAN IP + Origin null (no token, fresh initialize)", r, 140); total_acao += acao_count(r)
    finally:
        stop(p, 3441)

    # ---------------- E. loopback + token ----------------
    pts.append(3442)
    out("\n=== E. --http --port 3442 --token s3cret (loopback) ===")
    p, log = launch(3442, ["--http", "--port", "3442", "--token", "s3cret"])
    try:
        out("listen: " + listen_line(3442))
        r = req(3442, "POST", "/mcp", None, INIT)
        show("loopback initialize, no token", r, 160); total_acao += acao_count(r)
        r, sch = handshake(3442, {"Authorization": "Bearer s3cret"})
        show("loopback initialize, Bearer s3cret", r, 200); total_acao += acao_count(r)
        if r[0] == 200:
            r = req(3442, "POST", "/mcp", {"Authorization": "Bearer s3cret", "Origin": "http://evil.example"}, INIT)
            show("loopback + Bearer s3cret + Origin http://evil.example (fresh initialize)", r, 140); total_acao += acao_count(r)
            r = req(3442, "POST", "/mcp", {"Authorization": "Bearer s3cret", "Host": "rebind.evil.example:3442"}, INIT)
            show("loopback + Bearer s3cret + Host rebind.evil.example:3442 (fresh initialize)", r, 140); total_acao += acao_count(r)
        r = req(3442, "GET", "/mcp")
        show("loopback GET /mcp no session, no token", r, 120)
    finally:
        stop(p, 3442)

    # ---------------- F. env-only wildcard + token ----------------
    pts.append(3443)
    out("\n=== F. env MCP_TRANSPORT=http MCP_HOST=0.0.0.0 MCP_PORT=3443 COMFYUI_MCP_HTTP_TOKEN=s3cret ===")
    p, log = launch(3443, [], {"MCP_TRANSPORT": "http", "MCP_HOST": "0.0.0.0", "MCP_PORT": "3443",
                               "COMFYUI_MCP_HTTP_TOKEN": "s3cret"})
    try:
        out("listen: " + listen_line(3443))
        for l in log_lines(log):
            out("log: " + l)
        if NB:
            r = req(3443, "POST", "/mcp", None, INIT, host=NB)
            show("LAN IP initialize, no token", r, 160); total_acao += acao_count(r)
            r, sch = handshake(3443, {"Authorization": "Bearer s3cret"}, host=NB)
            show("LAN IP initialize, Bearer s3cret", r, 200); total_acao += acao_count(r)
            if r[0] == 200:
                _, r = list_tools(3443, sch, host=NB); total_acao += acao_count(r)
    finally:
        stop(p, 3443)

    out("\ntotal Access-Control-* headers seen on responses: %d" % total_acao)
    s = subprocess.run(["ss", "-ltn"], capture_output=True, text=True).stdout.splitlines()
    out("residual listeners on %d-%d: %d" % (pts[0], pts[-1],
        sum(1 for l in s if any(re.search(r":%d\s" % pt, l) for pt in pts))))
    out("date: %s +08" % datetime.datetime.now().strftime("%Y-%m-%d %H:%M"))
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("wrote", OUT, len(lines), "lines")


if __name__ == "__main__":
    main()