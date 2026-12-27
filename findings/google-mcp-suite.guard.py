#!/usr/bin/env python3
"""Transport probe for google-mcp-suite 3.1.0 (npm, 28,299/week) — the `google-mcp-host` bin.

Why this exists: the ledger row says `needs_credentials` (the stdio/service bins need an
authorized Google account). The package also ships `google-mcp-host`, a Streamable HTTP
gateway that serves every account and service from one process on /<account>/<service>,
with an optional second "setup" listener. This script records where both listeners bind,
what Host / Origin / bearer rules apply by default and on a non-loopback bind, and what
the setup listener answers.

Prereqs (left in /tmp between shifts, not committed):
  npm i --prefix /tmp/gmsinst google-mcp-suite@3.1.0

What is observed (saved to findings/google-mcp-suite.transport.txt):
  default (`google-mcp-host --port 3401 --setup --setup-port 3402`, HOME=/tmp/gmshome, no accounts)
    * both sockets on 127.0.0.1 (3401 MCP, 3402 setup) -> non-loopback IP refused on 3401
    * GET /healthz (loopback peer) -> 204, no token, no body
    * POST /gmail -> 404 `Not found: expected /<account>/<service>` (no account in roster)
    * foreign Host -> 403 `Forbidden: invalid Host header`; foreign Origin -> 403
      `Forbidden: invalid Origin header` (also on OPTIONS preflight); localhost Origin -> 404
    * OPTIONS with local Origin -> 404 (no 405/ACAO); no Access-Control-Allow-Origin anywhere
    * setup listener: foreign Host -> 403; Host localhost:3402 -> 307 to 127.0.0.1; GET / -> 200
      with CSP default-src 'none' / x-frame-options DENY / cache-control no-store;
      OPTIONS -> 405; POST form without Origin/sec-fetch-site -> 403 `Refused: the request did
      not come from the setup page.`
  non-loopback `--host 0.0.0.0` without a token -> refuses to start:
    `google-mcp-host: a non-loopback --host requires --token or GOOGLE_MCP_HOST_TOKEN`
  `--host 0.0.0.0 --token s3cret --setup` (setup listener default 127.0.0.1:8766)
    * socket 0.0.0.0:3401; no token -> 401; wrong bearer -> 401; good bearer -> 404 (router)
    * good bearer + foreign Origin -> 403 `Forbidden: invalid Origin header`
    * good bearer + rebound Host -> 404 (host guard is loopback-only by design; token is the guard)
  roster with an account but no client_secret.json on disk:
    * POST /probe/gmail -> 500 with `ENOENT ... client_secret.json` in the JSON error
      (a real handshake needs a Google OAuth client + authorized token, so tools/list is
      out of reach without Google credentials; not probed further)

Run: python3 findings/google-mcp-suite.guard.py   (writes findings/google-mcp-suite.transport.txt)
"""
import datetime, http.client, json, os, shutil, signal, socket, subprocess, sys, time

BIN = os.environ.get("GMS_BIN", "/tmp/gmsinst/node_modules/.bin/google-mcp-host")
HOME = os.environ.get("GMS_HOME", "/tmp/gmshome")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "google-mcp-suite.transport.txt")
INIT = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
    "protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "probe", "version": "0"}}})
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


def start(port, extra, home=HOME, tag="run"):
    env = dict(os.environ, HOME=home, PATH="/usr/local/bin:/usr/bin:/bin:" + os.path.dirname(BIN))
    log = f"/tmp/gms_probe_{tag}.log"
    fh = open(log, "w")
    p = subprocess.Popen([BIN, "--port", str(port)] + extra, env=env, stdout=fh, stderr=subprocess.STDOUT,
                         start_new_session=True)
    for _ in range(40):
        time.sleep(0.25)
        try:
            socket.create_connection(("127.0.0.1", port), 0.3).close()
            break
        except OSError:
            if p.poll() is not None:
                break
    return p, log


