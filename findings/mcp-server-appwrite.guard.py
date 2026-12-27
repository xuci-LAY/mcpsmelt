#!/usr/bin/env python3
"""Reproduce the mcp-server-appwrite 3.2.3 HTTP transport probe (2026-12-27).

Install:  uv venv /tmp/c207/v && uv pip install --python /tmp/c207/v/bin/python mcp-server-appwrite
Run:      python3 findings/mcp-server-appwrite.guard.py
Env:      APPWRITE_MCP_BIN (default /tmp/c207/v/bin/mcp-server-appwrite), PORT (default 3580)
"""
import os, socket, subprocess, sys, time, urllib.request, urllib.error

BIN = os.environ.get("APPWRITE_MCP_BIN", "/tmp/c207/v/bin/mcp-server-appwrite")
PORT = int(os.environ.get("PORT", "3580"))


def req(method, path, headers=None, body=None, timeout=4):
    r = urllib.request.Request(f"http://127.0.0.1:{PORT}{path}", method=method,
                               headers=headers or {}, data=body)
    try:
        with urllib.request.urlopen(r, timeout=timeout) as resp:
            return resp.status, dict(resp.headers), resp.read(400).decode("utf8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers), e.read(400).decode("utf8", "replace")
    except Exception as ex:  # connection refused etc.
        return None, {}, repr(ex)


def wait_port(secs=8):
    end = time.time() + secs
    while time.time() < end:
        s = socket.socket()
        s.settimeout(0.4)
        try:
            s.connect(("127.0.0.1", PORT)); s.close(); return True
        except OSError:
            time.sleep(0.2)
        finally:
            s.close()
    return False


def main():
    p = subprocess.Popen([BIN, "--transport", "http", "--port", str(PORT)],
                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    try:
        print("started:", wait_port())
        out = subprocess.run(["ss", "-ltnp"], capture_output=True, text=True).stdout
        print("ss:", [l.strip() for l in out.splitlines() if f":{PORT}" in l])
        init = (b'{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18",'
                b'"capabilities":{},"clientInfo":{"name":"probe","version":"0"}}}')
        h = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
        for label, m, path, hd, bd in [
            ("GET /", "GET", "/", None, None),
            ("GET /mcp", "GET", "/mcp", None, None),
            ("POST /mcp no auth", "POST", "/mcp", h, init),
            ("POST /mcp Host rebind", "POST", "/mcp", {**h, "Host": "evil.example"}, init),
            ("OPTIONS preflight evil Origin", "OPTIONS", "/mcp",
             {"Origin": "https://evil.example", "Access-Control-Request-Method": "POST",
              "Access-Control-Request-Headers": "authorization,content-type"}, None),
            ("GET oauth-protected-resource", "GET", "/.well-known/oauth-protected-resource/mcp", None, None),
        ]:
            st, hd2, body = req(m, path, hd, bd)
            low = {k.lower(): v for k, v in hd2.items()}
            print(f"[{label}] status={st} acao={low.get('access-control-allow-origin')} "
                  f"www-auth={'yes' if 'www-authenticate' in low else 'no'} body={body[:260]!r}")
    finally:
        p.terminate()
        try:
            print("log:", p.communicate(timeout=3)[0].strip()[:300])
        except Exception:
            p.kill()


if __name__ == "__main__":
    main()
