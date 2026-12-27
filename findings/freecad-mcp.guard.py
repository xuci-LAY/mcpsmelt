#!/usr/bin/env python3
"""freecad-mcp 0.1.35 transport guard reproducer (ports 3581-3584).

Install: uv venv /tmp/c208/v && uv pip install --python /tmp/c208/v/bin/python freecad-mcp
Run:     /tmp/c208/v/bin/python findings/freecad-mcp.guard.py
         FREECAD_MCP_BIN=/path/to/freecad-mcp ...  to override the binary
Expected: PROBE 1 default 127.0.0.1, Host rebind 421, Origin evil 403, initialize 200;
          PROBE 2 rc=2 refuse non-loopback without token; PROBE 3 401 / 421 / 403 with token;
          PROBE 4 warning + 421 on LAN Host; PROBE 5 SSE on 127.0.0.1.
"""
import os as _os
_os.environ.setdefault("FREECAD_MCP_BIN","/tmp/c207/v/bin/freecad-mcp")

##### PROBE PART A #####
import subprocess,time,socket,urllib.request,urllib.error,json,os,re
BIN=os.environ.get("FREECAD_MCP_BIN","/tmp/c207/v/bin/freecad-mcp")
IP="169.254.119.204"
def http(method,url,headers=None,body=None,timeout=8):
    r=urllib.request.Request(url,method=method,data=body,headers=headers or {})
    try:
        with urllib.request.urlopen(r,timeout=timeout) as resp: return resp.status,dict(resp.headers),resp.read().decode('utf-8','replace')
    except urllib.error.HTTPError as e: return e.code,dict(e.headers),e.read().decode('utf-8','replace')
    except Exception as e: return "ERR",{},str(e)[:120]
INIT=json.dumps({"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-03-26","capabilities":{},"clientInfo":{"name":"assay","version":"1"}}}).encode()
HACC={"Content-Type":"application/json","Accept":"application/json, text/event-stream"}
OUT=[]
def log(*a):
    s=" ".join(str(x) for x in a); print(s); OUT.append(s)
