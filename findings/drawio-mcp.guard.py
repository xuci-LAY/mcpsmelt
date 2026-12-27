#!/usr/bin/env python3
"""Transport probe for @drawio/mcp 1.15.4 (npm, 78,082/wk on 2026-12-26; github.com/jgraph/drawio-mcp).

The ledger has @drawio/mcp as clean over stdio (9 tools, "stdio only"). The MCP transport is
still stdio only — but the package ships a second, opt-in listening surface that the ledger
note did not mention: a "live editor bridge" for the get_editor_selection tool.

  * DRAWIO_LIVE_EDITOR=on turns it on (off by default: nothing listens and the tool is not
    listed). The listener host is hard-coded "127.0.0.1"; the port comes from
    DRAWIO_LIVE_EDITOR_PORT (0 = any free port when unset or invalid).
  * GET / serves a page that embeds the draw.io editor (embed.diagrams.net, or DRAWIO_BASE_URL)
    with a CSP, frame-ancestors 'none' and X-Frame-Options DENY; GET /page.js serves its script.
  * The API paths (/events, /reply, /activity, /state, /ping) need ?token=<48 hex>, a fresh
    randomBytes(24) token per process start, compared timing-safe -> 403 otherwise. The token
    sits in the URL fragment of the link the server logs at startup (#token=...) and that the
    get_editor_selection tool result hands to the agent.
  * Every request (page and API) must carry Host: 127.0.0.1:<port> or localhost:<port> ->
    403 otherwise. The API additionally 403s an Origin other than http://127.0.0.1:<port> /
    http://localhost:<port> and any Sec-Fetch-Site other than same-origin.
  * No Access-Control-* header anywhere.

Probe layout (ports 3480-3482):
  A. live editor on, 127.0.0.1:3480: page, static script, CSP headers, Host / Origin /
     Sec-Fetch-Site gates, token gate, /ping, /events, /reply, unknown path, LAN reachability
  B. stdio with live editor on: tools/list (get_editor_selection present), tools/call result
  C. stdio default (off): no listening socket on the process, tool absent
  D. DRAWIO_LIVE_EDITOR_PORT unset -> random free loopback port
  E. unusable DRAWIO_BASE_URL (ftp://...): nothing listens, stdio still answers, tool says why

Prereqs: npm install --prefix /tmp/dm198 @drawio/mcp@1.15.4
Run: python3 findings/drawio-mcp.guard.py   (writes findings/drawio-mcp.transport.txt)
"""
import datetime, http.client, json, os, re, select, socket, subprocess, time

BIN = os.environ.get("DRAWIO_MCP_BIN", "/tmp/dm198/node_modules/.bin/drawio-mcp")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "drawio-mcp.transport.txt")
INIT = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
    "protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "probe", "version": "0"}}})
INITED = json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"})
TOOLS = json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}})
CALL = json.dumps({"jsonrpc": "2.0", "id": 3, "method": "tools/call",
                   "params": {"name": "get_editor_selection", "arguments": {}}})
URL_RE = re.compile(r"draw\.io live editor: (http://127\.0\.0\.1:(\d+)/#token=([0-9a-f]+))")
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


def launch(port, extra_env=None, wait=15):
    env = {"PATH": "/usr/local/bin:/usr/bin:/bin", "HOME": "/tmp"}
    env.update(extra_env or {})
    logpath = "/tmp/dm_probe_%d.log" % port
    logf = open(logpath, "w")
    p = subprocess.Popen([BIN], cwd="/tmp", env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                         stderr=logf, start_new_session=True)
    info = {"log": "", "url": None, "port": None, "token": None, "logpath": logpath}
    for _ in range(wait * 4):
        time.sleep(0.25)
        try:
            info["log"] = strip_ansi(open(logpath, errors="replace").read())
        except Exception:
            pass
        m = URL_RE.search(info["log"])
        if m:
            info.update(url=m.group(1), port=int(m.group(2)), token=m.group(3))
            break
        if p.poll() is not None:
            break
    return p, info


