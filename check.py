#!/usr/bin/env python3
"""mcpsmelt check — one command: probes + transport, plain-language verdict.

usage:
    python3 check.py --cmd "node dist/index.js"
    python3 check.py --name pdf --cmd "npx -y @modelcontextprotocol/server-pdf"

Exit codes: 0 = clean (probed) · 1 = findings · 2 = could not test (no handshake)
"""
from __future__ import annotations

import argparse
import json
import os
import signal
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import probe_transport as pt  # noqa: E402
from run import audit  # noqa: E402


def transport_findings(cmd, wait=8):
    """Start the command once more, see whether it opens a port, probe the port."""
    try:
        proc, port, addr = pt.start_and_find(cmd, wait=wait)
    except Exception:
        return [], None
    if proc is None:
        return [], None
    try:
        return (pt.probe_port(port, addr) if port else []), port
    finally:
        try:
            os.killpg(proc.pid, signal.SIGTERM)
        except Exception:
            pass


def main():
    ap = argparse.ArgumentParser(description="Check one MCP server: probes + transport.")
    ap.add_argument("--name", default="target")
    ap.add_argument("--cmd", required=True)
    ap.add_argument("--timeout", type=int, default=90)
    ap.add_argument("--transport-wait", type=int, default=8,
                    help="seconds to wait for a port to open (0 disables the transport probe)")
    a = ap.parse_args()

    # npm scopes contain "@" and "/", which would create nested paths in findings/
    slug = a.name.replace("@", "").replace("/", "__")
    rec = audit(slug, a.cmd, a.timeout)
    tfind, port = ([], None)
    if a.transport_wait > 0:
        tfind, port = transport_findings(rec["cmd"], wait=a.transport_wait)
    findings = rec["findings"] + tfind

    print(f"== mcpsmelt check: {a.name}")
    if rec["ok"]:
        print(f"handshake : ok ({len(rec['tools'])} tools)")
    else:
        print(f"handshake : FAILED — {rec.get('error', 'unknown error')}")
    print(f"transport : {'port ' + str(port) + ' opened' if port else 'no new listening port'}")
    if findings:
        print(f"findings  : {len(findings)}")
        for f in findings:
            print(f"  - [{f.get('severity', '?')}] {f['id']} {f.get('subject', '')}")
    if not rec["ok"]:
        print("verdict   : UNTESTED — the server did not complete the handshake")
        code = 2
    elif findings:
        print("verdict   : FINDINGS — see findings/%s.json and findings/%s.raw.jsonl"
              % (slug, slug))
        code = 1
    else:
        print("verdict   : clean (probed) — nothing from these probes; not a certificate")
        code = 0

    out = dict(rec, transport_findings=tfind, transport_port=port, all_findings=findings)
    with open(os.path.join(HERE, "findings", f"{slug}.check.json"), "w") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=2)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
