#!/usr/bin/env python3
"""Transport probe for @zereight/mcp-gitlab 3.5.3 (npm package of zereight/gitlab-mcp; 271,298/wk).

Ledger row already lists @zereight/mcp-gitlab as clean over stdio (40 tools at 3.4.2, bare `npx` times
out, handshake with dummy GITLAB_PERSONAL_ACCESS_TOKEN + GITLAB_API_URL). It was never transport-probed
(an older ledger note said "stdio only"). 3.5.3 ships two remote lanes:

  * Streamable HTTP: STREAMABLE_HTTP=true (or --streamable-http) — opt-in, default stdio.
      HOST default 127.0.0.1, PORT default 3002, MCP_ALLOWED_HOSTS / MCP_ALLOWED_ORIGINS,
      MCP_SERVER_URL, STREAMABLE_HTTP_AUTH_TOKEN (static Bearer), REMOTE_AUTHORIZATION=true
      (per-request Private-Token / JOB-TOKEN / Authorization, no server-side credential),
      GITLAB_MCP_OAUTH=true (OAuth proxy, needs MCP_SERVER_URL + GITLAB_OAUTH_APP_ID).
  * Legacy SSE: SSE=true — deprecated (WARN), requires SSE_AUTH_TOKEN or an explicit
      SSE_DANGEROUSLY_ALLOW_UNAUTHENTICATED_REMOTE=true; its own Host/Origin guard (sse-transport.js).

Source-read guard model (dist/build files in the npm tarball):
  * config-validate.js: STREAMABLE_HTTP=true with a server-side PAT requires REMOTE_AUTHORIZATION,
    GITLAB_MCP_OAUTH or STREAMABLE_HTTP_AUTH_TOKEN (else exit 1); SSE requires SSE_AUTH_TOKEN (exit 1);
    no credential source at all -> exit 1.
  * index.js getMcpDnsRebindingProtection(): allowedHosts = HOST:PORT (bind host) + MCP_SERVER_URL +
    MCP_ALLOWED_HOSTS; allowedOrigins = http://HOST:PORT + MCP_SERVER_URL + MCP_ALLOWED_ORIGINS.
    requireMcpHostAndOrigin (mounted ONLY on "/mcp"): Host must be a loopback host or in allowedHosts
    -> 403 "Host header is not allowed"; an Origin header must be a loopback origin or in
    allowedOrigins -> 403 "Origin header is not allowed".
  * streamable-http-transport.js: rate limit 60/min/IP (RateLimit-* headers); POST/GET/DELETE /mcp;
    static Bearer auth (constant-time) -> 401 "Streamable HTTP authentication required"; unknown
    session -> 404 "Session not found"; /health, /metrics.json, /metrics are registered WITHOUT any
    middleware (outside /mcp); /downloads/:type needs a Private-Token/JOB-TOKEN/Authorization header
    or an encrypted _token (401 otherwise). No Access-Control-* header anywhere.
  * REMOTE_AUTHORIZATION: no server PAT; first POST /mcp needs one of Private-Token / JOB-TOKEN /
    Authorization -> validated against GitLab API -> 401 if rejected; with
    GITLAB_ALLOW_UNAUTHENTICATED_TOOL_DISCOVERY=true a bare initialize + tools/list succeed (200)
    while tools/call still needs the header (401).

Probe layout (VM non-loopback IP 169.254.x.x; ports 3455-3461):
  A. 3455 loopback, PAT + STREAMABLE_HTTP_AUTH_TOKEN=s3cret: auth gate, 40 tools, Host/Origin guard, aux routes
  B. 3456 HOST=0.0.0.0, PAT + token, no MCP_ALLOWED_HOSTS: LAN Host -> 403 on /mcp, loopback Host -> 200;
     /health /metrics.json /metrics -> 200 with no auth over LAN
  C. 3457 HOST=0.0.0.0 + MCP_ALLOWED_HOSTS=<lan>:3457 + MCP_ALLOWED_ORIGINS=https://ok.example
  D. 3458 HOST=0.0.0.0 REMOTE_AUTHORIZATION=true (README "Remote Authorization Setup" docker example,
     no MCP_ALLOWED_HOSTS): LAN client with a PAT -> 403 Host header is not allowed
  E. 3459 loopback REMOTE_AUTHORIZATION=true: no header 401, bogus Private-Token 401 Invalid, Origin/Host 403
  F. 3460 loopback REMOTE_AUTHORIZATION=true + GITLAB_ALLOW_UNAUTHENTICATED_TOOL_DISCOVERY=true
  G. 3461 loopback SSE=true + SSE_AUTH_TOKEN=s3cret
  H. validation refusals (no STREAMABLE_HTTP_AUTH_TOKEN, no credential at all, SSE without token)

Prereqs: npm install --prefix /tmp/gl196 @zereight/mcp-gitlab@3.5.3
Run: python3 findings/mcp-gitlab.guard.py   (writes findings/mcp-gitlab.transport.txt)
"""
import datetime, http.client, json, os, re, shutil, socket, subprocess, time

