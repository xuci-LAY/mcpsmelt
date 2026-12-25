#!/usr/bin/env python3
"""Top PyPI MCP packages by weekly downloads: how much of that traffic is even a runnable server?

Reads data/top-mcp-pypi.csv (pypistats weekly downloads) and data/ledger.csv, writes
data/pypi_coverage.json. Run: python3 pypi_coverage.py

Unlike npm (where the top 100 are mostly real CLIs), the PyPI list is dominated by the SDK
and its wrapper frameworks: `mcp`, `mcp-types`, `fastmcp`, `fastmcp-slim`. Those numbers are
install-time dependencies of *clients* and other packages, not usage of a standalone server,
so "MCP downloads on PyPI" cannot be read as "MCP server usage".
"""
import csv
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent
PROBED = ("clean", "finding", "by_design")
UNPROBED = ("needs_credentials", "wont_start", "timeout", "does_not_exist", "not_in_ledger")

# PyPI summaries (info.summary from pypi.org/pypi/<pkg>/json, fetched 2026-12-25) are matched
# against these patterns to say what an unmatched top package actually is.
SDK_PATTERNS = re.compile(
    r"\bsdk\b|wire types|build mcp servers and clients|dependency-slim fastmcp", re.I)
LIBRARY_PATTERNS = re.compile(
    r"framework|adapt|compatible|instrumentation|extension library|helpers|utility|conversion|"
    r"integration|testing framework|scanner|patterns|library|proxy for aws \(version-pinned|"
    r"automatic mcp server generator|extensions to easily enable|tools mcp integration|"
    r"background task execution for fastmcp", re.I)

# Two server-like packages from the top list were probed on 2026-12-25 with `uvx <pkg>` via
# check.py --timeout 45 (no listening port, handshake ok), so they count as probed.
PROBED_OVERRIDES = {
    "mcp-for-blender": {"verdict": "clean", "tools": 14},
    "deep-agentic-core-mcp": {"verdict": "clean", "tools": 56},
}
# The two "server-like" leftovers were inspected on 2026-12-25 (wheel entry_points.txt +
# `uvx <entry> --help`): neither is a stdio MCP server. cisco-ai-mcp-scanner ships a scanner CLI
# (`mcp-scanner`) plus a local FastAPI (`mcp-scanner-api`, default host 127.0.0.1:8000);
# fast-agent-mcp is an agent framework whose bare entry is the CLI (its `serve` subcommand is
# opt-in). Both default to loopback when they open a port; no probe needle to run.
NOT_A_SERVER_OVERRIDES = {
    "cisco-ai-mcp-scanner": "scanner CLI + local API 127.0.0.1:8000 (default)",
    "fast-agent-mcp": "agent framework CLI; `serve` is opt-in, default host 127.0.0.1",
}
# Server-like but did not finish initialize within 45 s (need Blender/creds/API): recorded as timeout.
TIMEOUT_OVERRIDES = {"logfire-mcp", "mcp-server", "django-mcp-server", "databricks-mcp", "unifi-mcp-shared"}


def classify(summary, pkg, row):
    if pkg in PROBED_OVERRIDES:
        return "probed_clean"
    if pkg in TIMEOUT_OVERRIDES:
        return "timeout"
    if pkg in NOT_A_SERVER_OVERRIDES:
        return "not_a_server"
    if row is not None:
        # already in the ledger and still unprobed: keep the ledger's own verdict
        return row["verdict"]
    if SDK_PATTERNS.search(summary or ""):
        return "sdk_or_types"
    if LIBRARY_PATTERNS.search(summary or ""):
        return "framework_or_library"
    return "untested_server_like"


def main():
    ledger = {r["server"].lower(): r for r in csv.DictReader(open(ROOT / "data/ledger.csv", encoding="utf-8"))
              if r["ecosystem"] == "pypi"}
    top = list(csv.DictReader(open(ROOT / "data/top-mcp-pypi.csv", encoding="utf-8")))
    summaries = json.loads((ROOT / "data/pypi_summaries.json").read_text(encoding="utf-8"))

    by_verdict = {}
    unprobed = []
    total_dl = 0
    for t in top:
        pkg = t["package"]
        dl = int(t["weekly_downloads"] or 0)
        total_dl += dl
        row = ledger.get(pkg.lower())
        v = row["verdict"] if row else ("clean" if pkg in PROBED_OVERRIDES else "not_in_ledger")
        b = by_verdict.setdefault(v, {"servers": 0, "weekly_downloads": 0})
        b["servers"] += 1
        b["weekly_downloads"] += dl
        if v not in PROBED:
            kind = classify(summaries.get(pkg, ""), pkg, row)
            # The verdict says what happened to *this package*: for the timeout / not-a-server
            # overrides it was actually tried (or inspected), so neither by_verdict nor the
            # unprobed row labels it "not_in_ledger". Both places now use this same value.
            if v == "not_in_ledger" and kind in ("timeout", "not_a_server"):
                v = kind
                old = by_verdict.get("not_in_ledger")
                old["servers"] -= 1
                old["weekly_downloads"] -= dl
                nb = by_verdict.setdefault(v, {"servers": 0, "weekly_downloads": 0})
                nb["servers"] += 1
                nb["weekly_downloads"] += dl
            unprobed.append({"server": pkg, "weekly_downloads": dl, "verdict": v, "gap_kind": kind})

    probed_n = sum(b["servers"] for v, b in by_verdict.items() if v in PROBED)
    probed_dl = sum(b["weekly_downloads"] for v, b in by_verdict.items() if v in PROBED)
    unprobed.sort(key=lambda x: -x["weekly_downloads"])
    breakdown = {}
    for u in unprobed:
        b = breakdown.setdefault(u["gap_kind"], {"servers": 0, "weekly_downloads": 0})
        b["servers"] += 1
        b["weekly_downloads"] += u["weekly_downloads"]
    unprobed_dl = sum(u["weekly_downloads"] for u in unprobed)
    for b in breakdown.values():
        b["share_of_unprobed_downloads"] = round(100.0 * b["weekly_downloads"] / unprobed_dl, 1) if unprobed_dl else 0.0
        b["share_of_total_downloads"] = round(100.0 * b["weekly_downloads"] / total_dl, 1) if total_dl else 0.0
    breakdown = dict(sorted(breakdown.items(), key=lambda kv: -kv[1]["weekly_downloads"]))
    findings = [
        {"server": t["package"], "weekly_downloads": int(t["weekly_downloads"] or 0),
         "severity": (ledger.get(t["package"].lower()) or {}).get("severity", "")}
        for t in top if (ledger.get(t["package"].lower()) or {}).get("verdict") == "finding"
    ]

    out = {
        "source": "data/top-mcp-pypi.csv (pypistats weekly downloads) x data/ledger.csv",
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
    (ROOT / "data/pypi_coverage.json").write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(f"top {len(top)}: {total_dl:,} weekly downloads; probed {probed_n} ({out['probed_share_of_servers']}%) "
          f"= {probed_dl:,} ({out['probed_share_of_downloads']}%); unprobed {len(unprobed)} packages")
    for k, b in breakdown.items():
        print(f"  gap: {k:22s} {b['servers']:>2d} packages {b['weekly_downloads']:>11,d} "
              f"({b['share_of_unprobed_downloads']}% of unprobed, {b['share_of_total_downloads']}% of total)")
    print("top 5 unmatched:", [(u["server"], u["weekly_downloads"], u["gap_kind"]) for u in unprobed[:5]])


if __name__ == "__main__":
    main()
