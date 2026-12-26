#!/usr/bin/env python3
"""Transport probe for backlog-mcp-server 0.26.1 (npm, 18,172/week) — `--transport http` mode.

Why this exists: the ledger row says `needs_credentials` (stdio needs BACKLOG_DOMAIN +
BACKLOG_API_KEY and exits without them). The same bin also has an HTTP mode, which starts with
any dummy domain/key. This script records what the HTTP transport binds, what Host/Origin
guards it applies by default, and what changes when the operator opts into `--http-host 0.0.0.0`.

Prereqs (left in /tmp between shifts, not committed):
  npm i --prefix /tmp/blinst backlog-mcp-server@0.26.1

What is observed (saved to findings/backlog-mcp-server.transport.txt):
  default (no --http-host): socket 127.0.0.1:3333 -> non-loopback IP connection refused
    * initialize -> 200 text/event-stream, serverInfo backlog 0.26.1, protocol 2025-06-18, no mcp-session-id
    * tools/list -> 69 tools, 0 empty descriptions
    * unknown tool -> JSON-RPC -32602 "Tool ... not found"; tool call with dummy creds -> isError:true
    * rebound Host -> 403; foreign Origin -> 403 (also on OPTIONS preflight); bad JSON -> 400 -32700; other path -> 404
  opt-in `--http-host 0.0.0.0` (no --http-allowed-hosts): source only logs a warning, then applies
    no Host/Origin validation: rebound Host -> 200, foreign Origin -> 200, non-loopback IP -> 200 with tools/list

Run: python3 findings/backlog-mcp-server.guard.py   (writes findings/backlog-mcp-server.transport.txt)
"""
import datetime, http.client, json, os, re, socket, subprocess, sys, time

BIN = os.environ.get("BACKLOG_BIN", "/tmp/blinst/node_modules/.bin/backlog-mcp-server")
HOME = os.environ.get("BACKLOG_HOME", "/tmp/blhome")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "backlog-mcp-server.transport.txt")
INIT = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
    "protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "probe", "version": "0"}}})
LIST = json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
HDRS = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
lines = []
def out(s=""):
    lines.append(s); print(s)

def nonloopback():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.connect(("10.255.255.255", 1))
        ip = s.getsockname()[0]; s.close(); return ip
    except Exception:
        return None
NB = nonloopback()

def start(port, extra):
    env = dict(os.environ, BACKLOG_DOMAIN="example.backlog.com", BACKLOG_API_KEY="dummykey",
               HOME=HOME, PATH="/usr/local/bin:/usr/bin:/bin:" + os.path.dirname(BIN))
    log = f"/tmp/bl_probe_{port}.log"
    fh = open(log, "w")
    p = subprocess.Popen([BIN, "--transport", "http", "--http-port", str(port)] + extra,
                         env=env, stdout=fh, stderr=subprocess.STDOUT, start_new_session=True)
    for _ in range(40):
        time.sleep(0.25)
        try:
            socket.create_connection(("127.0.0.1", port), 0.3).close(); break
        except OSError:
            if p.poll() is not None: break
    return p, log

def ss(port):
    try:
        r = subprocess.run(["ss", "-ltnp"], capture_output=True, text=True).stdout
        return [l for l in r.splitlines() if f":{port} " in l]
    except Exception:
        return []

def call(port, body, host=None, origin=None, path="/mcp", method="POST", host_ip="127.0.0.1"):
    c = http.client.HTTPConnection(host_ip, port, timeout=5)
    h = dict(HDRS)
    if host: h["Host"] = host
    if origin: h["Origin"] = origin
    try:
        c.request(method, path, body=body, headers=h)
        r = c.getresponse(); b = r.read().decode("utf8", "replace")
        return r.status, dict(r.getheaders()), b
    except Exception as e:
        return None, {}, f"{type(e).__name__}: {e}"
    finally:
        c.close()

