"""Run mcpsmelt against one or more MCP servers and write a reproducible record.

usage:
    python3 run.py --name filesystem --cmd "npx -y @modelcontextprotocol/server-filesystem /tmp/mcpsmelt/sandbox/root"
    python3 run.py --servers servers.json
"""
from __future__ import annotations

import argparse
import json
import os
import shlex
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from client import McpError, StdioClient  # noqa: E402
from probes import Sandbox, run_all  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))


def audit(name, cmd, timeout=90):
    os.makedirs(os.path.join(HERE, "findings"), exist_ok=True)
    sb = Sandbox(os.path.join("/tmp/mcpsmelt/sandbox", name))
    # servers that take the root as an argv element need the per-server root
    cmd = cmd.replace("{root}", sb.root)
    client = StdioClient(cmd, env=sb.env(), timeout=timeout).start()
    rec = {"name": name, "cmd": cmd, "started": time.strftime("%Y-%m-%dT%H:%M:%SZ",
                                                             time.gmtime()),
           "ok": False, "findings": [], "tools": []}
    try:
        init = client.initialize()
        rec["server"] = init.get("serverInfo", {})
        rec["protocol_version"] = init.get("protocolVersion")
        tools = client.list_tools()
        rec["tools"] = [{"name": t.get("name"), "description": (t.get("description") or "")[:400]}
                        for t in tools]
        rec["ok"] = True
        rec["findings"] = run_all(client, tools, sb)
    except McpError as e:
        rec["error"] = str(e)
        rec["stderr_tail"] = client.stderr[-10:]
    except Exception as e:  # noqa: BLE001
        rec["error"] = f"{type(e).__name__}: {e}"
        rec["stderr_tail"] = client.stderr[-10:]
    finally:
        rec["alive_at_end"] = client.alive()
        rec["stderr_tail"] = client.stderr[-10:]
        with open(os.path.join(HERE, "findings", f"{name}.raw.jsonl"), "w") as f:
            for direction, line in client.raw:
                f.write(json.dumps({"dir": direction, "line": line}, ensure_ascii=False) + "\n")
        client.close()
    return rec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--name")
    ap.add_argument("--cmd")
    ap.add_argument("--servers")
    ap.add_argument("--timeout", type=int, default=120)
    a = ap.parse_args()
    os.makedirs(os.path.join(HERE, "findings"), exist_ok=True)

    jobs = []
    if a.servers:
        with open(a.servers) as f:
            jobs = [(s["name"], s["cmd"]) for s in json.load(f) if s.get("enabled", True)]
    elif a.name and a.cmd:
        jobs = [(a.name, a.cmd)]
    else:
        ap.error("need --name/--cmd or --servers")

    out = []
    for name, cmd in jobs:
        print(f"[mcpsmelt] {name} ...", flush=True)
        rec = audit(name, cmd, a.timeout)
        out.append(rec)
        print(f"        ok={rec['ok']} tools={len(rec['tools'])} "
              f"findings={len(rec['findings'])} err={rec.get('error', '')[:120]}", flush=True)
        for f in rec["findings"]:
            print(f"        - {f['severity']:8s} {f['id']:22s} {f['subject']}", flush=True)
        with open(os.path.join(HERE, "findings", f"{name}.json"), "w") as fh:
            json.dump(rec, fh, ensure_ascii=False, indent=2)

    summary = os.path.join(HERE, "findings", "run-summary.json")
    with open(summary, "w") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=2)
    total = sum(len(r["findings"]) for r in out)
    print(f"[mcpsmelt] done: {len(out)} server(s), {total} finding(s) -> {summary}")


if __name__ == "__main__":
    main()