BIN = os.environ.get("GITLAB_MCP_BIN", "/tmp/gl196/node_modules/.bin/mcp-gitlab")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "mcp-gitlab.transport.txt")
PAT = "glpat-dummy-dummy-dummy"
TOKEN = "s3cret"
GL_URL = "https://gitlab.example.invalid"
INIT = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
    "protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "probe", "version": "0"}}})
TOOLS = json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}})
UNKNOWN = json.dumps({"jsonrpc": "2.0", "id": 3, "method": "tools/call",
                      "params": {"name": "nope_nope", "arguments": {}}})
GETPROJ = json.dumps({"jsonrpc": "2.0", "id": 4, "method": "tools/call",
                      "params": {"name": "get_project", "arguments": {}}})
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


def strip_ansi(s):
    return re.sub(r"\x1b\[[0-9;]*m", "", s)


def launch(port, extra_env, wait=30):
    home = "/tmp/glprobe_home_%d" % port
    shutil.rmtree(home, ignore_errors=True)
    os.makedirs(home, exist_ok=True)
    env = {"PATH": "/usr/local/bin:/usr/bin:/bin", "HOME": home, "PORT": str(port),
           "GITLAB_API_URL": GL_URL}
    env.update(extra_env)
    logpath = "/tmp/gl_probe_%d.log" % port
    log = open(logpath, "w")
    p = subprocess.Popen([BIN], cwd="/tmp", env=env, stdout=log, stderr=subprocess.STDOUT,
                         start_new_session=True)
    listening = False
    for _ in range(wait * 4):
        time.sleep(0.25)
        if p.poll() is not None:
            break
        s = subprocess.run(["ss", "-ltn"], capture_output=True, text=True).stdout
        if re.search(r":%d\s" % port, s):
            listening = True
            break
    log.flush()
    try:
        txt = strip_ansi(open(logpath, errors="replace").read())
    except Exception:
        txt = ""
    return p, listening, txt, logpath


def stop(p):
    try:
        p.terminate()
        p.wait(timeout=5)
    except Exception:
        try:
            p.kill()
        except Exception:
            pass


def req(port, method, path, headers=None, body=None, timeout=6):
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=timeout)
    h = dict(headers or {})
    try:
        conn.request(method, path, body=body, headers=h)
        r = conn.getresponse()
        data = r.read().decode("utf-8", "replace")
        hdrs = {k.lower(): v for k, v in r.getheaders()}
        return r.status, hdrs, data
    except Exception as e:
        return None, {}, "ERR %s" % e
    finally:
        try:
            conn.close()
        except Exception:
            pass


def host_req(host, port, method, path, headers=None, body=None, timeout=6):
    conn = http.client.HTTPConnection(host, port, timeout=6)
    try:
        conn.request(method, path, body=body, headers=dict(headers or {}))
        r = conn.getresponse()
        data = r.read().decode("utf-8", "replace")
        hdrs = {k.lower(): v for k, v in r.getheaders()}
        return r.status, hdrs, data
    except Exception as e:
        return None, {}, "ERR %s" % e
    finally:
        try:
            conn.close()
        except Exception:
            pass


