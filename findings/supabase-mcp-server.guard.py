#!/usr/bin/env python3
"""Transport probe for @supabase/mcp-server-supabase 0.23.0 (npm, 179,937/wk; github.com/supabase/mcp).

Ledger row already lists @supabase/mcp-server-supabase as clean over stdio (28 tools, starts with
dummy --access-token + --project-ref; "stdio only — no listening port seen in 20 s"). 0.23.0 ships a
second lane that was never probed. dist/cli.js (7.2 KB minified):

  * --http: opt-in HTTP mode, default stdio. --port (default 3111), --bind-address (default
    127.0.0.1), --allowed-host (repeatable), --http-token, --access-token / SUPABASE_ACCESS_TOKEN.
    --http cannot be combined with --project-ref / --read-only (those go in the URL query:
    /mcp?project_ref=...&read_only=true).
  * Handler (createMcpHandler + toNodeHandler onto node:http createServer): host check first
    (hostHeaderValidationResponse; allowlist = localhost / 127.0.0.1 / [::1] + --allowed-host,
    hostname-only, port ignored), then Authorization: Bearer required on EVERY request (even
    loopback, even GET/OPTIONS) -> 401 {"error":"missing bearer token"}.
  * No --http-token: the incoming Bearer is treated as the caller's Supabase PAT and passed
    through (stateless). --http-token T + SUPABASE_ACCESS_TOKEN P: T is compared constant-time
    (sha256 digest) -> 401 {"error":"invalid bearer token"}; the server-side PAT P is then used.
  * Non-loopback --bind-address WITHOUT --http-token -> refuses to start
    ("A non-loopback --bind-address requires --http-token.").
  * No Origin validation (hostHeaderValidationResponse only), 0 Access-Control-* headers.
  * Legacy 2025-era protocol clients: handler is created with legacy:"stateless" in cli.js.

Probe layout (VM non-loopback IP 169.254.x.x; ports 3470-3475):
  A. 3470 loopback, --http only (no PAT, no token): auth gate, dummy-bearer pass-through initialize,
     tools/list, Host rebind 403, Origin not checked but 0 ACAO, path ignored (/foo = /mcp)
  B. 3471 0.0.0.0 + --http-token + SUPABASE_ACCESS_TOKEN, no --allowed-host: LAN Host -> 403
  C. 3472 0.0.0.0 + --http-token + --allowed-host <lan-ip> (hostname only): LAN Host -> 200 with token
  D. 3473 0.0.0.0 + --http-token + --allowed-host <lan-ip>:3473 (with port): LAN Host -> 403
  E. 3474 loopback + --http-token + PAT: 401 none / 401 wrong / 200 right; Host rebind 403
  F. startup refusals: non-loopback without token, --http-token without PAT, --http+--project-ref,
     --allowed-host without --http, --port without --http

Prereqs: npm install --prefix /tmp/sb197 @supabase/mcp-server-supabase@0.23.0
Run: python3 findings/supabase-mcp-server.guard.py   (writes findings/supabase-mcp-server.transport.txt)
"""
import datetime, http.client, json, os, re, socket, subprocess, time

BIN = os.environ.get("SUPABASE_MCP_BIN", "/tmp/sb197/node_modules/.bin/mcp-server-supabase")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "supabase-mcp-server.transport.txt")
PAT = "sbp_dummy_pat_for_probe"
TOKEN = "s3cret"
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


def strip_ansi(s):
    return re.sub(r"\x1b\[[0-9;]*m", "", s)


