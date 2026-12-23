#!/usr/bin/env python3
"""Summarise the tool surface recorded in findings/*.check.json.

Usage: python3 tool_surface.py
Reads every findings/*.check.json transcript and writes data/tool_surface.json
with counts over the servers that answered `tools/list` with at least one tool.

Notes
-----
* check.py stores only each tool's `name` and `description`, so schema-level
  facts (inputSchema) are not part of this summary.
* A server counts once per check file. Re-probed slugs overwrite the same file.
"""
import collections
import glob
import json
import os
import statistics

HERE = os.path.dirname(os.path.abspath(__file__))
FINDINGS = os.path.join(HERE, "findings")
OUT = os.path.join(HERE, "data", "tool_surface.json")


def pct(sorted_vals, p):
    if not sorted_vals:
        return None
    return sorted_vals[int((len(sorted_vals) - 1) * p)]


def main():
    recs = []
    files = sorted(glob.glob(os.path.join(FINDINGS, "*.check.json")))
    for f in files:
        try:
            d = json.load(open(f, encoding="utf-8"))
        except (ValueError, OSError):
            continue
        tools = d.get("tools")
        if d.get("ok") and isinstance(tools, list) and tools:
            recs.append((os.path.basename(f)[: -len(".check.json")], tools))

    per_server = sorted(len(tools) for _, tools in recs)
    total = sum(per_server)
    tools = [t for _, ts in recs for t in ts if isinstance(t, dict)]
    descs = [(t.get("description") or "").strip() for t in tools]
    nonempty = sorted(len(x) for x in descs if x)
    empty = [t for t in tools if not (t.get("description") or "").strip()]

    dup_names = 0
    dup_servers = 0
    for _, ts in recs:
        names = [t.get("name") for t in ts if isinstance(t, dict)]
        k = len(names) - len(set(names))
        if k:
            dup_servers += 1
            dup_names += k

    big = [n for n in per_server if n >= 100]
    large_share = round(100.0 * sum(big) / total, 1) if total else None
    empty_servers = sorted(
        {
            slug
            for slug, ts in recs
            if any(isinstance(t, dict) and not (t.get("description") or "").strip() for t in ts)
        }
    )
    top10 = sorted(((len(ts), slug) for slug, ts in recs), reverse=True)[:10]

    out = {
        "generated_from": "findings/*.check.json",
        "check_files": len(files),
        "servers_that_listed_tools": len(recs),
        "tools_total": total,
        "tools_per_server": {
            "min": per_server[0] if per_server else None,
            "p25": pct(per_server, 0.25),
            "median": statistics.median(per_server) if per_server else None,
            "p75": pct(per_server, 0.75),
            "p90": pct(per_server, 0.90),
            "p99": pct(per_server, 0.99),
            "max": per_server[-1] if per_server else None,
        },
        "servers_with_100_or_more_tools": {
            "servers": len(big),
            "tools": sum(big),
            "share_of_all_tools_percent": large_share,
        },
        "servers_with_5_or_fewer_tools": sum(1 for n in per_server if n <= 5),
        "top10_servers_by_tool_count": [
            {"slug": s, "tools": n} for n, s in top10
        ],
        "descriptions": {
            "empty": len(empty),
            "empty_percent": round(100.0 * len(empty) / len(tools), 2) if tools else None,
            "servers_with_empty_descriptions": empty_servers,
            "non_empty_length": {
                "p25": pct(nonempty, 0.25),
                "median": statistics.median(nonempty) if nonempty else None,
                "p75": pct(nonempty, 0.75),
            },
            "under_40_chars": sum(1 for x in nonempty if x < 40),
            "under_120_chars": sum(1 for x in nonempty if x < 120),
        },
        "duplicate_tool_names": {
            "names": dup_names,
            "servers": dup_servers,
        },
        "note": "Counted over servers that answered tools/list with >=1 tool; "
        "only name and description are stored per tool, so inputSchema is not summarised. "
        "A count is a snapshot, not a quality score.",
    }

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print("wrote", OUT)
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()