#!/usr/bin/env python3
"""duckduckgo-mcp-server 0.8.0 transport guard reproducer (ports 3622-3624).

Install: uv venv /tmp/c214/v && uv pip install --python /tmp/c214/v/bin/python duckduckgo-mcp-server
Run:     python3 findings/duckduckgo-mcp-server.guard.py
         DDG_MCP_BIN=/path/to/duckduckgo-mcp-server ... to override the binary
Expected: PROBE 0 no arguments: stdio JSON-RPC only (serverInfo ddg-search), no listener;
          PROBE 1 --transport streamable-http --port 3622 (default host 127.0.0.1):
                  binds 127.0.0.1 only; initialize 200 text/event-stream (ddg-search, protocol
                  2025-06-18, mcp-session-id); SDK DNS-rebinding guard on: Host rebind.evil ->
                  421 Invalid Host header, foreign Origin -> 403 Invalid Origin header (with
                  Access-Control-Allow-Origin: * on the 403), same-origin Origin -> 200,
                  foreign preflight -> 200 ACAO * (CORS middleware answers before the guard);
                  tools/list 3 tools (search, fetch_content, expand_link) with no credential;
                  /health 200 {"status":"ok"} for any Host/Origin (not behind the guard);
                  GET /mcp no Accept -> 406, bad JSON 400 -32700, unknown path 404;
          PROBE 2 --host 0.0.0.0 --port 3623: binds 0.0.0.0, no WARN in the log; guard off:
                  init via LAN IP 200; rebind Host -> 200; foreign Origin -> 200 + ACAO *;
                  foreign preflight 200 + ACAO * + allow-headers; tools/list 3 tools with no
                  credential; tools/call expand_link reaches the tool handler; /health open;
          PROBE 3 --transport sse streamable-http --host 0.0.0.0 --port 3624: GET /sse with
                  foreign Host/Origin -> 200 + event: endpoint session id; POST /messages/ from
                  foreign Host/Origin -> 202; /mcp behaves like PROBE 2.
"""
import json, os, re, socket, subprocess, sys, time

BIN = os.environ.get("DDG_MCP_BIN", "/tmp/c214/v/bin/duckduckgo-mcp-server")
IP = (subprocess.run(["hostname", "-I"], capture_output=True, text=True).stdout.split() or ["127.0.0.1"])[0]
INIT = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize",
                   "params": {"protocolVersion": "2025-06-18", "capabilities": {},
                              "clientInfo": {"name": "assay", "version": "1"}}})
TOOLS = json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}})
CALL = json.dumps({"jsonrpc": "2.0", "id": 3, "method": "tools/call",
                   "params": {"name": "expand_link", "arguments": {"token": "deadbeef"}}})


def wait_port(port, proc, timeout=30):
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


def start(args, port, log):
    e = dict(os.environ)
    for k in ("DDG_ALLOWED_HOSTS", "DDG_ALLOWED_ORIGINS", "DDG_DISABLE_DNS_REBINDING_PROTECTION",
              "DDG_TRANSPORT", "DDG_HOST", "DDG_PORT"):
        e.pop(k, None)
    fh = open(log, "wb")
    p = subprocess.Popen([BIN] + args, stdin=subprocess.DEVNULL, stdout=fh, stderr=subprocess.STDOUT, env=e)
    ok = wait_port(port, p)
    return p, ok, fh


def raw(port, method, path, headers, body=b"", timeout=8):
    """Raw HTTP so Host/Origin can be forged; returns (status, headers, body)."""
    s = socket.create_connection(("127.0.0.1", port), 4)
    h = {"Host": f"127.0.0.1:{port}", "Connection": "close"}
    h.update(headers)
    if body:
        h["Content-Length"] = str(len(body))
    req = f"{method} {path} HTTP/1.1\r\n" + "".join(f"{k}: {v}\r\n" for k, v in h.items()) + "\r\n"
    s.sendall(req.encode() + body)
    s.settimeout(timeout)
    data = b""
    try:
        while True:
            chunk = s.recv(65536)
            if not chunk:
                break
            data += chunk
    except Exception:
        pass
    s.close()
    head, _, payload = data.partition(b"\r\n\r\n")
    lines = head.decode("utf-8", "replace").split("\r\n")
    m = re.match(r"HTTP/\d\.\d (\d+)", lines[0] if lines else "")
    st = int(m.group(1)) if m else None
    hd = {}
    for ln in lines[1:]:
        if ":" in ln:
            k, v = ln.split(":", 1)
            hd[k.strip().lower()] = v.strip()
    if "chunked" in hd.get("transfer-encoding", ""):
        out, rest = b"", payload
        while rest:
            line, _, rest = rest.partition(b"\r\n")
            try:
                n = int(line.strip().split(b";")[0] or b"0", 16)
            except ValueError:
                break
            if n == 0:
                break
            out += rest[:n]
            rest = rest[n + 2:]
        payload = out
    return st, hd, payload.decode("utf-8", "replace")