def brief(s, n=90):
    s = re.sub(r"\s+", " ", s or "").strip()
    return s[:n]


def show(label, res, extra=""):
    st, hd, body = res
    out("  %-58s %s  %s%s" % (label, st, brief(body), ("  " + extra) if extra else ""))


def sse_payload(data):
    # streamable HTTP responses come as SSE "event: message\ndata: {...}" or plain JSON
    parts = []
    for line in data.splitlines():
        if line.startswith("data: "):
            parts.append(line[6:])
    raw = "\n".join(parts) if parts else data
    try:
        return json.loads(raw)
    except Exception:
        try:
            return json.loads(raw.splitlines()[0])
        except Exception:
            return None


def main():
    out("mcp-gitlab (@zereight/mcp-gitlab) 3.5.3 transport probe")
    out("date=%s  host=%s  non-loopback IP=%s  node=%s" % (
        datetime.datetime.now().isoformat(timespec="seconds"),
        socket.gethostname(), NB, subprocess.run(["node", "-v"], capture_output=True, text=True).stdout.strip()))
    out("bin=%s" % BIN)
    out("")

    # ------------------------------------------------------------------ A
    out("== A. loopback 3455: STREAMABLE_HTTP=true HOST=127.0.0.1 PORT=3455 PAT + STREAMABLE_HTTP_AUTH_TOKEN=s3cret")
    p, ok, txt, _ = launch(3455, {"HOST": "127.0.0.1", "STREAMABLE_HTTP": "true",
                                  "GITLAB_PERSONAL_ACCESS_TOKEN": PAT,
                                  "STREAMABLE_HTTP_AUTH_TOKEN": TOKEN})
    out("  listening=%s" % ok)
    for ln in [l for l in txt.splitlines() if re.search(r"Endpoint|validation|transport|WARN", l)][:6]:
        out("  log: " + ln.strip()[:200])
    if ok:
        show("POST /mcp no auth", req(3455, "POST", "/mcp", HDRS, INIT))
        show("POST /mcp wrong Bearer", req(3455, "POST", "/mcp", dict(HDRS, Authorization="Bearer nope"), INIT))
        show("POST /mcp Bearer s3cret", req(3455, "POST", "/mcp", dict(HDRS, Authorization="Bearer " + TOKEN), INIT))
        st, hd, body = req(3455, "POST", "/mcp", dict(HDRS, Authorization="Bearer " + TOKEN), INIT)
        sid = hd.get("mcp-session-id", "")
        out("  initialize headers: content-type=%s mcp-session-id=%s rate-limit=%s x-powered-by=%s" % (
            hd.get("content-type"), sid, hd.get("ratelimit-limit"), hd.get("x-powered-by")))
        j = sse_payload(body) or {}
        si = (j.get("result") or {}).get("serverInfo") or {}
        out("  serverInfo=%s protocol=%s" % (si, (j.get("result") or {}).get("protocolVersion")))
        auth = dict(HDRS, Authorization="Bearer " + TOKEN)
        if sid:
            st, hd, body = req(3455, "POST", "/mcp", dict(auth, **{"Mcp-Session-Id": sid}), TOOLS)
            j = sse_payload(body) or {}
            tools = ((j.get("result") or {}).get("tools")) or []
            names = [t["name"] for t in tools]
            empty_desc = sum(1 for t in tools if not (t.get("description") or "").strip())
            out("  tools/list -> %s  tools=%d  empty_desc=%d" % (st, len(tools), empty_desc))
            out("  tools: " + ", ".join(names))
            st, hd, body = req(3455, "POST", "/mcp", dict(auth, **{"Mcp-Session-Id": sid}), UNKNOWN)
            out("  tools/call unknown -> %s  %s" % (st, brief(body, 160)))
        show("POST /mcp Host rebind.evil.example:3455", req(3455, "POST", "/mcp", dict(auth, Host="rebind.evil.example:3455"), INIT))
        show("POST /mcp Host 127.0.0.1:3455", req(3455, "POST", "/mcp", dict(auth, Host="127.0.0.1:3455"), INIT))
        show("POST /mcp Origin http://evil.example", req(3455, "POST", "/mcp", dict(auth, Origin="http://evil.example"), INIT))
        show("POST /mcp Origin null", req(3455, "POST", "/mcp", dict(auth, Origin="null"), INIT))
        show("POST /mcp Origin http://localhost:3455", req(3455, "POST", "/mcp", dict(auth, Origin="http://localhost:3455"), INIT))
        show("POST /mcp Origin http://localhost:1234", req(3455, "POST", "/mcp", dict(auth, Origin="http://localhost:1234"), INIT))
        show("OPTIONS /mcp Origin http://evil.example", req(3455, "OPTIONS", "/mcp", {"Origin": "http://evil.example", "Access-Control-Request-Method": "POST"}))
        show("GET /mcp no auth", req(3455, "GET", "/mcp"))
        show("GET /mcp Bearer s3cret (no session)", req(3455, "GET", "/mcp", {"Authorization": "Bearer " + TOKEN}))
        show("GET /", req(3455, "GET", "/"))
        show("POST /mcp unknown session", req(3455, "POST", "/mcp", dict(auth, **{"Mcp-Session-Id": "00000000-0000-0000-0000-000000000000"}), INIT))
        show("DELETE /mcp unknown session", req(3455, "DELETE", "/mcp", dict(auth, **{"Mcp-Session-Id": "00000000-0000-0000-0000-000000000000"})))
        show("GET /downloads/foo no auth", req(3455, "GET", "/downloads/foo"))
        show("GET /downloads/foo?_token=abc", req(3455, "GET", "/downloads/foo?_token=abc"))
        show("GET /health no auth", req(3455, "GET", "/health"))
        show("GET /health Host rebind", req(3455, "GET", "/health", {"Host": "rebind.evil.example:3455"}))
        st, hd, body = req(3455, "GET", "/metrics.json")
        out("  GET /metrics.json no auth -> %s  %s" % (st, brief(body, 300)))
        st, hd, body = req(3455, "GET", "/metrics", {})
        out("  GET /metrics no auth -> %s  %s" % (st, brief(body, 120)))
        show("GET /metrics Host rebind", req(3455, "GET", "/metrics", {"Host": "rebind.evil.example:3455"}))
        # ACAO scan
        acao = 0
        for (m, path, hh, bb) in [("POST", "/mcp", dict(auth, Origin="http://localhost:3455"), INIT),
                                  ("POST", "/mcp", dict(auth, Origin="http://evil.example"), INIT),
                                  ("OPTIONS", "/mcp", {"Origin": "http://evil.example", "Access-Control-Request-Method": "POST"}, None),
                                  ("GET", "/health", {"Origin": "http://evil.example"}, None),
                                  ("GET", "/metrics.json", {"Origin": "http://evil.example"}, None)]:
            st, hd, body = req(3455, m, path, hh, bb)
            if any(k.startswith("access-control") for k in hd):
                acao += 1
        out("  Access-Control-* headers across 5 responses: %d" % acao)
    else:
        out("  !! did not start:\n" + txt[-800:])
    stop(p)
    out("")

    # ------------------------------------------------------------------ B
    out("== B. HOST=0.0.0.0 3456: PAT + token, no MCP_ALLOWED_HOSTS")
    p, ok, txt, _ = launch(3456, {"HOST": "0.0.0.0", "STREAMABLE_HTTP": "true",
                                  "GITLAB_PERSONAL_ACCESS_TOKEN": PAT,
                                  "STREAMABLE_HTTP_AUTH_TOKEN": TOKEN})
    ls = subprocess.run(["ss", "-ltn"], capture_output=True, text=True).stdout
    out("  listening=%s  bind=%s" % (ok, [l.split()[3] for l in ls.splitlines() if ":3456 " in l]))
    for ln in [l for l in txt.splitlines() if re.search(r"Endpoint|WARN|ERROR", l)][:4]:
        out("  log: " + ln.strip()[:200])
    if ok:
        auth = dict(HDRS, Authorization="Bearer " + TOKEN)
        st, hd, body = host_req(NB, 3456, "POST", "/mcp", dict(auth, Host="%s:3456" % NB), INIT)
        out("  LAN %s:3456 POST /mcp Host=<lan> Bearer -> %s  %s" % (NB, st, brief(body, 130)))
        st, hd, body = host_req(NB, 3456, "POST", "/mcp", dict(HDRS, Host="%s:3456" % NB), INIT)
        out("  LAN POST /mcp Host=<lan> no auth -> %s  %s" % (st, brief(body, 130)))
        show("loopback Host 127.0.0.1:3456 with Bearer", req(3456, "POST", "/mcp", dict(auth, Host="127.0.0.1:3456"), INIT))
        st, hd, body = host_req(NB, 3456, "GET", "/health", {"Host": "%s:3456" % NB})
        out("  LAN GET /health no auth -> %s  %s" % (st, brief(body, 160)))
        st, hd, body = host_req(NB, 3456, "GET", "/metrics.json", {"Host": "%s:3456" % NB})
        out("  LAN GET /metrics.json no auth -> %s  %s" % (st, brief(body, 160)))
        st, hd, body = host_req(NB, 3456, "GET", "/metrics", {"Host": "%s:3456" % NB})
        out("  LAN GET /metrics no auth -> %s  %s" % (st, brief(body, 120)))
    else:
        out("  !! did not start:\n" + txt[-800:])
    stop(p)
    out("")

    # ------------------------------------------------------------------ C
    out("== C. HOST=0.0.0.0 3457: PAT + token + MCP_ALLOWED_HOSTS=%s:3457 + MCP_ALLOWED_ORIGINS=https://ok.example" % NB)
    p, ok, txt, _ = launch(3457, {"HOST": "0.0.0.0", "STREAMABLE_HTTP": "true",
                                  "GITLAB_PERSONAL_ACCESS_TOKEN": PAT,
                                  "STREAMABLE_HTTP_AUTH_TOKEN": TOKEN,
                                  "MCP_ALLOWED_HOSTS": "%s:3457" % NB,
                                  "MCP_ALLOWED_ORIGINS": "https://ok.example"})
    out("  listening=%s" % ok)
    if ok:
        auth = dict(HDRS, Authorization="Bearer " + TOKEN)
        st, hd, body = host_req(NB, 3457, "POST", "/mcp", dict(HDRS, Host="%s:3457" % NB), INIT)
        out("  LAN Host allowed, no auth -> %s  %s" % (st, brief(body, 120)))
        st, hd, body = host_req(NB, 3457, "POST", "/mcp", dict(auth, Host="%s:3457" % NB), INIT)
        out("  LAN Host allowed, Bearer -> %s  %s" % (st, brief(body, 110)))
        st, hd, body = host_req(NB, 3457, "POST", "/mcp", dict(auth, Host="%s:3457" % NB, Origin="https://ok.example"), INIT)
        out("  LAN Host allowed, Bearer + Origin https://ok.example -> %s  %s  ACAO=%s" % (
            st, brief(body, 80), hd.get("access-control-allow-origin")))
        st, hd, body = host_req(NB, 3457, "POST", "/mcp", dict(auth, Host="%s:3457" % NB, Origin="https://evil.example"), INIT)
        out("  LAN Host allowed, Bearer + Origin https://evil.example -> %s  %s" % (st, brief(body, 130)))
    else:
        out("  !! did not start:\n" + txt[-800:])
    stop(p)
    out("")

    # ------------------------------------------------------------------ D
    out("== D. HOST=0.0.0.0 3458: STREAMABLE_HTTP=true REMOTE_AUTHORIZATION=true (README 'Remote Authorization Setup' docker example; no MCP_ALLOWED_HOSTS)")
    p, ok, txt, _ = launch(3458, {"HOST": "0.0.0.0", "STREAMABLE_HTTP": "true", "REMOTE_AUTHORIZATION": "true"})
    out("  listening=%s" % ok)
    for ln in [l for l in txt.splitlines() if re.search(r"Endpoint|WARN|ERROR|Remote", l)][:5]:
        out("  log: " + ln.strip()[:200])
    if ok:
        pat_h = dict(HDRS, Authorization="Bearer " + PAT)
        st, hd, body = host_req(NB, 3458, "POST", "/mcp", dict(pat_h, Host="%s:3458" % NB), INIT)
        out("  LAN %s:3458 POST /mcp Host=<lan> Bearer <pat> -> %s  %s" % (NB, st, brief(body, 130)))
        show("loopback Host localhost:3458 + Bearer <pat>", req(3458, "POST", "/mcp", dict(pat_h, Host="localhost:3458"), INIT))
        show("loopback Host 127.0.0.1:3458, no header", req(3458, "POST", "/mcp", dict(HDRS, Host="127.0.0.1:3458"), INIT))
    else:
        out("  !! did not start:\n" + txt[-800:])
    stop(p)
    out("")

    # ------------------------------------------------------------------ E
    out("== E. loopback 3459: STREAMABLE_HTTP=true REMOTE_AUTHORIZATION=true (no server-side PAT; GITLAB_API_URL=%s)" % GL_URL)
    p, ok, txt, _ = launch(3459, {"HOST": "127.0.0.1", "STREAMABLE_HTTP": "true", "REMOTE_AUTHORIZATION": "true"})
    out("  listening=%s" % ok)
    for ln in [l for l in txt.splitlines() if re.search(r"Endpoint|WARN|ERROR|Remote", l)][:5]:
        out("  log: " + ln.strip()[:200])
    if ok:
        show("POST /mcp no header", req(3459, "POST", "/mcp", dict(HDRS, Host="127.0.0.1:3459"), INIT))
        show("POST /mcp bogus Private-Token", req(3459, "POST", "/mcp", dict(HDRS, Host="127.0.0.1:3459", **{"Private-Token": PAT}), INIT))
        show("POST /mcp Origin http://evil.example (no auth)", req(3459, "POST", "/mcp", dict(HDRS, Host="127.0.0.1:3459", Origin="http://evil.example"), INIT))
        show("POST /mcp Host rebind.evil.example:3459", req(3459, "POST", "/mcp", dict(HDRS, Host="rebind.evil.example:3459", **{"Private-Token": PAT}), INIT))
        show("GET /health no auth", req(3459, "GET", "/health"))
    else:
        out("  !! did not start:\n" + txt[-800:])
    stop(p)
    out("")

    # ------------------------------------------------------------------ F
    out("== F. loopback 3460: REMOTE_AUTHORIZATION=true + GITLAB_ALLOW_UNAUTHENTICATED_TOOL_DISCOVERY=true")
    p, ok, txt, _ = launch(3460, {"HOST": "127.0.0.1", "STREAMABLE_HTTP": "true", "REMOTE_AUTHORIZATION": "true",
                                  "GITLAB_ALLOW_UNAUTHENTICATED_TOOL_DISCOVERY": "true"})
    out("  listening=%s" % ok)
    if ok:
        st, hd, body = req(3460, "POST", "/mcp", dict(HDRS, Host="127.0.0.1:3460"), INIT)
        sid = hd.get("mcp-session-id", "")
        j = sse_payload(body) or {}
        out("  initialize no auth -> %s  serverInfo=%s  session=%s" % (
            st, (j.get("result") or {}).get("serverInfo"), bool(sid)))
        if sid:
            st, hd, body = req(3460, "POST", "/mcp", dict(HDRS, Host="127.0.0.1:3460", **{"Mcp-Session-Id": sid}), TOOLS)
            j = sse_payload(body) or {}
            out("  tools/list with session, no auth -> %s  tools=%d" % (st, len(((j.get("result") or {}).get("tools")) or [])))
            st, hd, body = req(3460, "POST", "/mcp", dict(HDRS, Host="127.0.0.1:3460", **{"Mcp-Session-Id": sid}), GETPROJ)
            out("  tools/call get_project with session, no auth -> %s  %s" % (st, brief(body, 150)))
    else:
        out("  !! did not start:\n" + txt[-800:])
    stop(p)
    out("")

    # ------------------------------------------------------------------ G
    out("== G. loopback 3461: SSE=true SSE_AUTH_TOKEN=s3cret (legacy SSE, deprecated)")
    p, ok, txt, _ = launch(3461, {"HOST": "127.0.0.1", "SSE": "true", "SSE_AUTH_TOKEN": TOKEN,
                                  "GITLAB_PERSONAL_ACCESS_TOKEN": PAT})
    out("  listening=%s" % ok)
    for ln in [l for l in txt.splitlines() if re.search(r"Endpoint|WARN|deprecat", l)][:4]:
        out("  log: " + ln.strip()[:220])
    if ok:
        show("GET /sse no auth", req(3461, "GET", "/sse", {"Host": "127.0.0.1:3461"}, timeout=4))
        show("GET /sse Bearer s3cret", req(3461, "GET", "/sse", {"Host": "127.0.0.1:3461", "Authorization": "Bearer " + TOKEN}, timeout=3))
        show("GET /sse Bearer + Origin evil", req(3461, "GET", "/sse", {"Host": "127.0.0.1:3461", "Authorization": "Bearer " + TOKEN, "Origin": "http://evil.example"}, timeout=4))
        show("GET /sse Bearer + Host rebind", req(3461, "GET", "/sse", {"Host": "rebind.evil.example:3461", "Authorization": "Bearer " + TOKEN}, timeout=4))
        show("GET /health no auth", req(3461, "GET", "/health"))
    else:
        out("  !! did not start:\n" + txt[-800:])
    stop(p)
    out("")

    # ------------------------------------------------------------------ H
    out("== H. startup validation (invalid configs must exit 1)")
    cases = [
        ("STREAMABLE_HTTP=true + PAT, no STREAMABLE_HTTP_AUTH_TOKEN", {"STREAMABLE_HTTP": "true", "GITLAB_PERSONAL_ACCESS_TOKEN": PAT}),
        ("STREAMABLE_HTTP=true, no credential at all", {"STREAMABLE_HTTP": "true"}),
        ("SSE=true + PAT, no SSE_AUTH_TOKEN", {"SSE": "true", "GITLAB_PERSONAL_ACCESS_TOKEN": PAT}),
    ]
    for name, env in cases:
        full = {"PATH": "/usr/local/bin:/usr/bin:/bin", "HOME": "/tmp/glprobe_home_val", "PORT": "3462",
                "GITLAB_API_URL": GL_URL}
        full.update(env)
        r = subprocess.run([BIN], cwd="/tmp", env=full, capture_output=True, text=True, timeout=25)
        msg = strip_ansi((r.stdout or "") + (r.stderr or ""))
        errs = [l.strip() for l in msg.splitlines() if re.search(r"must be set|requires|not set|ERROR", l)]
        out("  %-58s exit=%s  %s" % (name, r.returncode, " | ".join(errs[-3:])[:260]))
    out("")
    out("done. residual listeners on 3455-3462: %d" % len([l for l in subprocess.run(["ss", "-ltn"], capture_output=True, text=True).stdout.splitlines()
                                                          if re.search(r":(345[5-9]|346[0-2])\s", l)]))
    open(OUT, "w").write("\n".join(lines) + "\n")
    print("wrote", OUT, len(lines), "lines")


if __name__ == "__main__":
    main()