def stop(p):
    try:
        if p.stdin:
            p.stdin.close()
    except Exception:
        pass
    try:
        p.wait(timeout=4)
    except Exception:
        try:
            p.kill()
            p.wait(timeout=3)
        except Exception:
            pass


def req(port, method, path, host=None, headers=None, body=None, timeout=4):
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=timeout)
    h = dict(headers or {})
    if host is not None:
        h["Host"] = host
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


def brief(s, n=90):
    s = re.sub(r"\s+", " ", s or "").strip()
    return s[:n]


def show(label, res, extra=""):
    st, hd, body = res
    out("  %-66s %s  %s%s" % (label, st, brief(body), ("  " + extra) if extra else ""))


def acao(hdrs):
    return sorted(k for k in hdrs if k.startswith("access-control-"))


def listening_ports_of(pid):
    r = subprocess.run(["ss", "-ltnp"], capture_output=True, text=True).stdout
    ports = []
    for ln in r.splitlines():
        if ("pid=%d," % pid) in ln or ("pid=%d)" % pid) in ln or ln.rstrip().endswith("pid=%d" % pid):
            m = re.search(r"[\d.*\]]+:(\d+)\s", ln)
            if m:
                ports.append((m.group(0).strip().split(":")[0], m.group(1)))
    return ports


def rpc(p, msgs, timeout=4.0):
    for m in msgs:
        p.stdin.write((m + "\n").encode())
    p.stdin.flush()
    res = []
    deadline = time.time() + timeout
    buf = b""
    while time.time() < deadline:
        left = max(0.0, deadline - time.time())
        r, _, _ = select.select([p.stdout], [], [], min(left, 0.5))
        if not r:
            if res:
                break
            continue
        chunk = os.read(p.stdout.fileno(), 65536)
        if not chunk:
            break
        buf += chunk
        while b"\n" in buf:
            ln, buf = buf.split(b"\n", 1)
            if ln.strip():
                res.append(ln.decode("utf-8", "replace"))
        if any('"id":1' in x or '"id": 1' in x for x in res) and len(res) >= len([m for m in msgs if '"id"' in m]):
            # got all responses with ids we expect
            got_ids = set()
            for x in res:
                try:
                    got_ids.add(json.loads(x).get("id"))
                except Exception:
                    pass
            want = set(json.loads(m).get("id") for m in msgs if '"id"' in m)
            if want <= got_ids:
                break
    return res


def tool_list_of(res):
    for x in res:
        try:
            j = json.loads(x)
        except Exception:
            continue
        t = (j.get("result") or {}).get("tools")
        if t:
            return t
    return []


def stdio_init(p):
    first = rpc(p, [INIT], timeout=6.0)
    p.stdin.write((INITED + "\n").encode())
    p.stdin.flush()
    return first