def first_json(text):
    for ln in text.splitlines():
        if ln.startswith("data: "):
            try: return json.loads(ln[6:])
            except Exception: pass
    try: return json.loads(text)
    except Exception: return None

def run_default():
    port = 3333
    p, log = start(port, [])
    out("## default mode: `backlog-mcp-server --transport http` (no --http-host)")
    out("env: BACKLOG_DOMAIN=example.backlog.com BACKLOG_API_KEY=dummykey")
    out("")
    out("## listening sockets (ss -ltnp | grep :%d)" % port)
    for l in ss(port): out(l)
    out("")
    # initialize
    st, hd, bd = call(port, INIT)
    j = first_json(bd)
    si = (j or {}).get("result", {}).get("serverInfo", {})
    out("## POST /mcp initialize")
    out(f"  HTTP {st}  content-type={hd.get('Content-Type')}  mcp-session-id={hd.get('Mcp-Session-Id') or hd.get('mcp-session-id')}")
    out(f"  serverInfo name={si.get('name')} version={si.get('version')}  protocol={(j or {}).get('result', {}).get('protocolVersion')}")
    # tools/list
    st, hd, bd = call(port, LIST)
    j = first_json(bd); ts = (j or {}).get("result", {}).get("tools", [])
    empty = sum(1 for t in ts if not (t.get("description") or "").strip())
    out("")
    out("## POST /mcp tools/list")
    out(f"  HTTP {st}  tools={len(ts)}  empty_descriptions={empty}")
    # unknown tool
    st, hd, bd = call(port, json.dumps({"jsonrpc": "2.0", "id": 3, "method": "tools/call",
                                        "params": {"name": "nope_tool_xyz", "arguments": {}}}))
    j = first_json(bd) or {}
    err = j.get("error", {})
    out("")
    out("## POST /mcp tools/call unknown tool `nope_tool_xyz`")
    out(f"  HTTP {st}  error.code={err.get('code')}  message={err.get('message')}")
    # dummy creds tool call
    st, hd, bd = call(port, json.dumps({"jsonrpc": "2.0", "id": 4, "method": "tools/call",
                                        "params": {"name": "get_space", "arguments": {}}}))
    j = first_json(bd) or {}; res = j.get("result", {})
    txt = ""
    try: txt = res["content"][0]["text"]
    except Exception: pass
    out("")
    out("## POST /mcp tools/call get_space (dummy BACKLOG_API_KEY)")
    out(f"  HTTP {st}  isError={res.get('isError')}  text={txt[:160]}")
    # guard checks
    out("")
    out("## Host / Origin / bind checks (default 127.0.0.1 bind)")
    for label, kw in [
        ("rebound Host: rebind.evil.example:3333", dict(host="rebind.evil.example:3333")),
        ("foreign Origin: http://evil.example", dict(origin="http://evil.example")),
        ("same-origin Host: 127.0.0.1:3333", dict(host="127.0.0.1:3333")),
        ("localhost Origin: http://localhost:3333", dict(origin="http://localhost:3333")),
    ]:
        st, hd, bd = call(port, INIT, **kw)
        j = first_json(bd)
        msg = (j or {}).get("error", {}).get("message") if isinstance(j, dict) and (j or {}).get("error") else ((j or {}).get("result", {}).get("serverInfo", {}).get("name") if isinstance(j, dict) else None)
        out(f"  {label} -> HTTP {st}  {('error: ' + str(msg)) if st != 200 else 'initialize ok (' + str(msg) + ')'}  body={bd.strip()[:120] if st != 200 else '(sse)'}")
    st, hd, bd = call(port, None, origin="http://evil.example", method="OPTIONS",
                      )
    out(f"  OPTIONS /mcp with Origin http://evil.example -> HTTP {st}  ACAO={hd.get('Access-Control-Allow-Origin')}  body={bd.strip()[:140]}")
    st, hd, bd = call(port, "notjson")
    out(f"  POST /mcp body `notjson` -> HTTP {st}  body={bd.strip()[:120]}")
    st, hd, bd = call(port, INIT, path="/")
    out(f"  GET/POST / -> HTTP {st}")
    st, hd, bd = call(port, INIT, path="/mcp2")
    out(f"  POST /mcp2 -> HTTP {st}")
    st, hd, bd = call(port, INIT, host_ip=NB) if NB else (None, {}, "no non-loopback IP")
    out(f"  POST http://{NB}:{port}/mcp (non-loopback IP) -> {('HTTP ' + str(st)) if st else 'no answer'}  {bd.strip()[:100] if st is None else ''}")
    # source lines for the guard logic
    out("")
    out("## source: build/httpMcpServer.js (npm tarball) — guard selection")
    try:
        src = open(os.path.join(os.path.dirname(os.path.dirname(BIN)), "backlog-mcp-server/build/httpMcpServer.js")).read()
        for i, l in enumerate(src.splitlines(), 1):
            if re.search(r"allowedHosts\?\.length|isLocalhostBind|hostHeaderValidation|originValidation|Binding to all interfaces|localhostOriginValidation|localhostHostValidation", l):
                out(f"  L{i}: {l.strip()[:170]}")
    except Exception as e:
        out(f"  (source not read: {e})")
    p.terminate(); time.sleep(0.5)
    try: p.kill()
    except Exception: pass