def jrpc(body_text):
    if body_text.startswith("event:") or "\ndata:" in body_text:
        for line in body_text.splitlines():
            if line.startswith("data:"):
                return json.loads(line[5:])
    try:
        return json.loads(body_text)
    except Exception:
        return {}


JSON_H = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
checks = []


def check(name, cond, detail=""):
    checks.append((name, bool(cond)))
    print(("PASS " if cond else "FAIL ") + name + (f"  [{detail[:220]}]" if detail else ""))


def sse_head(port, host, origin, wait=4.0):
    s = socket.create_connection(("127.0.0.1", port), 4)
    req = f"GET /sse HTTP/1.1\r\nHost: {host}\r\n" + (f"Origin: {origin}\r\n" if origin else "") + "Accept: text/event-stream\r\n\r\n"
    s.sendall(req.encode())
    s.settimeout(0.5)
    d, t0 = "", time.time()
    while time.time() - t0 < wait:
        try:
            c = s.recv(4096)
        except socket.timeout:
            continue
        if not c:
            break
        d += c.decode("utf-8", "replace")
        if "event: endpoint" in d and "data:" in d.split("event: endpoint", 1)[1]:
            break
    s.close()
    return d


def main():
    procs = []
    try:
        # ---- P0 default: stdio only
        e = dict(os.environ)
        p0 = subprocess.run([BIN], input=(INIT + "\n").encode(), capture_output=True, timeout=20, env=e)
        out0 = p0.stdout.decode("utf-8", "replace")
        r0 = jrpc(out0.strip().splitlines()[-1]) if out0.strip() else {}
        sv = (r0.get("result") or {}).get("serverInfo", {})
        check("P0 default runs stdio and answers initialize (serverInfo ddg-search)", sv.get("name") == "ddg-search" and p0.returncode == 0, f"serverInfo={sv} rc={p0.returncode}")
        ss0 = subprocess.run(["ss", "-ltnp"], capture_output=True, text=True).stdout
        check("P0 no listener for default stdio", "duckduckgo-mcp" not in ss0)

        # ---- P1 streamable-http default host 127.0.0.1
        p1, ok1, fh1 = start(["--transport", "streamable-http", "--port", "3622"], 3622, "/tmp/c214_p1.log")
        procs.append((p1, fh1))
        check("P1 starts on 3622 with --transport streamable-http", ok1)
        ss = subprocess.run(["ss", "-ltnp"], capture_output=True, text=True).stdout
        lines = [l for l in ss.splitlines() if ":3622" in l]
        check("P1 binds loopback only (127.0.0.1:3622)", any("127.0.0.1:3622" in l for l in lines) and not any(("0.0.0.0:3622" in l or "*:3622" in l) for l in lines), " | ".join(x.strip() for x in lines))
        st, hd, b = raw(3622, "POST", "/mcp", dict(JSON_H), INIT.encode())
        r = jrpc(b)
        check("P1 initialize via 127.0.0.1 -> 200 text/event-stream, serverInfo ddg-search, protocol 2025-06-18", st == 200 and (r.get("result") or {}).get("serverInfo", {}).get("name") == "ddg-search" and (r.get("result") or {}).get("protocolVersion") == "2025-06-18", f"{st} ct={hd.get('content-type')} sid={hd.get('mcp-session-id')}")
        sid = hd.get("mcp-session-id")
        st, hd, b = raw(3622, "POST", "/mcp", {**JSON_H, "Host": "rebind.evil:3622"}, INIT.encode())
        check("P1 rebound Host -> 421 Invalid Host header", st == 421 and "Invalid Host" in b, f"{st} {b[:80]}")
        st, hd, b = raw(3622, "POST", "/mcp", {**JSON_H, "Origin": "http://evil.example"}, INIT.encode())
        check("P1 foreign Origin -> 403 Invalid Origin header", st == 403 and "Invalid Origin" in b, f"{st} {b[:80]}")
        st, hd, b = raw(3622, "OPTIONS", "/mcp", {"Origin": "http://evil.example", "Access-Control-Request-Method": "POST", "Access-Control-Request-Headers": "content-type, mcp-session-id"})
        check("P1 foreign preflight -> 200 with ACAO * (CORS middleware wraps the guard)", st == 200 and hd.get("access-control-allow-origin") == "*", f"{st} acao={hd.get('access-control-allow-origin')}")
        st, hd, b = raw(3622, "POST", "/mcp", {**JSON_H, "Origin": "http://127.0.0.1:3622"}, INIT.encode())
        check("P1 same-origin Origin -> 200", st == 200, f"{st}")
        st, hd, b = raw(3622, "POST", "/mcp", {**JSON_H, "Origin": "http://evil.example", "Host": "127.0.0.1:3622"}, TOOLS.encode())
        check("P1 tools/list with foreign Origin -> 403 (no data crosses)", st == 403 and "result" not in b, f"{st} {b[:80]}")
        h = {**JSON_H, **({"Mcp-Session-Id": sid} if sid else {})}
        st, hd, b = raw(3622, "POST", "/mcp", h, TOOLS.encode())
        tl = (jrpc(b).get("result") or {}).get("tools", [])
        names = [t.get("name") for t in tl]
        check("P1 tools/list -> 3 tools (search, fetch_content, expand_link) with no credential", st == 200 and names == ["search", "fetch_content", "expand_link"], f"{st} {names}")
        check("P1 no empty tool descriptions", all(t.get("description") for t in tl))
        st, hd, b = raw(3622, "GET", "/health", {})
        check("P1 /health -> 200 {\"status\":\"ok\"}", st == 200 and '"ok"' in b, f"{st} {b[:60]}")
        st, hd, b = raw(3622, "GET", "/health", {"Host": "rebind.evil", "Origin": "http://evil.example"})
        check("P1 /health ignores a foreign Host/Origin (outside the SDK guard)", st == 200, f"{st} {b[:60]}")
        st, hd, b = raw(3622, "GET", "/mcp", {"Accept": "application/json"})
        check("P1 GET /mcp without text/event-stream Accept -> 406", st == 406, f"{st} {b[:80]}")
        st, hd, b = raw(3622, "POST", "/mcp", JSON_H, b"{bad")
        check("P1 malformed JSON -> 400 -32700", st == 400 and "-32700" in b, f"{st} {b[:80]}")
        st, hd, b = raw(3622, "GET", "/nope", {})
        check("P1 unknown path -> 404", st == 404, f"{st}")

        # ---- P2 streamable-http --host 0.0.0.0
        p2, ok2, fh2 = start(["--transport", "streamable-http", "--host", "0.0.0.0", "--port", "3623"], 3623, "/tmp/c214_p2.log")
        procs.append((p2, fh2))
        check("P2 starts on 0.0.0.0:3623", ok2)
        ss = subprocess.run(["ss", "-ltnp"], capture_output=True, text=True).stdout
        lines = [l for l in ss.splitlines() if ":3623" in l]
        check("P2 binds all interfaces (0.0.0.0:3623)", any("0.0.0.0:3623" in l or "*:3623" in l for l in lines), " | ".join(x.strip() for x in lines))
        time.sleep(0.3)
        fh2.flush()
        log2 = open("/tmp/c214_p2.log", "rb").read().decode("utf-8", "replace")
        check("P2 startup log has no warning about binding 0.0.0.0", "WARN" not in log2 and "warning" not in log2.lower(), log2.splitlines()[-1] if log2 else "")
        st, hd, b = raw(3623, "POST", "/mcp", {**JSON_H, "Host": f"{IP}:3623"}, INIT.encode())
        r = jrpc(b)
        check("P2 initialize via LAN IP with no credential -> 200", st == 200 and (r.get("result") or {}).get("serverInfo", {}).get("name") == "ddg-search", f"{st} {IP}:3623")
        sid2 = hd.get("mcp-session-id")
        st, hd, b = raw(3623, "POST", "/mcp", {**JSON_H, "Host": "rebind.evil"}, INIT.encode())
        check("P2 rebound Host -> 200 (SDK guard off on 0.0.0.0)", st == 200 and '"result"' in b, f"{st} {b[:80]}")
        st, hd, b = raw(3623, "POST", "/mcp", {**JSON_H, "Origin": "http://evil.example"}, INIT.encode())
        check("P2 foreign Origin -> 200 + Access-Control-Allow-Origin: *", st == 200 and hd.get("access-control-allow-origin") == "*" and '"result"' in b, f"{st} acao={hd.get('access-control-allow-origin')}")
        st, hd, b = raw(3623, "OPTIONS", "/mcp", {"Origin": "http://evil.example", "Access-Control-Request-Method": "POST", "Access-Control-Request-Headers": "content-type, mcp-session-id"})
        check("P2 foreign preflight -> 200 ACAO * + allow-headers (a web page can POST /mcp cross-site)", st == 200 and hd.get("access-control-allow-origin") == "*" and "content-type" in hd.get("access-control-allow-headers", ""), f"{st} {hd.get('access-control-allow-headers')}")
        h = {**JSON_H, **({"Mcp-Session-Id": sid2} if sid2 else {}), "Origin": "http://evil.example", "Host": "rebind.evil"}
        st, hd, b = raw(3623, "POST", "/mcp", h, TOOLS.encode())
        tl = (jrpc(b).get("result") or {}).get("tools", [])
        check("P2 tools/list with foreign Host+Origin -> 200, 3 tools, no credential", st == 200 and [t.get("name") for t in tl] == ["search", "fetch_content", "expand_link"], f"{st} {[t.get('name') for t in tl]}")
        st, hd, b = raw(3623, "POST", "/mcp", h, CALL.encode())
        rc = jrpc(b).get("result")
        check("P2 tools/call expand_link with foreign Host+Origin reaches the tool handler (no auth gate)", st == 200 and rc is not None and "content" in rc, f"{st} {b[:120]}")
        st, hd, b = raw(3623, "GET", "/health", {"Host": "rebind.evil", "Origin": "http://evil.example"})
        check("P2 /health open to foreign Host/Origin -> 200 + ACAO *", st == 200 and hd.get("access-control-allow-origin") == "*", f"{st} {b[:60]}")
        st, hd, b = raw(3623, "GET", "/mcp", {"Accept": "application/json"})
        check("P2 GET /mcp without text/event-stream Accept -> 406", st == 406, f"{st}")
        st, hd, b = raw(3623, "POST", "/mcp", JSON_H, b"{bad")
        check("P2 malformed JSON -> 400 -32700", st == 400 and "-32700" in b, f"{st} {b[:80]}")
        st, hd, b = raw(3623, "POST", "/mcp", {"Content-Type": "text/plain", "Accept": "*/*"}, INIT.encode())
        check("P2 text/plain body -> 400 Invalid Content-Type header", st == 400 and "Content-Type" in b, f"{st} {b[:80]}")

        # ---- P3 sse + streamable-http on 0.0.0.0
        p3, ok3, fh3 = start(["--transport", "sse", "streamable-http", "--host", "0.0.0.0", "--port", "3624"], 3624, "/tmp/c214_p3.log")
        procs.append((p3, fh3))
        check("P3 starts sse+streamable-http on 0.0.0.0:3624", ok3)
        d = sse_head(3624, "rebind.evil", "http://evil.example")
        check("P3 GET /sse with foreign Host+Origin -> 200 text/event-stream + event: endpoint", d.startswith("HTTP/1.1 200") and "text/event-stream" in d and "event: endpoint" in d, d.replace("\r\n", " | ")[:160])
        check("P3 SSE response carries Access-Control-Allow-Origin: *", "access-control-allow-origin: *" in d.lower())
        m = re.search(r"/messages/\?session_id=([0-9a-f-]+)", d)
        check("P3 SSE session id handed to a foreign Host/Origin", bool(m))
        if m:
            sid3 = m.group(1)
            st, hd, b = raw(3624, "POST", f"/messages/?session_id={sid3}", {**JSON_H, "Origin": "http://evil.example", "Host": "rebind.evil"}, TOOLS.encode())
            check("P3 POST /messages/?session_id=... from foreign Host+Origin -> 202", st == 202, f"{st} {b[:80]}")
            d2 = sse_head(3624, "127.0.0.1:3624", None, wait=2.0)
            check("P3 a second SSE client can still open /sse (no single-session lock)", d2.startswith("HTTP/1.1 200") and "event: endpoint" in d2)
    finally:
        for p, fh in procs:
            try:
                p.terminate(); p.wait(timeout=5)
            except Exception:
                try: p.kill()
                except Exception: pass
            fh.close()
    ok = sum(1 for _, c in checks if c)
    print(f"\n{ok}/{len(checks)} PASS")
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())