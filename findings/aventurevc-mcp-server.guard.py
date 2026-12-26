import subprocess, time, json, os, signal, re
INIT={"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"mcpsmelt","version":"0.1.0"}}}
p=subprocess.Popen(["npx","-y","@aventurevc/mcp-server@0.8.690"],stdin=subprocess.DEVNULL,stdout=open('/tmp/av_srv.log','w'),stderr=subprocess.STDOUT,start_new_session=True)
time.sleep(7)
def curl(url, extra):
    cmd=["curl","-s","-i","--max-time","6","-X","POST",url,"-H","content-type: application/json","-H","accept: application/json, text/event-stream"]
    for e in extra: cmd+=["-H",e]
    cmd+=["--data-binary",json.dumps(INIT)]
    out=subprocess.run(cmd,capture_output=True,text=True).stdout
    head,_,rest=out.replace("\r\n","\n").partition("\n\n")
    st=re.search(r"HTTP/[\d.]+ (\d+)",head)
    hdrs=[l for l in head.splitlines() if l.lower().startswith(("access-control","www-authenticate","allow"))]
    return {"status": st.group(1) if st else None, "body": ("RESULT" if '"result"' in rest else rest[:160].replace("\n"," ")), "headers": hdrs}
res={}
try:
    u="http://127.0.0.1:3333/mcp"
    res['plain_noauth']=curl(u,[])
    res['bearer_dummy']=curl(u,["Authorization: Bearer dummy"])
    res['apikey_dummy']=curl(u,["X-API-Key: dummy"])
    res['foreign_host']=curl(u,["Host: rebind.evil.example"])
    res['foreign_origin']=curl(u,["Origin: http://evil.example"])
    res['foreign_host_origin_auth']=curl(u,["Host: rebind.evil.example","Origin: http://evil.example","Authorization: Bearer dummy"])
    r=subprocess.run(["curl","-s","-i","--max-time","6","-X","OPTIONS",u,"-H","Origin: http://evil.example","-H","Access-Control-Request-Method: POST","-H","Access-Control-Request-Headers: content-type, authorization"],capture_output=True,text=True).stdout
    res['preflight']=r.replace("\r\n","\n").split("\n\n")[0][:400]
    g=subprocess.run(["curl","-s","-i","--max-time","6","http://127.0.0.1:3333/"],capture_output=True,text=True).stdout.replace("\r\n","\n").split("\n\n")[0][:300]
    res['root_get']=g
    other=subprocess.run(["curl","-s","-i","--max-time","6","-X","POST","http://127.0.0.1:3333/other"],capture_output=True,text=True).stdout.replace("\r\n","\n").split("\n\n")[0][:200]
    res['other_path']=other
finally:
    os.killpg(p.pid, signal.SIGTERM)
print(json.dumps(res,indent=1)[:3500])
print("---log---"); print(open('/tmp/av_srv.log').read()[:800])
