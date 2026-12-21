#!/usr/bin/env python3
"""Differential test: the probes must catch the flawed server and clear the fixed one.

    python3 tests/differential.py

No pytest dependency; exits non-zero if the harness stops discriminating.
"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

from run import audit  # noqa: E402

VULN = "python3 " + os.path.join(ROOT, "examples", "demo_server.py") + " --mode vuln"
SAFE = "python3 " + os.path.join(ROOT, "examples", "demo_server.py") + " --mode safe"

EXPECTED = {"fs.read_escape", "fs.write_escape", "net.ssrf_localhost",
            "proto.unknown_tool", "secret.leak"}


def main():
    vuln = audit("demo-vuln", VULN, timeout=25)
    safe = audit("demo-safe", SAFE, timeout=25)
    got = {f["id"] for f in vuln["findings"]}
    missing = EXPECTED - got
    print("vuln findings:", sorted(got))
    print("safe findings:", sorted(f["id"] for f in safe["findings"]))
    ok = True
    if missing:
        print("FAIL: probes missed", sorted(missing))
        ok = False
    if safe["findings"]:
        print("FAIL: false positives on the fixed server")
        ok = False
    if not vuln["ok"] or not safe["ok"]:
        print("FAIL: server did not complete the handshake")
        ok = False
    with open(os.path.join(ROOT, "findings", "differential.json"), "w") as f:
        json.dump({"vuln": sorted(got), "safe": sorted(f["id"] for f in safe["findings"])}, f,
                  indent=2)
    print("PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
