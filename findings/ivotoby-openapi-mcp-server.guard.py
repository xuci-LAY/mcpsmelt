import subprocess, time, json, os, signal, re
INIT={"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"mcpsmelt","version":"0.1.0"}}}
def run(label, method, extra_headers, body=True, path="/mcp"):
    p=subprocess.Popen(["npx","-y","@ivotoby/openapi-mcp-server@1.18.0","--transport","http","--port","3459","--openapi-spec","/tmp/iv/spec.json","--api-base-url","http://127.0.0.1:9"],stdin=subprocess.DEVNULL,stdout=open(f'/tmp/iv_{label}.log','w'),stderr=subprocess.STDOUT,start_new_session=True)
    time.sleep(7)
    cmd=["curl","-s","-i","--max-time","6","-X",method,f"http://127.0.0.1:3459{path}"]
    for h in extra_headers: cmd+=["-H",h]
    if body: cmd+=["-H","content-type: application/json","-H","accept: application/json, text/event-stream","--data-binary",json.dumps(INIT)]
    r=subprocess.run(cmd,capture_output=True,text=True)
    time.sleep(1.5)
    rc=p.poll()
    first=r.stdout.replace("\r\n","\n").split("\n\n")[0][:300]
    rest=r.stdout.replace("\r\n","\n").partition("\n\n")[2][:120].replace("\n"," ")
    try: os.killpg(p.pid, signal.SIGTERM)
    except Exception: pass
    log=open(f'/tmp/iv_{label}.log').read()
    crash="ERR_HTTP_HEADERS_SENT" in log
    crash_first=next((l.strip() for l in log.splitlines() if "Error" in l), "")
    print(f"[{label}] resp: {first.splitlines()[0] if first else '(no response)'} | body: {rest} | server_exited: {rc} | crash: {crash} {crash_first[:90]}")
run("plain", "POST", [])
run("local_origin", "POST", ["Origin: http://localhost:8080"])
run("local127_origin", "POST", ["Origin: http://127.0.0.1:9999"])
run("foreign_origin", "POST", ["Origin: http://evil.example"])
run("foreign_host", "POST", ["Host: rebind.evil.example"])
run("foreign_host_origin", "POST", ["Host: rebind.evil.example","Origin: http://rebind.evil.example"])
run("preflight_foreign", "OPTIONS", ["Origin: http://evil.example","Access-Control-Request-Method: POST","Access-Control-Request-Headers: content-type"], body=False)
run("preflight_local", "OPTIONS", ["Origin: http://localhost:8080","Access-Control-Request-Method: POST","Access-Control-Request-Headers: content-type"], body=False)
run("get_health_foreign", "GET", ["Origin: http://evil.example"], body=False, path="/health")