def start(args,port):
    p=subprocess.Popen([BIN]+args,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
    for _ in range(25):
        time.sleep(0.4)
        try: socket.create_connection(("127.0.0.1",port),timeout=0.3).close(); return p,True
        except Exception:
            if p.poll() is not None: return p,False
    return p,False
# A: loopback tools/list full + tools/call attempt w/o FreeCAD
p,ok=start(["--transport","streamable-http","--listen-port","3581"],3581)
log("A started",ok)
s,h,b=http("POST","http://127.0.0.1:3581/mcp",{**HACC,"Host":"127.0.0.1:3581"},INIT)
sid=h.get("mcp-session-id"); log("init",s,sid is not None)
hh={**HACC,"Host":"127.0.0.1:3581","Mcp-Session-Id":sid,"Mcp-Protocol-Version":"2025-03-26"}
http("POST","http://127.0.0.1:3581/mcp",hh,json.dumps({"jsonrpc":"2.0","method":"notifications/initialized"}).encode())
s,h,b=http("POST","http://127.0.0.1:3581/mcp",hh,json.dumps({"jsonrpc":"2.0","id":2,"method":"tools/list"}).encode())
names=sorted(set(re.findall(r'\\?"name\\?":\\?"([a-z_0-9]+)\\?"',b)))
log("tools/list status",s,"len",len(b),"names",len(names),names)
# even Origin matching allowed? Origin http://127.0.0.1:3581 should be OK
s,h,b=http("POST","http://127.0.0.1:3581/mcp",{**hh,"Origin":"http://127.0.0.1:3581"},json.dumps({"jsonrpc":"2.0","id":3,"method":"tools/list"}).encode())
log("origin allowed local:",s)
p.terminate(); p.wait(3)
# B: 0.0.0.0 + token + --allowed-host
p,ok=start(["--transport","streamable-http","--listen-host","0.0.0.0","--listen-port","3582","--listen-token","demo","--allowed-host",f"{IP}:3582"],3582)
log("B started",ok, "ss",[l.split()[3] for l in subprocess.check_output(["ss","-ltn"],text=True).splitlines() if ":3582" in l])
s,h,b=http("POST",f"http://{IP}:3582/mcp",{**HACC,"Host":f"{IP}:3582"},INIT); log("B no auth Host=IP:",s,b[:40])
s,h,b=http("POST",f"http://{IP}:3582/mcp",{**HACC,"Authorization":"Bearer demo","Host":f"{IP}:3582"},INIT); log("B token Host=IP:",s,h.get("mcp-session-id") is not None)
s,h,b=http("POST",f"http://{IP}:3582/mcp",{**HACC,"Authorization":"Bearer demo","Host":f"{IP}:3582","Origin":"http://evil.example"},INIT); log("B token Host=IP Origin evil:",s)
s,h,b=http("POST",f"http://{IP}:3582/mcp",{**HACC,"Authorization":"Bearer demo","Host":f"{IP}:3582","Origin":f"http://{IP}:3582"},INIT); log("B token Host=IP Origin same-origin:",s)
s,h,b=http("POST",f"http://{IP}:3582/mcp",{**HACC,"Authorization":"Bearer wrong","Host":f"{IP}:3582"},INIT); log("B wrong token:",s)
p.terminate(); p.wait(3)
# C: SSE transport on loopback
p,ok=start(["--transport","sse","--listen-port","3584"],3584)
log("C sse started",ok,"ss",[l.split()[3] for l in subprocess.check_output(["ss","-ltn"],text=True).splitlines() if ":3584" in l])
s,h,b=http("GET","http://127.0.0.1:3584/sse",{"Host":"127.0.0.1:3584"},timeout=3); log("C GET /sse:",s,b[:60])
open("/tmp/c208/probe2_out.txt","w").write("\n".join(OUT))
try: p.terminate(); p.wait(3)
except Exception: pass

##### PROBE PART B (orig) #####
import subprocess, time, socket, urllib.request, urllib.error, json, os, sys, re
BIN=os.environ.get("FREECAD_MCP_BIN","/tmp/c207/v/bin/freecad-mcp")
IP=[l for l in subprocess.check_output(["hostname","-I"],text=True).split() if not l.startswith("127.")][0]
def http(method,url,headers=None,body=None,timeout=5):
    r=urllib.request.Request(url,method=method,data=body,headers=headers or {})
    try:
        with urllib.request.urlopen(r,timeout=timeout) as resp:
            return resp.status, dict(resp.headers), resp.read()[:300].decode('utf-8','replace')
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers), e.read()[:300].decode('utf-8','replace')
    except Exception as e:
        return "ERR", {}, str(e)[:120]
def start(args,port,env=None):
    e=os.environ.copy(); e.update(env or {})
    p=subprocess.Popen([BIN]+args,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,env=e)
    for _ in range(25):
        time.sleep(0.4)
        try:
            socket.create_connection(("127.0.0.1",port),timeout=0.3).close(); return p,True
        except Exception:
            if p.poll() is not None: return p,False
    return p,False
def stop(p):
    p.terminate()
    try: p.wait(3)
    except Exception: p.kill()
OUT=[]
def log(*a):
    s=" ".join(str(x) for x in a); print(s); OUT.append(s)
INIT=json.dumps({"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-03-26","capabilities":{},"clientInfo":{"name":"assay","version":"1"}}}).encode()
HACC={"Content-Type":"application/json","Accept":"application/json, text/event-stream"}

# ---- 1 default loopback
p,ok=start(["--transport","streamable-http","--listen-port","3581"],3581)
log("== 1 default: started",ok)
log("ss:",[l.split()[3] for l in subprocess.check_output(["ss","-ltn"],text=True).splitlines() if ":3581" in l])
log("GET / ", http("GET","http://127.0.0.1:3581/")[:1:1]+ (http("GET","http://127.0.0.1:3581/")[0],))
log("init plain", http("POST","http://127.0.0.1:3581/mcp",dict(HACC),"{}")[:1], http("POST","http://127.0.0.1:3581/mcp",dict(HACC),"{}")[0])
s,h,b=http("POST","http://127.0.0.1:3581/mcp",{**HACC,"Host":"rebind.evil:3581"},INIT); log("init Host evil (no Origin):",s,b[:120])
s,h,b=http("POST","http://127.0.0.1:3581/mcp",{**HACC,"Origin":"http://evil.example"},INIT); log("init Origin evil:",s,b[:120])
s,h,b=http("POST","http://127.0.0.1:3581/mcp",{**HACC,"Host":"127.0.0.1:3581"},INIT); log("init proper:",s,h.get("mcp-session-id"),b[:160].replace("\n"," "))
sid=h.get("mcp-session-id")
hh={**HACC,"Host":"127.0.0.1:3581","Mcp-Session-Id":sid or "","Mcp-Protocol-Version":"2025-03-26"}
http("POST","http://127.0.0.1:3581/mcp",hh,json.dumps({"jsonrpc":"2.0","method":"notifications/initialized"}).encode())
s,h,b=http("POST","http://127.0.0.1:3581/mcp",hh,json.dumps({"jsonrpc":"2.0","id":2,"method":"tools/list"}).encode())
names=re.findall(r'"name":"([^"]+)"',b); log("tools/list:",s,"count",len(names),names[:30])
stop(p)