def run_open():
    port = 3334
    p, log = start(port, ["--http-host", "0.0.0.0"])
    out("")
    out("## opt-in mode: `--transport http --http-host 0.0.0.0` (no --http-allowed-hosts)")
    out("## listening sockets (ss -ltnp | grep :%d)" % port)
    for l in ss(port): out(l)
    for label, kw in [
        ("plain POST /mcp initialize", dict()),
        ("rebound Host: rebind.evil.example:3334", dict(host="rebind.evil.example:3334")),
        ("foreign Origin: http://evil.example", dict(origin="http://evil.example")),
        ("POST http://%s:%d/mcp (non-loopback IP)" % (NB, port), dict(host_ip=NB) if NB else None),
    ]:
        if kw is None: continue
        st, hd, bd = call(port, INIT, **kw)
        j = first_json(bd)
        ok = isinstance(j, dict) and (j.get("result") or {}).get("serverInfo")
        out(f"  {label} -> HTTP {st}  {'initialize ok name=' + ok.get('name') if ok else bd.strip()[:100]}")
    if NB:
        st, hd, bd = call(port, LIST, host_ip=NB)
        j = first_json(bd); ts = (j or {}).get("result", {}).get("tools", [])
        out(f"  tools/list via non-loopback IP {NB}:{port} -> HTTP {st}  tools={len(ts)}")
    out("  source warn (httpMcpServer.js L9-12): 'Binding to all interfaces without --http-allowed-hosts. Set allowed Host values to prevent DNS rebinding attacks.'")
    p.terminate(); time.sleep(0.5)
    try: p.kill()
    except Exception: pass

if __name__ == "__main__":
    if not os.path.exists(BIN):
        sys.exit(f"missing {BIN}; run: npm i --prefix /tmp/blinst backlog-mcp-server@0.26.1")
    now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8)))
    out("# backlog-mcp-server 0.26.1 (npm) — `--transport http` mode")
    out("# date: " + now.strftime("%Y-%m-%d %H:%M:%S +08"))
    out("# utc:  " + now.astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))
    out(f"# host: non-loopback IP {NB}")
    out("# note: without BACKLOG_DOMAIN/BACKLOG_API_KEY the bin exits at startup: 'Configure either BACKLOG_ORG_<NAME>_DOMAIN ... or both BACKLOG_DOMAIN and BACKLOG_API_KEY.'")
    out("")
    run_default()
    run_open()
    open(OUT, "w", encoding="utf8").write("\n".join(lines) + "\n")
    print("wrote", OUT)