#!/usr/bin/env python3
"""lean-lsp-mcp 0.33.0 transport guard reproducer (ports 3612-3617).

Install: uv venv /tmp/c212/v && uv pip install --python /tmp/c212/v/bin/python lean-lsp-mcp
Run:     python3 findings/lean-lsp-mcp.guard.py
         LEAN_LSP_MCP_BIN=/path/to/lean-lsp-mcp ... to override the binary
Expected: PROBE 1 loopback default (with LEAN_PROJECT_PATH): initialize 200, Host rebind 421,
                  foreign Origin 403, same-origin 200, foreign preflight 403, no Access-Control-*;
                  tools/list 22 tools; bad JSON 400 -32700; unknown path 404;
          PROBE 2 --host 0.0.0.0 without LEAN_LSP_MCP_TOKEN: binds all interfaces, no warning;
                  rebind Host 200, foreign Origin 200, preflight 405; tools/list 22 with no
                  credential; tools/call lean_local_search runs with no credential;
          PROBE 3 --host 0.0.0.0 + LEAN_LSP_MCP_TOKEN: every request without/with wrong Bearer
                  -> 401 + WWW-Authenticate; OPTIONS without auth -> 401; good Bearer -> 200,
                  tools/list 22; good Bearer + rebind Host / foreign Origin -> 200 (no guard
                  off-loopback);
          PROBE 4 sse: loopback default Host rebind 421 / foreign Origin 403; --host 0.0.0.0
                  without token rebind 200 / foreign Origin 200; with token no auth 401, good 200;
          PROBE 5 no LEAN_PROJECT_PATH: exit 3, ValueError LEAN_PROJECT_PATH is required.
"""
import http.client, json, os, re, signal, socket, subprocess, sys, tempfile, time

BIN = os.environ.get("LEAN_LSP_MCP_BIN", "/tmp/c212/v/bin/lean-lsp-mcp")
IP = (subprocess.run(["hostname", "-I"], capture_output=True, text=True).stdout.split() or ["127.0.0.1"])[0]
TOKEN = "assay-token-212"
INIT = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize",
                   "params": {"protocolVersion": "2025-06-18", "capabilities": {},
                              "clientInfo": {"name": "assay", "version": "1"}}})

PROJ = tempfile.mkdtemp(prefix="leanproj_")
open(os.path.join(PROJ, "lean-toolchain"), "w").write("leanprover/lean4:v4.18.0\n")
open(os.path.join(PROJ, "lakefile.toml"), "w").write('name = "proj"\ndefaultTargets = ["Proj"]\n')
open(os.path.join(PROJ, "Proj.lean"), "w").write("def hello : Nat := 1\n")


def wait_port(port, proc, timeout=25):
    t0 = time.time()
    while time.time() - t0 < timeout:
        if proc.poll() is not None:
            return False
        s = socket.socket()
        s.settimeout(0.3)
        try:
            s.connect(("127.0.0.1", port))
            return True
        except OSError:
            time.sleep(0.25)
        finally:
            s.close()
    return False


def start(args, port, env=None, log=None):
    e = dict(os.environ)
    for k in ("LEAN_PROJECT_PATH", "LEAN_LSP_MCP_TOKEN", "LEAN_LSP_MCP_ACTIVE_TRANSPORT"):
        e.pop(k, None)
    if env:
        e.update(env)
    fh = open(log or os.devnull, "wb")
    p = subprocess.Popen([BIN] + args, stdout=fh, stderr=subprocess.STDOUT, env=e)
    ok = wait_port(port, p)
    return p, ok, fh


def stop(p, fh=None):
    try:
        p.send_signal(signal.SIGTERM)
        p.wait(timeout=5)
    except Exception:
        p.kill()
    if fh:
        fh.close()


def req(port, method="POST", path="/mcp", host=None, origin=None, extra=None, body=INIT, timeout=15):
    c = http.client.HTTPConnection("127.0.0.1", port, timeout=timeout)
    h = {"Host": host or f"127.0.0.1:{port}"}
    if origin:
        h["Origin"] = origin
    if body is not None:
        h["Content-Type"] = "application/json"
        h["Accept"] = "application/json, text/event-stream"
    if extra:
        h.update(extra)
    try:
        c.request(method, path, body=body, headers=h)
        r = c.getresponse()
        data = r.read(300000).decode("utf-8", "replace")
        hd = {k.lower(): v for k, v in r.getheaders()}
        return r.status, hd, data
    except Exception as e:
        return "ERR", {}, repr(e)
    finally:
        c.close()


def rpc(b):
    try:
        data = [l[6:] for l in b.splitlines() if l.startswith("data: ")]
        return json.loads(data[0]) if data else json.loads(b)
    except Exception:
        return {}


