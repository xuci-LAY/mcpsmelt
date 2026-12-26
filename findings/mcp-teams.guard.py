import subprocess, time, json, os, signal, socket, base64, shlex

INIT = {"jsonrpc": "2.0", "id": 1, "method": "initialize",
        "params": {"protocolVersion": "2025-06-18", "capabilities": {},
                   "clientInfo": {"name": "mcpsmelt", "version": "0.1.0"}}}
PKG = "mcp-teams@0.4.0"
PORT = 47393


def ws_upgrade(label, headers, send_hello=False, host_port=f"127.0.0.1:{PORT}"):
    p = subprocess.Popen(["npx", "-y", PKG], stdin=subprocess.PIPE, stdout=open(f"/tmp/mt_{label}.log", "w"),
                         stderr=subprocess.STDOUT, text=True, start_new_session=True)
    time.sleep(3.5)
    try:
        p.stdin.write(json.dumps(INIT) + "\n"); p.stdin.flush()
    except Exception:
        pass
    time.sleep(1.0)
    key = base64.b64encode(os.urandom(16)).decode()
    h = f"GET / HTTP/1.1\r\nHost: {host_port}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n" \
        f"Sec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n"
    for k, v in headers.items():
        h += f"{k}: {v}\r\n"
    h += "\r\n"
    resp = b""
    try:
        s = socket.create_connection((host_port.split(":")[0], int(host_port.split(":")[1])), timeout=5)
        s.sendall(h.encode())
        s.settimeout(2.0)
        while b"\r\n\r\n" not in resp:
            chunk = s.recv(4096)
            if not chunk:
                break
            resp += chunk
        first = resp.split(b"\r\n")[0].decode("latin-1")
        hdr = resp.split(b"\r\n\r\n")[0].decode("latin-1")
        body = resp.split(b"\r\n\r\n", 1)[1][:120] if b"\r\n\r\n" in resp else b""
        # read any immediate server frame
        if first.endswith("101 Switching Protocols") and len(resp.split(b"\r\n\r\n", 1)[1]) == 0:
            try:
                more = s.recv(4096)
                body += more[:120]
            except Exception:
                pass
        hello_resp = ""
        if send_hello and first.endswith("101 Switching Protocols"):
            payload = json.dumps({"type": "hello"}).encode()
            mask = os.urandom(4)
            frame = bytes([0x81, 0x80 | len(payload)]) + mask + bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
            s.sendall(frame)
            try:
                r = s.recv(4096)
                hello_resp = r[:200].decode("latin-1", "replace").replace("\r", "\\r").replace("\n", "\\n")
            except Exception as e:
                hello_resp = f"(no reply: {type(e).__name__})"
        s.close()
    except Exception as e:
        first = f"(connect error: {type(e).__name__})"
        hdr = ""
        body = b""
        hello_resp = ""
    try:
        rc = p.poll()
    except Exception:
        rc = None
    try:
        os.killpg(p.pid, signal.SIGTERM)
    except Exception:
        pass
    try:
        os.killpg(p.pid, signal.SIGKILL)
    except Exception:
        pass
    log = open(f"/tmp/mt_{label}.log").read()
    err = next((l.strip() for l in log.splitlines() if "Error" in l or "error" in l.lower()), "")
    print(f"[{label}] {first} | hdrs: {'; '.join(l for l in hdr.splitlines()[1:] if l.lower().startswith(('upgrade','sec-websocket','connection')))[:120] or '-'} | body: {body[:110].decode('latin-1','replace').strip() or '-'} | hello: {hello_resp[:120] or '-'} | server_exited: {rc} | log_err: {err[:90] or '-'}")
    time.sleep(0.5)


ws_upgrade("ws_no_origin", {})
ws_upgrade("ws_origin_localhost", {"Origin": "http://localhost:8080"})
ws_upgrade("ws_origin_http_evil", {"Origin": "http://evil.example"})
ws_upgrade("ws_origin_https_evil", {"Origin": "https://evil.example"})
ws_upgrade("ws_origin_chrome_ext", {"Origin": "chrome-extension://abcdefghijklmnopabcdefghijklmnop"})
ws_upgrade("ws_host_rebind_origin", {"Host": "rebind.evil.example:47393", "Origin": "http://rebind.evil.example"})
ws_upgrade("ws_no_origin_host_rebind", {"Host": "rebind.evil.example:47393"})
ws_upgrade("ws_no_origin_hello", {}, send_hello=True)
ws_upgrade("ws_ext_origin_hello", {"Origin": "chrome-extension://abcdefghijklmnopabcdefghijklmnop"}, send_hello=True)
ws_upgrade("nonloopback_iface", {}, host_port="169.254.114.213:47393")
# plain HTTP GET without Upgrade headers on a live server
p = subprocess.Popen(["npx", "-y", PKG], stdin=subprocess.PIPE, stdout=open("/tmp/mt_plain.log", "w"), stderr=subprocess.STDOUT, text=True, start_new_session=True)
time.sleep(3.5)
p.stdin.write(json.dumps(INIT) + "\n"); p.stdin.flush()
time.sleep(0.8)
r = subprocess.run(["curl", "-s", "-i", "--max-time", "5", f"http://127.0.0.1:{PORT}/"], capture_output=True, text=True)
raw = r.stdout.replace("\r\n", "\n")
print(f"[plain_http_get] {(raw.splitlines()[0] if raw else '(no response)')} | body: {raw.partition(chr(10)+chr(10))[2][:110].replace(chr(10),' ') or '-'}")
try:
    os.killpg(p.pid, signal.SIGTERM)
except Exception:
    pass
try:
    os.killpg(p.pid, signal.SIGKILL)
except Exception:
    pass