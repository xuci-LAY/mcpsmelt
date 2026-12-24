#!/usr/bin/env python3
"""Top-100 npm MCP servers by weekly downloads: what share of that traffic did we actually probe?

Reads data/top-mcp-npm.csv (ranked by npm weekly downloads) and data/ledger.csv,
writes data/top_coverage.json. Run: python3 top_coverage.py
"""
import csv
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent
PROBED = ("clean", "finding", "by_design")
UNPROBED = ("needs_credentials", "wont_start", "timeout", "does_not_exist", "not_in_ledger")


def main():
    ledger = {r["server"]: r for r in csv.DictReader(open(ROOT / "data/ledger.csv", encoding="utf-8"))}
    top = list(csv.DictReader(open(ROOT / "data/top-mcp-npm.csv", encoding="utf-8")))
    top = top[:100]

    by_verdict = {}
    total_dl = 0
    for t in top:
        dl = int(t["weekly_downloads"] or 0)
        total_dl += dl
        row = ledger.get(t["package"])
        v = row["verdict"] if row else "not_in_ledger"
        b = by_verdict.setdefault(v, {"servers": 0, "weekly_downloads": 0})
        b["servers"] += 1
        b["weekly_downloads"] += dl

    probed_n = sum(by_verdict.get(v, {}).get("servers", 0) for v in PROBED)
    probed_dl = sum(by_verdict.get(v, {}).get("weekly_downloads", 0) for v in PROBED)
    unprobed = [
        {"server": t["package"], "weekly_downloads": int(t["weekly_downloads"] or 0),
         "verdict": (ledger.get(t["package"]) or {}).get("verdict", "not_in_ledger")}
        for t in top
        if (ledger.get(t["package"]) or {}).get("verdict", "not_in_ledger") not in PROBED
    ]
    unprobed.sort(key=lambda x: -x["weekly_downloads"])
    findings = [
        {"server": t["package"], "weekly_downloads": int(t["weekly_downloads"] or 0),
         "severity": (ledger.get(t["package"]) or {}).get("severity", "")}
        for t in top
        if (ledger.get(t["package"]) or {}).get("verdict") == "finding"
    ]
    findings.sort(key=lambda x: -x["weekly_downloads"])

    out = {
        "source": "data/top-mcp-npm.csv (npm weekly downloads) x data/ledger.csv",
        "top_n": len(top),
        "total_weekly_downloads": total_dl,
        "probed_servers": probed_n,
        "probed_weekly_downloads": probed_dl,
        "probed_share_of_servers": round(100.0 * probed_n / len(top), 1),
        "probed_share_of_downloads": round(100.0 * probed_dl / total_dl, 1),
        "by_verdict": dict(sorted(by_verdict.items(), key=lambda kv: -kv[1]["weekly_downloads"])),
        "unprobed": unprobed,
        "findings": findings,
    }
    (ROOT / "data/top_coverage.json").write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(f"top {len(top)}: {total_dl:,} weekly downloads; probed {probed_n} ({out['probed_share_of_servers']}%) "
          f"= {probed_dl:,} ({out['probed_share_of_downloads']}%); unprobed {len(unprobed)} servers")


if __name__ == "__main__":
    main()