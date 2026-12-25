#!/usr/bin/env python3
"""Build data/evidence_pack.json — condensed probe evidence for every finding in the ledger.

The git repository only commits part of findings/*.check.json (the full 1,008-file survey
lives outside git). This pack distils the check.json of the ledger's finding rows into one
small file so `get_evidence` can still show finding ids, detail and an evidence excerpt
from an installed wheel. Regenerate: python3 make_evidence_pack.py
"""
import json
import os

import mcp_server as m


def main():
    led = m.load_ledger()
    if not led:
        raise SystemExit("data/ledger.json not found")
    pack = {}
    for row in led["rows"]:
        if row.get("verdict") != "finding":
            continue
        files = m.evidence_files(row)
        if any(f.endswith(".transport.txt") for f in files):
            continue  # a shipped transport transcript already covers this row
        cj = next((f for f in files if f.endswith(".check.json")), None)
        if not cj:
            continue
        with open(os.path.join(m.ROOT, cj), encoding="utf-8") as fh:
            j = json.load(fh)
        fs = j.get("all_findings") or j.get("findings") or []
        pack[row["server"]] = {
            "source": cj,
            "ok": j.get("ok"),
            "cmd": j.get("cmd"),
            "error": j.get("error"),
            "findings": [
                {"id": f.get("id"), "severity": f.get("severity"), "subject": f.get("subject"),
                 "detail": f.get("detail"), "evidence": (f.get("evidence") or "")[:600]}
                for f in fs
            ],
        }
    out = {
        "generated_by": "make_evidence_pack.py",
        "note": "condensed findings/*.check.json for ledger rows with verdict=finding that have no transport transcript file; lets an installed wheel serve get_evidence without shipping all probe files",
        "count": len(pack),
        "servers": pack,
    }
    p = os.path.join(m.ROOT, "data", "evidence_pack.json")
    with open(p, "w", encoding="utf-8") as fh:
        fh.write(json.dumps(out, ensure_ascii=False, separators=(",", ":")) + "\n")
    print(f"{len(pack)} servers, {os.path.getsize(p)} bytes")


if __name__ == "__main__":
    main()
