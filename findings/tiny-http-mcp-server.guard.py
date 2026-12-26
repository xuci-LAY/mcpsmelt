import subprocess, time, json, os, signal
INIT={"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"mcpsmelt","version":"0.1.0"}}}
PKG="tiny-http-mcp-server@0.1.142"
def run(label, method, extra_headers, body=True, path="/mcp", host_port="127.0.0.1:3000"):
    p=subprocess.Popen(["npx","-y",PKG],stdin=subprocess.DEVNULL,stdout=open(f'/tmp/th_{label}.log','w'),stderr=subprocess.STDOUT,preexec_fn=os.setsid)
    time.sleep(4)
    cmd=["curl","-s","-i","--max-time","6","-X",method,f"http://{host_port}{path}"]
    for h in extra_headers: cmd+=["-H",h]
    if body: cmd+=["-H","content-type: application/json","-H","accept: application/json, text/event-stream","--data-binary",json.dumps(INIT)]
    r=subprocess.run(cmd,capture_output=True,text=True)
    time.sleep(0.8)
    rc=p.poll()
    raw=r.stdout.replace("\r\n","\n")
    head=raw.split("\n\n")[0]
    first=head.splitlines()[0] if head else "(no response)"
    hdrs=[l for l in head.splitlines()[1:] if l.lower().startswith(("access-control","www-authenticate","allow","content-type"))]
    rest=raw.partition("\n\n")[2][:110].replace("\n"," ")
    try: os.killpg(p.pid, signal.SIGTERM)
    except Exception: pass
    try: os.killpg(p.pid, signal.SIGKILL)
    except Exception: pass
    log=open(f'/tmp/th_{label}.log').read()
    err=next((l.strip() for l in log.splitlines() if "Error" in l or "error" in l.lower()), "")
    print(f"[{label}] {first} | hdrs: {'; '.join(hdrs) or '-'} | body: {rest or '-'} | server_exited: {rc} | log_err: {err[:90] or '-'}")
    time.sleep(0.6)
run("plain", "POST", [])
run("local_origin", "POST", ["Origin: http://localhost:8080"])
run("local127_origin", "POST", ["Origin: http://127.0.0.1:9999"])
run("foreign_origin", "POST", ["Origin: http://evil.example"])
run("foreign_host", "POST", ["Host: rebind.evil.example"])
run("foreign_host_origin", "POST", ["Host: rebind.evil.example","Origin: http://rebind.evil.example"])
run("preflight_foreign", "OPTIONS", ["Origin: http://evil.example","Access-Control-Request-Method: POST","Access-Control-Request-Headers: content-type"], body=False)
run("preflight_local", "OPTIONS", ["Origin: http://localhost:8080","Access-Control-Request-Method: POST","Access-Control-Request-Headers: content-type"], body=False)
run("get_mcp_foreign", "GET", ["Origin: http://evil.example"], body=False)
run("nonloopback_iface", "POST", [], host_port="169.254.114.213:3000")