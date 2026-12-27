#!/usr/bin/env python3
"""notebooklm-mcp 0.21.3 transport guard reproducer (ports 3600-3603).

Install: uv venv /tmp/c211/v && uv pip install --python /tmp/c211/v/bin/python notebooklm-mcp-cli
Run:     /tmp/c211/v/bin/python findings/notebooklm-mcp.guard.py
         NOTEBOOKLM_MCP_BIN=/path/to/notebooklm-mcp ... to override the binary
Expected: PROBE 1 loopback default: initialize 200, Host rebind 421, foreign Origin 403,
                  same-origin 200, foreign preflight 403, no Access-Control-* header;
          PROBE 2 --host 0.0.0.0 without env: exit 1 SECURITY ERROR (refuses, names the override);
          PROBE 3 NOTEBOOKLM_ALLOW_EXTERNAL_BIND=1 --host 0.0.0.0: warning + starts; rebind Host 200,
                  foreign Origin 200, tools/list with no credential, tools/call uses the
                  machine's stored Google session (no caller credential of any kind);
          PROBE 4 --transport sse on 0.0.0.0 with the override: starts and listens.
"""
import subprocess, time, socket, urllib.request, urllib.error, json, os, signal, sys

BIN = os.environ.get("NOTEBOOKLM_MCP_BIN", "/tmp/c211/v/bin/notebooklm-mcp")
INIT = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize",
                   "params": {"protocolVersion": "2025-06-18", "capabilities": {},
                              "clientInfo": {"name": "assay", "version": "1"}}}).encode()
HACC = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}


def req(port, headers=None, body=INIT, method="POST", path="/mcp"):
    h = dict(HACC if body else {})
    h.update(headers or {})
    r = urllib.request.Request(f"http://127.0.0.1:{port}{path}", method=method, data=body, headers=h)
    try:
        with urllib.request.urlopen(r, timeout=8) as resp:
            return resp.status, dict(resp.headers), resp.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers), e.read().decode("utf-8", "replace")
    except Exception as e:
        return "ERR", {}, str(e)[:120]


def start(args, port, env=None, wait=14):
    e = dict(os.environ)
    if env:
        e.update(env)
    p = subprocess.Popen([BIN, "--transport", "http", "--port", str(port)] + args,
                         stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, env=e, text=True)
    t0 = time.time()
    while time.time() - t0 < wait:
        if p.poll() is not None:
            return p, p.stderr.read()[-600:]
        s = socket.socket()
        s.settimeout(0.4)
        try:
            s.connect(("127.0.0.1", port))
            s.close()
            return p, ""
        except OSError:
            time.sleep(0.3)
        finally:
            s.close()
    return p, "timeout"


def stop(p):
    try:
        p.send_signal(signal.SIGTERM)
        p.wait(timeout=5)
    except Exception:
        p.kill()


def rpc_body(b):
    try:
        data = [l[6:] for l in b.splitlines() if l.startswith("data: ")]
        return json.loads(data[0]) if data else json.loads(b)
    except Exception:
        return {}


print("PROBE 1 - default loopback (flags: --transport http --port 3600)")
p, err = start([], 3600)
if p.poll() is not None:
    print("  did not start:", err)
    sys.exit(1)
st, h, b = req(3600)
j = rpc_body(b)
print("  initialize ->", st, "| server:", j.get("result", {}).get("serverInfo"))
st_h, _, _ = req(3600, {"Host": "rebind.evil:3600"})
st_o, _, _ = req(3600, {"Origin": "http://evil.example"})
st_s, h_s, _ = req(3600, {"Origin": "http://127.0.0.1:3600"})
st_p, h_p, _ = req(3600, {"Origin": "http://evil.example", "Access-Control-Request-Method": "POST"}, method="OPTIONS")
acao = any(k.lower() == "access-control-allow-origin" for k in h)
print(f"  Host rebind -> {st_h} | foreign Origin -> {st_o} | same-origin -> {st_s} | foreign preflight -> {st_p} | ACAO ever: {acao}")
stop(p)

print("PROBE 2 - non-loopback without env (flags: --host 0.0.0.0 --port 3601)")
r = subprocess.run([BIN, "--transport", "http", "--host", "0.0.0.0", "--port", "3601"],
                   capture_output=True, text=True, timeout=15)