def stop(p):
    try:
        os.killpg(os.getpgid(p.pid), signal.SIGTERM)
    except Exception:
        pass
    try:
        p.wait(timeout=3)
    except Exception:
        pass


def ss(port):
    r = subprocess.run(["ss", "-ltnp"], capture_output=True, text=True).stdout
    return [l for l in r.splitlines() if f":{port} " in l]


def req(port, path="/", method="POST", body=None, host=None, origin=None, token=None, ip="127.0.0.1", extra=None):
    c = http.client.HTTPConnection(ip, port, timeout=5)
    h = dict(HDRS) if method == "POST" else {}
    if host:
        h["Host"] = host
    if origin:
        h["Origin"] = origin
    if token:
        h["Authorization"] = "Bearer " + token
    if extra:
        h.update(extra)
    try:
        c.request(method, path, body=body, headers=h)
        r = c.getresponse()
        data = r.read().decode("utf8", "replace")
        return r.status, dict((k.lower(), v) for k, v in r.getheaders()), data
    except Exception as e:
        return None, {}, f"<{type(e).__name__}: {e}>"
    finally:
        c.close()


def show(label, res):
    st, h, body = res
    out(f"  {label} -> {st}")
    for k in ("content-type", "www-authenticate", "access-control-allow-origin", "location", "content-security-policy", "x-frame-options"):
        if k in h:
            out(f"      {k}: {h[k]}")
    if body:
        out(f"      body: {body[:400]!r}")