# ---- 2 0.0.0.0 without token -> expect refusal
r=subprocess.run([BIN,"--transport","streamable-http","--listen-host","0.0.0.0","--listen-port","3582"],capture_output=True,text=True,timeout=20)
log("== 2 0.0.0.0 no token rc",r.returncode,"|",(r.stderr+r.stdout).strip().splitlines()[-1][:220] if (r.stderr+r.stdout).strip() else "")
log("ss 3582:",[l for l in subprocess.check_output(["ss","-ltn"],text=True).splitlines() if ":3582" in l])

# ---- 3 0.0.0.0 + token
p,ok=start(["--transport","streamable-http","--listen-host","0.0.0.0","--listen-port","3582","--listen-token","demo"],3582)
log("== 3 0.0.0.0+token started",ok)
log("ss:",[l.split()[3] for l in subprocess.check_output(["ss","-ltn"],text=True).splitlines() if ":3582" in l])
s,h,b=http("POST",f"http://{IP}:3582/mcp",HACC,INIT); log("from LAN IP no auth Host=IP:",s,h.get("www-authenticate"),b[:80])
s,h,b=http("POST","http://127.0.0.1:3582/mcp",HACC,INIT); log("no auth Host=127:",s,b[:60])
s,h,b=http("POST","http://127.0.0.1:3582/mcp",{**HACC,"Authorization":"Bearer demo","Host":"rebind.evil:3582"},INIT); log("token+Host evil:",s,b[:100])
s,h,b=http("POST","http://127.0.0.1:3582/mcp",{**HACC,"Authorization":"Bearer demo","Origin":"http://evil.example"},INIT); log("token+Origin evil:",s,b[:100])
s,h,b=http("POST","http://127.0.0.1:3582/mcp",{**HACC,"Authorization":"Bearer demo","Host":"127.0.0.1:3582"},INIT); log("token proper Host 127:",s,h.get("mcp-session-id"),b[:120].replace("\n"," "))
s,h,b=http("POST",f"http://{IP}:3582/mcp",{**HACC,"Authorization":"Bearer demo","Host":f"{IP}:3582"},INIT); log("token Host=LAN IP:",s,b[:120])
s,h,b=http("GET",f"http://{IP}:3582/mcp",{"Authorization":"Bearer demo","Host":f"{IP}:3582"}); log("GET LAN:",s,b[:80])
stop(p)

# ---- 4 allow-insecure-remote on 0.0.0.0
p,ok=start(["--transport","streamable-http","--listen-host","0.0.0.0","--listen-port","3583","--allow-insecure-remote"],3583)
log("== 4 insecure-remote started",ok)
log("ss:",[l.split()[3] for l in subprocess.check_output(["ss","-ltn"],text=True).splitlines() if ":3583" in l])
s,h,b=http("POST","http://127.0.0.1:3583/mcp",HACC,INIT); log("loopback Host=127:",s,b[:100].replace("\n"," "))
s,h,b=http("POST",f"http://{IP}:3583/mcp",{**HACC,"Host":f"{IP}:3583"},INIT); log("Host=LAN IP:",s,b[:100])
p.terminate(); time.sleep(1.2)
out=(p.stdout.read() or "")
log("log lines:", [l for l in out.splitlines() if "WARNING" in l or "NO token" in l or "Uvicorn" in l][:4])
try: p.kill()
except Exception: pass
open("/tmp/c208/probe_out.txt","w").write("\n".join(OUT))
