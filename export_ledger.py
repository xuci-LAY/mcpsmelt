#!/usr/bin/env python3
"""Export LEDGER.md to machine-readable CSV/JSON.

Usage: python3 export_ledger.py
Reads LEDGER.md next to this script and writes:
  data/ledger.csv   one row per server
  data/ledger.json  same rows plus summary counts
"""
import csv
import json
import os
import re
import statistics
import collections

HERE = os.path.dirname(os.path.abspath(__file__))
LEDGER = os.path.join(HERE, "LEDGER.md")
OUT_DIR = os.path.join(HERE, "data")

PIPE = re.compile(r"(?<!\\)\|")


def split_row(line):
    body = line.strip()
    if body.startswith("|"):
        body = body[1:]
    if body.endswith("|"):
        body = body[:-1]
    return [c.strip().replace("\\|", "|") for c in PIPE.split(body)]


def classify(verdict):
    v = verdict.lower()
    if "finding" in v and ("medium" in v or "low" in v):
        return "finding"
    if "clean" in v or "已探" in v:
        return "clean"
    if "by design" in v or "按设计" in v:
        return "by_design"
    if "does not exist" in v:
        return "does_not_exist"
    if "needs credentials" in v:
        return "needs_credentials"
    if "won't start" in v or "无法启动" in v:
        return "wont_start"
    if "timeout" in v:
        return "timeout"
    return "unknown"


def severity(verdict):
    v = verdict.lower()
    if "medium" in v:
        return "medium"
    if "low" in v:
        return "low"
    return ""


def parse_int(s):
    s = s.replace(",", "").strip()
    if not s.isdigit():
        return None
    v = int(s)
    return None if v < 0 else v


def main():
    rows = []
    for line in open(LEDGER, encoding="utf-8"):
        if not line.startswith("|"):
            continue
        cells = split_row(line)
        if len(cells) < 4:
            continue
        if cells[0].lower() == "server" or cells[0].startswith("---"):
            continue
        if set(cells[0]) <= set("-: "):
            continue
        raw_name = cells[0]
        pkg = raw_name
        if "`" in raw_name:
            pkg = raw_name.split("`")[1]
        ecosystem = "pypi" if "pypi" in raw_name.lower() else "npm"
        verdict_raw = cells[3]
        rows.append(
            {
                "server": pkg,
                "ecosystem": ecosystem,
                "weekly_downloads": parse_int(cells[1]) if len(cells) > 1 else None,
                "tools": parse_int(cells[2]) if len(cells) > 2 else None,
                "verdict": classify(verdict_raw),
                "severity": severity(verdict_raw),
                "verdict_raw": verdict_raw,
                "note": cells[4] if len(cells) > 4 else "",
            }
        )

    os.makedirs(OUT_DIR, exist_ok=True)
    csv_path = os.path.join(OUT_DIR, "ledger.csv")
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(
            f,
            fieldnames=[
                "server",
                "ecosystem",
                "weekly_downloads",
                "tools",
                "verdict",
                "severity",
                "verdict_raw",
                "note",
            ],
        )
        w.writeheader()
        w.writerows(rows)

    counts = collections.Counter(r["verdict"] for r in rows)
    sev = collections.Counter(
        r["severity"] for r in rows if r["verdict"] == "finding" and r["severity"]
    )
    dls = [r["weekly_downloads"] for r in rows if r["weekly_downloads"]]
    summary = {
        "generated_from": "LEDGER.md",
        "total_rows": len(rows),
        "servers": len(rows) - counts.get("does_not_exist", 0),
        "counts": {
            "clean": counts.get("clean", 0),
            "findings": counts.get("finding", 0),
            "findings_medium": sev.get("medium", 0),
            "findings_low": sev.get("low", 0),
            "by_design": counts.get("by_design", 0),
            "untested": counts.get("needs_credentials", 0)
            + counts.get("wont_start", 0)
            + counts.get("timeout", 0),
            "needs_credentials": counts.get("needs_credentials", 0),
            "wont_start": counts.get("wont_start", 0),
            "timeout": counts.get("timeout", 0),
            "does_not_exist": counts.get("does_not_exist", 0),
        },
        "weekly_downloads_sum_of_listed_rows": sum(dls),
        "weekly_downloads_median": statistics.median(dls) if dls else None,
        "note": "counts are over package rows; 'clean' means the read-only probe suite did not fire, not a security certificate.",
    }
    json_path = os.path.join(OUT_DIR, "ledger.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump({"summary": summary, "rows": rows}, f, ensure_ascii=False, indent=1)
    print("wrote", csv_path, len(rows), "rows")
    print("wrote", json_path)
    print(json.dumps(summary["counts"]))


if __name__ == "__main__":
    main()