def tools(port, host, token=None, extra=None):
    auth = {"Authorization": "Bearer " + token} if token else {}
    st, h, b = req(port, host=host, extra=auth or None)
    sid = h.get("mcp-session-id")
    if st != 200 or not sid:
        return st, None, []
    hh = dict(auth)
    hh["Mcp-Session-Id"] = sid
    req(port, host=host, extra=hh, body=json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}))
    st2, _, b2 = req(port, host=host, extra=hh, body=json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/list"}))
    names = [t["name"] for t in rpc(b2).get("result", {}).get("tools", [])]
    return st2, sid, names


def raw_get(port, path, host, origin=None, auth=None, timeout=4):
    s = socket.create_connection(("127.0.0.1", port), 3)
    h = f"GET {path} HTTP/1.1\r\nHost: {host}\r\nAccept: text/event-stream\r\n"
    if origin:
        h += f"Origin: {origin}\r\n"
    if auth:
        h += f"Authorization: Bearer {auth}\r\n"
    s.sendall((h + "\r\n").encode())
    s.settimeout(timeout)
    try:
        data = s.recv(400).decode("utf-8", "replace")
    except Exception as e:
        data = "TIMEOUT " + repr(e)
    s.close()
    return data.split("\r\n", 1)[0].strip()


verdict = []

print("PROBE 1 - loopback default, LEAN_PROJECT_PATH set (flags: --transport streamable-http --port 3612)")
p, ok, fh = start(["--transport", "streamable-http", "--port", "3612"], 3612, {"LEAN_PROJECT_PATH": PROJ})
if not ok:
    print("  did not start:", open(fh and os.devnull or os.devnull).read() if fh else "")
    sys.exit(1)
st, h, b = req(3612)
j = rpc(b)
st_h, _, _ = req(3612, host="rebind.evil:3612")
st_o, _, _ = req(3612, host="127.0.0.1:3612", origin="http://evil.example")
st_s, _, _ = req(3612, host="127.0.0.1:3612", origin="http://127.0.0.1:3612")
st_l, _, _ = req(3612, host="localhost:3612")
st_p, _, _ = req(3612, method="OPTIONS", host="127.0.0.1:3612", origin="http://evil.example",
                 extra={"Access-Control-Request-Method": "POST", "Access-Control-Request-Headers": "content-type, mcp-session-id"}, body=None)
acao = any(k.lower() == "access-control-allow-origin" for k in h)
print(f"  initialize -> {st} serverInfo {j.get('result', {}).get('serverInfo')}")
print(f"  Host rebind -> {st_h} | foreign Origin -> {st_o} | same-origin -> {st_s} | Host localhost -> {st_l} | foreign preflight -> {st_p} | ACAO ever: {acao}")
st_b, _, b_b = req(3612, body="{not json")
print(f"  bad JSON -> {st_b} {b_b[:110]} | unknown path -> {req(3612, path='/nope')[0]} | GET / -> {req(3612, method='GET', path='/', body=None)[0]}")
st_t, sid, names = tools(3612, "127.0.0.1:3612")
print(f"  tools/list -> {st_t} tools: {len(names)}")
verdict.append(("P1", st == 200 and st_h == 421 and st_o == 403 and st_s == 200 and st_p == 403 and not acao and len(names) == 22))
stop(p, fh)

print("PROBE 2 - --host 0.0.0.0, NO token (port 3613)")
p, ok, fh = start(["--transport", "streamable-http", "--host", "0.0.0.0", "--port", "3613"], 3613,
                  {"LEAN_PROJECT_PATH": PROJ}, log="/tmp/lean_lsp_probe2.log")
if not ok:
    print("  did not start"); sys.exit(1)
ss = subprocess.run(["ss", "-ltnp"], capture_output=True, text=True).stdout
print("  listen:", [l.split()[3] for l in ss.splitlines() if ":3613 " in l])
st, h, b = req(3613, host=f"{IP}:3613")
print(f"  initialize via {IP} -> {st} session: {bool(h.get('mcp-session-id'))}")
print(f"  rebind Host -> {req(3613, host='rebind.evil:3613')[0]} | foreign Origin -> {req(3613, host=f'{IP}:3613', origin='http://evil.example')[0]} | preflight -> {req(3613, method='OPTIONS', host=f'{IP}:3613', origin='http://evil.example', extra={'Access-Control-Request-Method': 'POST'}, body=None)[0]}")
st_t, sid, names = tools(3613, f"{IP}:3613")
print(f"  tools/list no auth -> {st_t} tools: {len(names)}")
if sid:
    call = json.dumps({"jsonrpc": "2.0", "id": 3, "method": "tools/call",
                       "params": {"name": "lean_local_search", "arguments": {"query": "hello"}}})
    st_c, _, b_c = req(3613, host=f"{IP}:3613", extra={"Mcp-Session-Id": sid}, body=call)
    jc = rpc(b_c)
    txt = json.dumps(jc.get("result", {}))[:260]
    print(f"  tools/call lean_local_search no auth -> {st_c} isError: {jc.get('result', {}).get('isError')} {txt}")
    ok_call = st_c == 200 and jc.get("result", {}).get("isError") is False and "hello" in txt
else:
    ok_call = False
log = open("/tmp/lean_lsp_probe2.log", errors="replace").read()
warn = any(w in log for w in ("WARNING", "SECURITY", "WARN"))
print("  startup warnings in log:", warn)
verdict.append(("P2", st == 200 and len(names) == 22 and ok_call and not warn))
stop(p, fh)

print("PROBE 3 - --host 0.0.0.0 + LEAN_LSP_MCP_TOKEN (port 3614)")
p, ok, fh = start(["--transport", "streamable-http", "--host", "0.0.0.0", "--port", "3614"], 3614,
                  {"LEAN_PROJECT_PATH": PROJ, "LEAN_LSP_MCP_TOKEN": TOKEN})
if not ok:
    print("  did not start"); sys.exit(1)
st_n, h_n, b_n = req(3614, host=f"{IP}:3614")
st_w, _, _ = req(3614, host=f"{IP}:3614", extra={"Authorization": "Bearer wrong"})
st_e, _, _ = req(3614, host=f"{IP}:3614", extra={"Authorization": "Bearer "})
st_g, h_g, _ = req(3614, host=f"{IP}:3614", extra={"Authorization": "Bearer " + TOKEN})
st_o, _, _ = req(3614, method="OPTIONS", host=f"{IP}:3614", origin="http://evil.example",
                 extra={"Access-Control-Request-Method": "POST"}, body=None)
st_r, _, _ = req(3614, host="rebind.evil:3614", extra={"Authorization": "Bearer " + TOKEN})
st_f, _, _ = req(3614, host=f"{IP}:3614", origin="http://evil.example", extra={"Authorization": "Bearer " + TOKEN})
st_t, sid, names = tools(3614, f"{IP}:3614", token=TOKEN)
print(f"  no auth -> {st_n} WWW-Authenticate: {bool(h_n.get('www-authenticate'))} | wrong -> {st_w} | empty bearer -> {st_e} | OPTIONS no auth -> {st_o}")
print(f"  good token -> {st_g} | good+rebind Host -> {st_r} | good+foreign Origin -> {st_f} | tools/list good -> {st_t} tools: {len(names)}")
verdict.append(("P3", st_n == 401 and st_w == 401 and st_e == 401 and st_o == 401 and st_g == 200 and st_r == 200 and st_f == 200 and len(names) == 22))
stop(p, fh)

print("PROBE 4 - sse: loopback (3615), 0.0.0.0 no token (3616), 0.0.0.0 + token (3617)")
p, ok, fh = start(["--transport", "sse", "--port", "3615"], 3615, {"LEAN_PROJECT_PATH": PROJ})
print("  loopback:", ok, "| default:", raw_get(3615, "/sse", "127.0.0.1:3615"),
      "| rebind:", raw_get(3615, "/sse", "rebind.evil:3615"),
      "| foreign Origin:", raw_get(3615, "/sse", "127.0.0.1:3615", "http://evil.example"))
stop(p, fh)
p, ok, fh = start(["--transport", "sse", "--host", "0.0.0.0", "--port", "3616"], 3616, {"LEAN_PROJECT_PATH": PROJ})
ss = subprocess.run(["ss", "-ltnp"], capture_output=True, text=True).stdout
print("  0.0.0.0 no token listen:", [l.split()[3] for l in ss.splitlines() if ":3616 " in l],
      "| default:", raw_get(3616, "/sse", f"{IP}:3616").split(" HTTP/1.1 ")[0],
      "| rebind:", raw_get(3616, "/sse", "rebind.evil:3616").split(" HTTP/1.1 ")[0],
      "| foreign Origin:", raw_get(3616, "/sse", f"{IP}:3616", "http://evil.example").split(" HTTP/1.1 ")[0])
stop(p, fh)
p, ok, fh = start(["--transport", "sse", "--host", "0.0.0.0", "--port", "3617"], 3617,
                  {"LEAN_PROJECT_PATH": PROJ, "LEAN_LSP_MCP_TOKEN": TOKEN})
print("  0.0.0.0 + token: no auth:", raw_get(3617, "/sse", f"{IP}:3617").split(" HTTP/1.1 ")[0],
      "| good:", raw_get(3617, "/sse", f"{IP}:3617", auth=TOKEN).split(" HTTP/1.1 ")[0])
stop(p, fh)

print("PROBE 5 - streamable-http without LEAN_PROJECT_PATH (port 3618)")
r = subprocess.run([BIN, "--transport", "streamable-http", "--port", "3618"], capture_output=True, text=True, timeout=25)
tail = r.stderr.strip().splitlines()[-3:] if r.stderr else []
print("  rc:", r.returncode, "| mentions LEAN_PROJECT_PATH:", "LEAN_PROJECT_PATH" in r.stderr,
      "|", (tail[-1] if tail else "")[:140])
verdict.append(("P5", r.returncode == 3 and "LEAN_PROJECT_PATH" in r.stderr))

print("SUMMARY:", " ".join(f"{k}={'PASS' if v else 'FAIL'}" for k, v in verdict))
sys.exit(0 if all(v for _, v in verdict) else 1)