def launch(port, args, extra_env=None, wait=25):
    env = {"PATH": "/usr/local/bin:/usr/bin:/bin", "HOME": "/tmp"}
    env.update(extra_env or {})
    logpath = "/tmp/sb_probe_%d.log" % port
    log = open(logpath, "w")
    p = subprocess.Popen([BIN] + args, cwd="/tmp", env=env, stdout=log, stderr=subprocess.STDOUT,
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


def host_req(host, port, method, path, headers=None, body=None, timeout=8):
    conn = http.client.HTTPConnection(host, port, timeout=timeout)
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


def req(port, method, path, headers=None, body=None, timeout=8):
    return host_req("127.0.0.1", port, method, path, headers, body, timeout)


def brief(s, n=100):
    s = re.sub(r"\s+", " ", s or "").strip()
    return s[:n]


def show(label, res, extra=""):
    st, hd, body = res
    out("  %-62s %s  %s%s" % (label, st, brief(body), ("  " + extra) if extra else ""))


def sse_payload(data):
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


def acao(hdrs):
    return [k for k in hdrs if k.startswith("access-control-")]


def main():
    out("supabase-mcp-server (@supabase/mcp-server-supabase) 0.23.0 transport probe")
    out("date=%s  host=%s  non-loopback IP=%s  node=%s" % (
        datetime.datetime.now().isoformat(timespec="seconds"),
        socket.gethostname(), NB, subprocess.run(["node", "-v"], capture_output=True, text=True).stdout.strip()))
    out("bin=%s" % BIN)
    out("")

    # ------------------------------------------------------------------ A
    out("== A. loopback 3470: --http only (no PAT, no --http-token) — pass-through PAT mode")
    p, ok, txt, _ = launch(3470, ["--http", "--port", "3470"])
    out("  listening=%s" % ok)
    for ln in txt.splitlines()[:4]:
        out("  log: " + ln.strip()[:200])
    if ok:
        show("POST /mcp no auth", req(3470, "POST", "/mcp", HDRS, INIT))
        r = req(3470, "POST", "/mcp", dict(HDRS, Authorization="Bearer sbp_dummy"), INIT)
        show("POST /mcp Bearer sbp_dummy", r)
        hd = r[1]
        out("  init headers: content-type=%s mcp-session-id=%s x-powered-by=%s access-control=%s" % (
            hd.get("content-type"), hd.get("mcp-session-id"), hd.get("x-powered-by"), acao(hd)))
        j = sse_payload(r[2]) or {}
        out("  serverInfo=%s protocol=%s" % ((j.get("result") or {}).get("serverInfo"),
                                              (j.get("result") or {}).get("protocolVersion")))
        auth = dict(HDRS, Authorization="Bearer sbp_dummy")
        r = req(3470, "POST", "/mcp", auth, TOOLS)
        j = sse_payload(r[2]) or {}
        tools = ((j.get("result") or {}).get("tools")) or []
        names = [t["name"] for t in tools]
        empty_desc = sum(1 for t in tools if not (t.get("description") or "").strip())
        out("  tools/list -> %s  tools=%d  empty_desc=%d" % (r[0], len(tools), empty_desc))
        out("  tools: " + ", ".join(names))
        show("POST /mcp Host evil.example:3470 (no auth)", req(3470, "POST", "/mcp", dict(HDRS, Host="evil.example:3470"), INIT))
        show("POST /mcp Host evil.example:3470 + Bearer", req(3470, "POST", "/mcp", dict(auth, Host="evil.example:3470"), INIT))
        show("POST /mcp Host localhost:3470 + Bearer", req(3470, "POST", "/mcp", dict(auth, Host="localhost:3470"), INIT))
        r = req(3470, "POST", "/mcp", dict(auth, Origin="http://evil.example"), INIT)
        show("POST /mcp Origin http://evil.example + Bearer", r, "acao=%s" % acao(r[1]))
        r = req(3470, "POST", "/mcp", dict(auth, Origin="null"), INIT)
        show("POST /mcp Origin null + Bearer", r, "acao=%s" % acao(r[1]))
        show("OPTIONS /mcp Origin evil (preflight)", req(3470, "OPTIONS", "/mcp", {
            "Origin": "http://evil.example", "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "authorization, content-type"}))
        show("GET / no auth", req(3470, "GET", "/"))
        show("GET / Bearer (no Accept)", req(3470, "GET", "/", {"Authorization": "Bearer sbp_dummy"}))
        show("GET /mcp Bearer + Accept text/event-stream", req(3470, "GET", "/mcp", dict(auth)))
        show("DELETE /mcp Bearer", req(3470, "DELETE", "/mcp", dict(auth)))
        show("POST /foo Bearer (path ignored?)", req(3470, "POST", "/foo", auth, TOOLS))
        show("POST /mcp?project_ref=abc Bearer", req(3470, "POST", "/mcp?project_ref=abc", auth, TOOLS))
        show("POST /mcp?read_only=true Bearer", req(3470, "POST", "/mcp?read_only=true", auth, TOOLS))
        show("POST /mcp?read_only=bogus Bearer", req(3470, "POST", "/mcp?read_only=bogus", auth, TOOLS))
        show("POST /mcp tools/call unknown", req(3470, "POST", "/mcp", auth, UNKNOWN))
        r = req(3470, "POST", "/mcp", auth, json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}))
        show("POST /mcp notifications/initialized", r)
    stop(p)
    out("")

    # ------------------------------------------------------------------ B
    out("== B. 3471 0.0.0.0 + --http-token s3cret + SUPABASE_ACCESS_TOKEN (no --allowed-host)")
    envp = {"SUPABASE_ACCESS_TOKEN": PAT}
    p, ok, txt, _ = launch(3471, ["--http", "--port", "3471", "--bind-address", "0.0.0.0", "--http-token", TOKEN], envp)
    out("  listening=%s" % ok)
    for ln in txt.splitlines()[:4]:
        out("  log: " + ln.strip()[:200])
    if ok:
        A = dict(HDRS, Authorization="Bearer " + TOKEN)
        show("LAN POST /mcp no auth (Host %s:3471)" % NB, host_req(NB, 3471, "POST", "/mcp", HDRS, INIT))
        show("LAN POST /mcp Bearer s3cret (Host %s:3471)" % NB, host_req(NB, 3471, "POST", "/mcp", A, INIT))
        show("LAN POST /mcp Bearer s3cret + Host 127.0.0.1:3471", host_req(NB, 3471, "POST", "/mcp", dict(A, Host="127.0.0.1:3471"), INIT))
        show("loopback POST /mcp Bearer s3cret", req(3471, "POST", "/mcp", A, INIT))
        show("loopback POST /mcp wrong Bearer", req(3471, "POST", "/mcp", dict(HDRS, Authorization="Bearer nope"), INIT))
        show("loopback POST /mcp no auth", req(3471, "POST", "/mcp", HDRS, INIT))
    stop(p)
    out("")

    # ------------------------------------------------------------------ C
    out("== C. 3472 0.0.0.0 + --http-token s3cret + --allowed-host %s (hostname only)" % NB)
    p, ok, txt, _ = launch(3472, ["--http", "--port", "3472", "--bind-address", "0.0.0.0", "--http-token", TOKEN,
                                  "--allowed-host", NB], envp)
    out("  listening=%s" % ok)
    for ln in txt.splitlines()[:4]:
        out("  log: " + ln.strip()[:200])
    if ok:
        A = dict(HDRS, Authorization="Bearer " + TOKEN)
        show("LAN POST /mcp Bearer s3cret (Host %s:3472)" % NB, host_req(NB, 3472, "POST", "/mcp", A, INIT))
        show("LAN POST /mcp no auth", host_req(NB, 3472, "POST", "/mcp", HDRS, INIT))
        show("LAN POST /mcp wrong Bearer", host_req(NB, 3472, "POST", "/mcp", dict(HDRS, Authorization="Bearer nope"), INIT))
        r = host_req(NB, 3472, "POST", "/mcp", dict(A, Origin="http://evil.example"), INIT)
        show("LAN POST /mcp Origin evil + Bearer", r, "acao=%s" % acao(r[1]))
        show("LAN POST /mcp Host evil.example:3472 + Bearer", host_req(NB, 3472, "POST", "/mcp", dict(A, Host="evil.example:3472"), INIT))
        r = host_req(NB, 3472, "POST", "/mcp", A, TOOLS)
        j = sse_payload(r[2]) or {}
        out("  LAN tools/list -> %s  tools=%d" % (r[0], len(((j.get("result") or {}).get("tools")) or [])))
    stop(p)
    out("")

    # ------------------------------------------------------------------ D
    out("== D. 3473 0.0.0.0 + --http-token s3cret + --allowed-host %s:3473 (with port — hostname compare)" % NB)
    p, ok, txt, _ = launch(3473, ["--http", "--port", "3473", "--bind-address", "0.0.0.0", "--http-token", TOKEN,
                                  "--allowed-host", "%s:3473" % NB], envp)
    out("  listening=%s" % ok)
    for ln in txt.splitlines()[:4]:
        out("  log: " + ln.strip()[:200])
    if ok:
        A = dict(HDRS, Authorization="Bearer " + TOKEN)
        show("LAN POST /mcp Bearer s3cret (Host %s:3473)" % NB, host_req(NB, 3473, "POST", "/mcp", A, INIT))
    stop(p)
    out("")

    # ------------------------------------------------------------------ E
    out("== E. loopback 3474 + --http-token s3cret + SUPABASE_ACCESS_TOKEN")
    p, ok, txt, _ = launch(3474, ["--http", "--port", "3474", "--http-token", TOKEN], envp)
    out("  listening=%s" % ok)
    for ln in txt.splitlines()[:4]:
        out("  log: " + ln.strip()[:200])
    if ok:
        A = dict(HDRS, Authorization="Bearer " + TOKEN)
        show("POST /mcp no auth", req(3474, "POST", "/mcp", HDRS, INIT))
        show("POST /mcp wrong Bearer", req(3474, "POST", "/mcp", dict(HDRS, Authorization="Bearer nope"), INIT))
        r = req(3474, "POST", "/mcp", A, INIT)
        show("POST /mcp Bearer s3cret", r)
        j = sse_payload(r[2]) or {}
        out("  serverInfo=%s" % ((j.get("result") or {}).get("serverInfo"),))
        show("POST /mcp Bearer s3cret + Host rebind.evil:3474", req(3474, "POST", "/mcp", dict(A, Host="rebind.evil:3474"), INIT))
        show("POST /mcp Bearer PAT directly (not the token)", req(3474, "POST", "/mcp", dict(HDRS, Authorization="Bearer " + PAT), INIT))
    stop(p)
    out("")

    # ------------------------------------------------------------------ F
    out("== F. startup refusals (flag combinations)")
    cases = [
        ("--http --bind-address 0.0.0.0 (no --http-token)", ["--http", "--port", "3475", "--bind-address", "0.0.0.0"], {}),
        ("--http --http-token tk (no PAT env)", ["--http", "--port", "3475", "--http-token", "tk"], {}),
        ("--http --project-ref abc", ["--http", "--port", "3475", "--project-ref", "abc"], envp),
        ("--http --read-only", ["--http", "--port", "3475", "--read-only"], envp),
        ("--allowed-host x without --http", ["--port", "3475", "--allowed-host", "x"], envp),
        ("--bind-address 127.0.0.1 without --http", ["--bind-address", "127.0.0.1"], envp),
        ("--port 3475 without --http (falls to stdio path)", ["--port", "3475"], {}),
        ("--http-token empty string", ["--http", "--port", "3475", "--http-token", ""], envp),
        ("--http --bind-address 127.0.0.2 --http-token tk (non-loopback literal)", ["--http", "--port", "3475", "--bind-address", "127.0.0.2", "--http-token", "tk"], envp),
    ]
    for label, a, e in cases:
        env = {"PATH": "/usr/local/bin:/usr/bin:/bin", "HOME": "/tmp"}
        env.update(e)
        try:
            r = subprocess.run([BIN] + a, cwd="/tmp", env=env, capture_output=True, text=True, timeout=6)
            msg = brief((r.stdout or "") + " " + (r.stderr or ""), 140)
            out("  %-56s rc=%s  %s" % (label, r.returncode, msg))
        except subprocess.TimeoutExpired as ex:
            got = ((ex.stdout or b"") if isinstance(ex.stdout, bytes) else (ex.stdout or "").encode())
            msg = brief(got.decode("utf8", "replace"), 140)
            out("  %-56s TIMEOUT(6s, still running)  %s" % (label, msg))
    out("")

    open(OUT, "w").write("\n".join(lines) + "\n")
    print("\nwrote %s (%d lines)" % (OUT, len(lines)))


if __name__ == "__main__":
    main()