def main():
    now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8)))
    utc = datetime.datetime.now(datetime.timezone.utc)
    out("# google-mcp-suite 3.1.0 (npm) — `google-mcp-host` bin")
    out(f"# date: {now:%Y-%m-%d %H:%M:%S} +08")
    out(f"# utc:  {utc:%Y-%m-%dT%H:%M:%SZ}")
    out(f"# host: non-loopback IP {NB}")
    out("# note: without an account the stdio/service bins just print usage; the host bin starts")
    out("#       with --setup and no accounts and serves nothing until one is authorized.")
    out("# prereq: npm i --prefix /tmp/gmsinst google-mcp-suite@3.1.0")
    out()

    # 1. default: loopback + setup listener, no accounts
    if os.path.exists(HOME):
        for n in (".google-mcp",):
            shutil.rmtree(os.path.join(HOME, n), ignore_errors=True)
    os.makedirs(HOME, exist_ok=True)
    p, log = start(3401, ["--setup", "--setup-port", "3402"], tag="default")
    out("## default: google-mcp-host --port 3401 --setup --setup-port 3402 (no accounts)")
    out(open(log).read().strip()[:800])
    for port in (3401, 3402):
        for l in ss(port):
            out(l.strip())
    show(f"non-loopback connect to {NB}:3401", req(3401, "/healthz", method="GET", ip=NB) if NB else (None, {}, "<no ip>"))
    show("GET /healthz (127.0.0.1)", req(3401, "/healthz", method="GET"))
    show("POST /gmail", req(3401, "/gmail", body=INIT))
    show("POST /gmail Host: rebind.evil.example:3401", req(3401, "/gmail", body=INIT, host="rebind.evil.example:3401"))
    show("POST /gmail Origin: http://evil.example", req(3401, "/gmail", body=INIT, origin="http://evil.example"))
    show("POST /gmail Origin: http://localhost:3401", req(3401, "/gmail", body=INIT, origin="http://localhost:3401"))
    show("OPTIONS /gmail Origin: http://evil.example", req(3401, "/gmail", method="OPTIONS", origin="http://evil.example",
                                                             extra={"Access-Control-Request-Method": "POST"}))
    show("OPTIONS /gmail Origin: http://127.0.0.1:3401", req(3401, "/gmail", method="OPTIONS", origin="http://127.0.0.1:3401",
                                                               extra={"Access-Control-Request-Method": "POST"}))
    show("GET /", req(3401, "/", method="GET"))
    out()
    out("## setup listener (127.0.0.1:3402)")
    show("GET / Host: rebind.evil.example:3402", req(3402, "/", method="GET", host="rebind.evil.example:3402"))
    show("GET / Host: localhost:3402", req(3402, "/", method="GET", host="localhost:3402"))
    show("GET /", req(3402, "/", method="GET"))
    show("OPTIONS /", req(3402, "/", method="OPTIONS"))
    show("POST / form without Origin", req(3402, "/", body="code=000000", extra={"Content-Type": "application/x-www-form-urlencoded"}))
    show("POST / form Origin http://127.0.0.1:3402", req(3402, "/", body="code=000000", origin="http://127.0.0.1:3402",
                                                           extra={"Content-Type": "application/x-www-form-urlencoded",
                                                                  "Sec-Fetch-Site": "same-origin"}))
    out()
    out("## log tail")
    out(open(log).read().strip()[-600:])
    stop(p)

    # 2. non-loopback without token -> refuses to start
    out()
    out("## non-loopback bind without a token: google-mcp-host --host 0.0.0.0 --port 3401 --setup")
    env = dict(os.environ, HOME=HOME)
    r = subprocess.run([BIN, "--host", "0.0.0.0", "--port", "3401", "--setup"], env=env, capture_output=True, text=True, timeout=15)
    out(f"  exit {r.returncode}: {(r.stderr or r.stdout).strip()[:300]}")

    # 3. non-loopback with token
    out()
    out("## non-loopback with token: google-mcp-host --host 0.0.0.0 --port 3401 --token s3cret --setup")
    p, log = start(3401, ["--host", "0.0.0.0", "--token", "s3cret", "--setup"], tag="any")
    out(open(log).read().strip().splitlines()[0][:400])
    for l in ss(3401):
        out(l.strip())
    if NB:
        show(f"POST http://{NB}:3401/gmail (no token)", req(3401, "/gmail", body=INIT, ip=NB))
        show(f"POST http://{NB}:3401/gmail (wrong bearer)", req(3401, "/gmail", body=INIT, token="nope", ip=NB))
        show(f"POST http://{NB}:3401/gmail (good bearer)", req(3401, "/gmail", body=INIT, token="s3cret", ip=NB))
        show(f"POST http://{NB}:3401/gmail (good bearer + Origin evil)", req(3401, "/gmail", body=INIT, token="s3cret", origin="http://evil.example", ip=NB))
        show(f"POST http://{NB}:3401/gmail (good bearer + Host rebind)", req(3401, "/gmail", body=INIT, token="s3cret", host="rebind.evil.example:3401", ip=NB))
    show("POST http://127.0.0.1:3401/gmail (no token)", req(3401, "/gmail", body=INIT))
    show("GET http://127.0.0.1:3401/healthz (no token)", req(3401, "/healthz", method="GET"))
    stop(p)

    # 4. roster with an account, no client_secret.json on disk
    out()
    out("## roster [{\"label\":\"probe\"}] with no token/client_secret.json on disk")
    os.makedirs(os.path.join(HOME, ".google-mcp"), exist_ok=True)
    with open(os.path.join(HOME, ".google-mcp", "accounts.json"), "w") as fh:
        json.dump([{"label": "probe"}], fh)
    p, log = start(3401, ["--setup"], tag="roster")
    show("POST /probe/gmail initialize", req(3401, "/probe/gmail", body=INIT))
    stop(p)
    out()
    out("## cleanup")
    shutil.rmtree(os.path.join(HOME, ".google-mcp"), ignore_errors=True)
    out(f"listeners left on 3401/3402/8766: {sum(len(ss(x)) for x in (3401, 3402, 8766))}")

    with open(OUT, "w", encoding="utf8") as fh:
        fh.write("\n".join(lines) + "\n")
    print(f"\nwrote {OUT} ({len(lines)} lines)")


if __name__ == "__main__":
    main()