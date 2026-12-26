import subprocess, time, json, os, signal, re
env=dict(os.environ); env.update({"OUTLINE_API_URL":"http://127.0.0.1:9","OUTLINE_API_KEY":"dummy"})
p=subprocess.Popen(["npx","-y","outline-mcp-server"],stdin=subprocess.DEVNULL,stdout=open('/tmp/outline_srv2.log','w'),stderr=subprocess.STDOUT,start_new_session=True,env=env)
time.sleep(6)
try:
    u="http://127.0.0.1:6060/mcp"
    H=["content-type: application/json","accept: application/json, text/event-stream"]
    init={"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"mcpsmelt","version":"0.1.0"}}}
    out=subprocess.run(["curl","-s","-i","--max-time","8","-X","POST",u]+sum([["-H",h] for h in H],[])+["--data-binary",json.dumps(init)],capture_output=True,text=True).stdout.replace("\r\n","\n")
    head,_,body=out.partition("\n\n")
    sid=re.search(r"mcp-session-id:\s*(\S+)",head,re.I)
    print("sid", bool(sid))
    H2=H+(["mcp-session-id: "+sid.group(1)] if sid else [])
    # notification initialized
    subprocess.run(["curl","-s","--max-time","8","-X","POST",u]+sum([["-H",h] for h in H2],[])+["--data-binary",json.dumps({"jsonrpc":"2.0","method":"notifications/initialized"})],capture_output=True,text=True)
    tl={"jsonrpc":"2.0","id":2,"method":"tools/list"}
    out2=subprocess.run(["curl","-s","--max-time","10","-X","POST",u]+sum([["-H",h] for h in H2],[])+["--data-binary",json.dumps(tl)],capture_output=True,text=True).stdout
    m=re.search(r'"name":"([^"]+)"',out2)
    try:
        j=json.loads(out2[out2.index("{"):]) if '"result"' in out2 else None
    except Exception: j=None
    if j is None:
        # SSE form
        for line in out2.splitlines():
            if line.startswith("data:"): j=json.loads(line[5:])
    if j and 'result' in j:
        tools=j['result']['tools']; print(len(tools), [t['name'] for t in tools][:12])
    else:
        print(out2[:300])
finally:
    os.killpg(p.pid, signal.SIGTERM)
