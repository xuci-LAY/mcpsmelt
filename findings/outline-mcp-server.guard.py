import subprocess, time, json, os, signal, re
INIT={"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"mcpsmelt","version":"0.1.0"}}}
def start(env_extra):
    env=dict(os.environ); env.update(env_extra)
    p=subprocess.Popen(["npx","-y","outline-mcp-server"],stdin=subprocess.DEVNULL,stdout=open('/tmp/outline_srv.log','w'),stderr=subprocess.STDOUT,start_new_session=True,env=env)
    return p
def curl(url, extra):
    cmd=["curl","-s","-i","--max-time","6","-X","POST",url,"-H","content-type: application/json","-H","accept: application/json, text/event-stream"]
    for e in extra: cmd+=["-H",e]
    cmd+=["--data-binary",json.dumps(INIT)]
    out=subprocess.run(cmd,capture_output=True,text=True).stdout
    head,_,rest=out.replace("\r\n","\n").partition("\n\n")
    st=re.search(r"HTTP/[\d.]+ (\d+)",head)
    acao=[l for l in head.splitlines() if l.lower().startswith("access-control")]
    return (st.group(1) if st else None), ("RESULT" if '"result"' in rest else rest[:120].replace("\n"," ")), acao
res={}
# phase 1: with dummy env key
p=start({"OUTLINE_API_URL":"http://127.0.0.1:9","OUTLINE_API_KEY":"dummy"}); time.sleep(6)
try:
    u="http://127.0.0.1:6060/mcp"
    res['plain']=curl(u,[])
    res['foreign_host']=curl(u,["Host: rebind.evil.example"])
    res['foreign_origin']=curl(u,["Origin: http://evil.example"])
    res['foreign_host_origin']=curl(u,["Host: rebind.evil.example","Origin: http://evil.example"])
    res['preflight']=subprocess.run(["curl","-s","-i","--max-time","6","-X","OPTIONS",u,"-H","Origin: http://evil.example","-H","Access-Control-Request-Method: POST","-H","Access-Control-Request-Headers: content-type"],capture_output=True,text=True).stdout.replace("\r\n","\n").split("\n\n")[0][:400]
finally:
    os.killpg(p.pid, signal.SIGTERM)
time.sleep(2)
# phase 2: no OUTLINE_API_KEY at all
p=start({"OUTLINE_API_URL":"http://127.0.0.1:9","OUTLINE_API_KEY":""}); time.sleep(6)
try:
    u="http://127.0.0.1:6060/mcp"
    res['nokey_plain']=curl(u,[])
finally:
    os.killpg(p.pid, signal.SIGTERM)
print(json.dumps(res,indent=1)[:3000])