def main():
    out("@drawio/mcp 1.15.4 transport probe (live editor bridge)")
    out("date=%s  host=%s  non-loopback IP=%s  node=%s" % (
        datetime.datetime.now().isoformat(timespec="seconds"),
        socket.gethostname(), NB, subprocess.run(["node", "-v"], capture_output=True, text=True).stdout.strip()))
    out("bin=%s" % BIN)
    out("")

    # ------------------------------------------------------------------ A
    out("== A. DRAWIO_LIVE_EDITOR=on DRAWIO_LIVE_EDITOR_PORT=3480 — listener, page, gates")
    p, info = launch(3480, {"DRAWIO_LIVE_EDITOR": "on", "DRAWIO_LIVE_EDITOR_PORT": "3480"})
    out("  pid=%d  parsed port=%s  token_len=%s  url=%s" % (p.pid, info["port"], len(info["token"] or ""),
                                                           (info["url"] or "")[:44] + ("..." if info["url"] else "")))
    for ln in info["log"].splitlines()[:4]:
        out("  stderr: " + brief(ln, 180))
    out("  listening sockets of pid: %s" % listening_ports_of(p.pid))
    if info["token"]:
        P, TK = 3480, info["token"]
        r = req(P, "GET", "/")
        show("GET /  Host 127.0.0.1:3480", r)
        hd = r[1]
        out("    headers: x-frame-options=%s x-content-type-options=%s referrer-policy=%s cache=%s acao=%s" % (
            hd.get("x-frame-options"), hd.get("x-content-type-options"), hd.get("referrer-policy"),
            hd.get("cache-control"), acao(hd)))
        out("    csp: %s" % (hd.get("content-security-policy") or "")[:230])
        out("    page embeds: embed.diagrams.net=%s  token in page html=%s" % (
            "embed.diagrams.net" in r[2], TK in r[2]))
        show("GET /  Host localhost:3480", req(P, "GET", "/", host="localhost:3480"))
        show("GET /  Host evil.example:3480 (rebind, same socket)", req(P, "GET", "/", host="evil.example:3480"))
        show("GET /  Host 127.0.0.1:3481 (right name, wrong port)", req(P, "GET", "/", host="127.0.0.1:3481"))
        show("GET /  Host 127.0.0.1 (no port)", req(P, "GET", "/", host="127.0.0.1"))
        show("GET /  Origin: http://evil.example (page path)", req(P, "GET", "/", headers={"Origin": "http://evil.example"}))
        show("GET /page.js", req(P, "GET", "/page.js", host="127.0.0.1:3480"))
        show("GET /nope", req(P, "GET", "/nope", host="127.0.0.1:3480"))
        out("")
        show("GET /ping (no token)", req(P, "GET", "/ping", host="127.0.0.1:3480"))
        show("GET /ping?token=deadbeef", req(P, "GET", "/ping?token=deadbeef", host="127.0.0.1:3480"))
        show("GET /ping?token=<tok>", req(P, "GET", "/ping?token=" + TK + "&x=1", host="127.0.0.1:3480"))
        show("GET /ping?token=<tok>  Host evil.example:3480", req(P, "GET", "/ping?token=" + TK + "&x=1", host="evil.example:3480"))
        show("GET /ping  X-Live-Token: <tok> (token in header, not query)", req(P, "GET", "/ping", host="127.0.0.1:3480", headers={"X-Live-Token": TK}))
        show("GET /ping?token=<tok>  Origin http://evil.example", req(P, "GET", "/ping?token=" + TK, host="127.0.0.1:3480", headers={"Origin": "http://evil.example"}))
        show("GET /ping?token=<tok>  Origin null", req(P, "GET", "/ping?token=" + TK, host="127.0.0.1:3480", headers={"Origin": "null"}))
        show("GET /ping?token=<tok>  Origin http://localhost:3480", req(P, "GET", "/ping?token=" + TK, host="127.0.0.1:3480", headers={"Origin": "http://localhost:3480"}))
        show("GET /ping?token=<tok>  Origin http://localhost:3000", req(P, "GET", "/ping?token=" + TK, host="127.0.0.1:3480", headers={"Origin": "http://localhost:3000"}))
        show("GET /ping?token=<tok>  Sec-Fetch-Site: cross-site", req(P, "GET", "/ping?token=" + TK, host="127.0.0.1:3480", headers={"Sec-Fetch-Site": "cross-site"}))
        show("GET /ping?token=<tok>  Sec-Fetch-Site: same-origin", req(P, "GET", "/ping?token=" + TK, host="127.0.0.1:3480", headers={"Sec-Fetch-Site": "same-origin"}))
        show("GET /ping?token=<tok>  Origin + Sec-Fetch-Site same-origin + Host ok", req(P, "GET", "/ping?token=" + TK, host="127.0.0.1:3480", headers={"Origin": "http://127.0.0.1:3480", "Sec-Fetch-Site": "same-origin"}))
        show("OPTIONS /ping?token=<tok>  (no Origin)", req(P, "OPTIONS", "/ping?token=" + TK, host="127.0.0.1:3480"))
        show("OPTIONS /ping?token=<tok>  Origin http://evil.example", req(P, "OPTIONS", "/ping?token=" + TK, host="127.0.0.1:3480", headers={"Origin": "http://evil.example"}))
        show("GET /ping?token=<tok>  CORS preflight-style: Access-Control-Request-Method", req(P, "GET", "/ping?token=" + TK, host="127.0.0.1:3480", headers={"Origin": "http://127.0.0.1:3480", "Access-Control-Request-Method": "GET"}))
        out("")
        show("GET /reply?token=<tok> (GET on POST-only API)", req(P, "GET", "/reply?token=" + TK, host="127.0.0.1:3480"))
        show("POST /reply?token=<tok>  Content-Type: text/plain", req(P, "POST", "/reply?token=" + TK, host="127.0.0.1:3480", headers={"Content-Type": "text/plain"}, body="{}"))
        show("POST /reply?token=<tok>  application/json {}", req(P, "POST", "/reply?token=" + TK, host="127.0.0.1:3480", headers={"Content-Type": "application/json"}, body="{}"))
        show("POST /reply?token=<tok>  application/json  bad json", req(P, "POST", "/reply?token=" + TK, host="127.0.0.1:3480", headers={"Content-Type": "application/json"}, body="{oops"))
        show("POST /state?token=<tok>  application/json {session:x}", req(P, "POST", "/state?token=" + TK, host="127.0.0.1:3480", headers={"Content-Type": "application/json"}, body='{"session":"nope"}'))
        show("POST /events?token=<tok>  (POST on GET SSE)", req(P, "POST", "/events?token=" + TK, host="127.0.0.1:3480", headers={"Content-Type": "application/json"}, body="{}"))
        # SSE: open /events with token and read the status line only
        try:
            c = http.client.HTTPConnection("127.0.0.1", P, timeout=3)
            c.request("GET", "/events?token=" + TK, headers={"Host": "127.0.0.1:3480", "Accept": "text/event-stream"})
            r = c.getresponse()
            out("  %-66s %s  content-type=%s  (stream held open; closed)" % ("GET /events?token=<tok> (SSE)", r.status, r.getheader("content-type")))
            out("    events headers: cache=%s acao=%s" % (r.getheader("cache-control"), r.getheaders() and sorted(k.lower() for k, _ in r.getheaders() if k.lower().startswith("access-control"))))
            c.close()
        except Exception as e:
            out("  GET /events err %s" % e)
        # LAN reachability: listener is 127.0.0.1 only
        if NB:
            try:
                c = http.client.HTTPConnection(NB, P, timeout=3)
                c.request("GET", "/")
                r = c.getresponse()
                out("  %-66s %s" % ("GET http://%s:3480/ (non-loopback IP, real Host)" % NB, r.status))
                c.close()
            except Exception as e:
                out("  %-66s refused (%s)" % ("GET http://%s:3480/ (non-loopback IP, real Host)" % NB, str(e)[:60]))
        # can the server be reached from a foreign Host via a raw socket on loopback? (already: 403)
    stop(p)
    out("")

    # ------------------------------------------------------------------ B
    out("== B. stdio with live editor on (DRAWIO_LIVE_EDITOR=on, port 3481): MCP over stdio + tool")
    p, info = launch(3481, {"DRAWIO_LIVE_EDITOR": "on", "DRAWIO_LIVE_EDITOR_PORT": "3481"})
    init = stdio_init(p)
    i0 = next((json.loads(x) for x in init if '"result"' in x), {})
    sr = (i0.get("result") or {}).get("serverInfo") or {}
    out("  initialize serverInfo=%s protocol=%s" % (sr, (i0.get("result") or {}).get("protocolVersion")))
    tools = tool_list_of(rpc(p, [TOOLS]))
    names = [t["name"] for t in tools]
    out("  tools=%d  get_editor_selection=%s  empty_desc=%d" % (len(names), "get_editor_selection" in names,
                                                                sum(1 for t in tools if not (t.get("description") or "").strip())))
    if "get_editor_selection" in names:
        out("  names=%s" % ", ".join(sorted(names)))
    res = rpc(p, [CALL], timeout=6.0)
    for x in res:
        try:
            j = json.loads(x)
        except Exception:
            continue
        if j.get("id") == 3:
            txt = " ".join(c.get("text", "") for c in ((j.get("result") or {}).get("content") or []))
            tok = info["token"] or ""
            out("  tools/call get_editor_selection -> isError=%s  token_in_result=%s  text=%s" % (
                (j.get("result") or {}).get("isError"), (tok in txt) if tok else None, brief(txt.replace(tok, "<tok>"), 200)))
    stop(p)
    out("")

    # ------------------------------------------------------------------ C
    out("== C. stdio default (no DRAWIO_LIVE_EDITOR): nothing listens, tool absent")
    p, info = launch(3482, {"DRAWIO_LIVE_EDITOR_PORT": "3482"})
    init = stdio_init(p)
    i0 = next((json.loads(x) for x in init if '"result"' in x), {})
    out("  initialize ok=%s  log=%s" % (bool(i0.get("result")), brief(info["log"], 120)))
    out("  listening sockets of pid: %s" % listening_ports_of(p.pid))
    tools = tool_list_of(rpc(p, [TOOLS]))
    names = [t["name"] for t in tools]
    out("  tools=%d  get_editor_selection=%s" % (len(names), "get_editor_selection" in names))
    res = rpc(p, [CALL], timeout=4.0)
    for x in res:
        try:
            j = json.loads(x)
        except Exception:
            continue
        if j.get("id") == 3:
            out("  tools/call get_editor_selection (absent) -> %s" % brief(json.dumps(j)[:200], 160))
    stop(p)
    out("")

    # ------------------------------------------------------------------ D
    out("== D. DRAWIO_LIVE_EDITOR=on, DRAWIO_LIVE_EDITOR_PORT unset -> random free loopback port")
    p, info = launch(3480, {"DRAWIO_LIVE_EDITOR": "on"})
    out("  parsed port=%s  token_len=%s  sockets=%s" % (info["port"], len(info["token"] or ""), listening_ports_of(p.pid)))
    for ln in info["log"].splitlines()[:3]:
        out("  stderr: " + brief(re.sub(r"[0-9a-f]{48}", "<tok>", ln), 180))
    stop(p)
    out("")

    # ------------------------------------------------------------------ E
    out("== E. DRAWIO_LIVE_EDITOR=on, DRAWIO_LIVE_EDITOR_PORT=3482, DRAWIO_BASE_URL=ftp://drawio.example (not embeddable)")
    p, info = launch(3482, {"DRAWIO_LIVE_EDITOR": "on", "DRAWIO_LIVE_EDITOR_PORT": "3482",
                            "DRAWIO_BASE_URL": "ftp://drawio.example"})
    time.sleep(1.0)
    info["log"] = strip_ansi(open(info["logpath"], errors="replace").read())
    out("  log=%s" % brief(info["log"], 200))
    out("  listening sockets of pid: %s" % listening_ports_of(p.pid))
    init = stdio_init(p)
    i0 = next((json.loads(x) for x in init if '"result"' in x), {})
    out("  initialize ok=%s" % bool(i0.get("result")))
    tools = tool_list_of(rpc(p, [TOOLS]))
    names = [t["name"] for t in tools]
    out("  tools=%d  get_editor_selection=%s" % (len(names), "get_editor_selection" in names))
    res = rpc(p, [CALL], timeout=5.0)
    for x in res:
        try:
            j = json.loads(x)
        except Exception:
            continue
        if j.get("id") == 3:
            txt = " ".join(c.get("text", "") for c in ((j.get("result") or {}).get("content") or []))
            out("  tools/call -> isError=%s  text=%s" % ((j.get("result") or {}).get("isError"), brief(txt, 200)))
    stop(p)
    out("")

    open(OUT, "w").write("\n".join(lines) + "\n")
    print("\nwrote %s (%d lines)" % (OUT, len(lines)))


if __name__ == "__main__":
    main()