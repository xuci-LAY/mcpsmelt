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

# One top-100 package has no ledger row yet. It was probed on 2026-12-25: npm metadata says
# "Shared infrastructure for Transcend MCP Server packages", it ships no `bin`, and `npx -y`
# with a dummy TRANSCEND_API_KEY timed out before `initialize` (see NOTES/download-rank-gap.md).
OVERRIDES = {"@transcend-io/mcp-server-base": "library_no_bin"}
# Same package, same shift: it ships no `bin` and is a shared library, so its verdict is
# not_a_server, not "not_in_ledger" (it was looked at; there is just no server to handshake).
VERDICT_OVERRIDES = {"@transcend-io/mcp-server-base": "not_a_server"}


def gap_kind(row, verdict):
    """Why is this top-100 package unprobed? Derived from the ledger note, not from a hand list."""
    if row is None:
        return "not_in_ledger"
    if verdict == "wont_start":
        note = (row.get("note") or "").lower()
        if "no `bin`" in note or "library" in note:
            return "library_no_bin"
        if "not an mcp server" in note:
            return "not_a_server"
        return "cannot_start_other"
    return verdict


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
        v = row["verdict"] if row else VERDICT_OVERRIDES.get(t["package"], "not_in_ledger")
        b = by_verdict.setdefault(v, {"servers": 0, "weekly_downloads": 0})
        b["servers"] += 1
        b["weekly_downloads"] += dl

    probed_n = sum(by_verdict.get(v, {}).get("servers", 0) for v in PROBED)
    probed_dl = sum(by_verdict.get(v, {}).get("weekly_downloads", 0) for v in PROBED)
    unprobed = [
        {"server": t["package"], "weekly_downloads": int(t["weekly_downloads"] or 0),
         "verdict": (ledger.get(t["package"]) or {}).get("verdict") or VERDICT_OVERRIDES.get(t["package"], "not_in_ledger")}
        for t in top
        if (ledger.get(t["package"]) or {}).get("verdict", "not_in_ledger") not in PROBED
    ]
    unprobed.sort(key=lambda x: -x["weekly_downloads"])
    breakdown = {}
    for u in unprobed:
        row = ledger.get(u["server"])
        if row is None and u["server"] in OVERRIDES:
            kind = OVERRIDES[u["server"]]
        else:
            kind = gap_kind(row, u["verdict"])
        u["gap_kind"] = kind
        b = breakdown.setdefault(kind, {"servers": 0, "weekly_downloads": 0})
        b["servers"] += 1
        b["weekly_downloads"] += u["weekly_downloads"]
    unprobed_dl = sum(u["weekly_downloads"] for u in unprobed)
    for b in breakdown.values():
        b["share_of_unprobed_downloads"] = round(100.0 * b["weekly_downloads"] / unprobed_dl, 1) if unprobed_dl else 0.0
    breakdown = dict(sorted(breakdown.items(), key=lambda kv: -kv[1]["weekly_downloads"]))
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
        "unprobed_breakdown": breakdown,
        "unprobed": unprobed,
        "findings": findings,
    }
    (ROOT / "data/top_coverage.json").write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(f"top {len(top)}: {total_dl:,} weekly downloads; probed {probed_n} ({out['probed_share_of_servers']}%) "
          f"= {probed_dl:,} ({out['probed_share_of_downloads']}%); unprobed {len(unprobed)} servers")
    for k, b in breakdown.items():
        print(f"  gap: {k:20s} {b['servers']:>2d} servers {b['weekly_downloads']:>10,d} ({b['share_of_unprobed_downloads']}%)")


if __name__ == "__main__":
    main()