print("  rc:", r.returncode, "| SECURITY ERROR:", "Refusing to bind to non-loopback" in r.stderr,
      "| names override:", "NOTEBOOKLM_ALLOW_EXTERNAL_BIND=1" in r.stderr, "| no built-in authentication:", "no built-in authentication" in r.stderr)

print("PROBE 3 - NOTEBOOKLM_ALLOW_EXTERNAL_BIND=1 --host 0.0.0.0 (port 3602)")
p, err = start(["--host", "0.0.0.0"], 3602, env={"NOTEBOOKLM_ALLOW_EXTERNAL_BIND": "1"})
if p.poll() is not None:
    print("  did not start:", err)
    sys.exit(1)
# stderr is a pipe while the process is still alive; re-run briefly with a file to read the warnings
_tmp = "/tmp/notebooklm_mcp_probe3.err"
with open(_tmp, "wb") as _fh:
    _e = dict(os.environ); _e["NOTEBOOKLM_ALLOW_EXTERNAL_BIND"] = "1"
    _q = subprocess.Popen([BIN, "--transport", "http", "--host", "0.0.0.0", "--port", "3601"],
                          stdout=_fh, stderr=_fh, env=_e)
    time.sleep(6)
    stop(_q)
_w = open(_tmp, errors="replace").read()
print("  warning:", "SECURITY WARNING" in _w, "| no built-in authentication:", "no built-in authentication" in _w,
      "| allowed-file-dirs warning:", "NOTEBOOKLM_ALLOWED_FILE_DIRS" in _w)
st, h, b = req(3602)
j = rpc_body(b)
print("  initialize ->", st, "| session id:", any(k.lower() == "mcp-session-id" for k in h))
st_h, _, _ = req(3602, {"Host": "rebind.evil:3602"})
st_o, _, _ = req(3602, {"Origin": "http://evil.example"})
st_p, _, _ = req(3602, {"Origin": "http://evil.example", "Access-Control-Request-Method": "POST"}, method="OPTIONS")
print(f"  Host rebind -> {st_h} | foreign Origin -> {st_o} | foreign preflight -> {st_p}")
body = json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/list"}).encode()
hdrs = {k: v for k, v in h.items() if k.lower() in ("mcp-session-id", "mcp-protocol-version")}
st, _, b = req(3602, hdrs, body=body)
jj = rpc_body(b)
names = [t["name"] for t in jj.get("result", {}).get("tools", [])]
print("  tools/list no auth ->", st, "tools:", len(names), names[:6], "...")
call = None
for cand in ("notebook_list", "list_notebooks", "notebooks_list"):
    if cand in names:
        call = cand
        break
if call is None:
    call = names[0] if names else "notebook_list"
cb = json.dumps({"jsonrpc": "2.0", "id": 3, "method": "tools/call",
                 "params": {"name": call, "arguments": {}}}).encode()
st, _, b = req(3602, hdrs, body=cb)
jj = rpc_body(b)
txt = json.dumps(jj)[:400]
print("  tools/call", call, "no credential ->", st, "| isError:", jj.get("result", {}).get("isError"), "|", txt.replace("\n", " ")[:300])
bad = b"{not json"
st, _, b = req(3602, hdrs, body=bad)
print("  malformed JSON ->", st, "|", b[:160].replace("\n", " "))
st, _, _ = req(3602, hdrs, body=body, path="/nope")
print("  unknown path ->", st)
stop(p)

print("PROBE 4 - --transport sse on 0.0.0.0 with NOTEBOOKLM_ALLOW_EXTERNAL_BIND=1 (port 3603)")
e = dict(os.environ); e["NOTEBOOKLM_ALLOW_EXTERNAL_BIND"] = "1"
p = subprocess.Popen([BIN, "--transport", "sse", "--host", "0.0.0.0", "--port", "3603"],
                     stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, env=e, text=True)
t0 = time.time(); up = False
while time.time() - t0 < 14:
    if p.poll() is not None:
        break
    s = socket.socket(); s.settimeout(0.4)
    try:
        s.connect(("127.0.0.1", 3603)); s.close(); up = True; break
    except OSError:
        time.sleep(0.3)
    finally:
        s.close()
print("  listening:", up, "| pid alive:", p.poll() is None)
stop(p)
print("DONE")
