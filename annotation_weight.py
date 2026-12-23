#!/usr/bin/env python3
"""Weight the annotation coverage by weekly downloads.

Usage: python3 annotation_weight.py
Joins the 541 tool-listing check transcripts (findings/*.check.json + raw.jsonl)
to data/ledger.json by the package name in each probe command, and reports how
much of the weekly download volume goes to servers that annotate their tools.

Writes data/annotation_weight.json.

Notes
-----
* Downloads are a per-package weekly figure, not a per-tool or per-user figure.
  Weighting by server says "the servers that X% of installs pull in"; the
  tool-weighted view additionally assumes a server's downloads spread evenly
  over its tools. Both are snapshots, not quality scores.
* Servers without a download number in the ledger are excluded from weighted
  percentages and counted separately.
"""
import glob
import json
import os
import statistics

HERE = os.path.dirname(os.path.abspath(__file__))
FINDINGS = os.path.join(HERE, "findings")
LEDGER = os.path.join(HERE, "data", "ledger.json")
OUT = os.path.join(HERE, "data", "annotation_weight.json")


def p_(n, d):
    return round(100.0 * n / d, 1) if d else None


def pkg_from_cmd(cmd):
    toks = (cmd or "").split()
    for i, t in enumerate(toks):
        if t in ("npx", "bunx", "uvx", "pipx"):
            rest = toks[i + 1 :]
            j = 0
            pre = None
            while j < len(rest) and rest[j].startswith("-"):
                if rest[j] in ("-p", "--package") and j + 1 < len(rest):
                    pre = rest[j + 1]
                    j += 2
                    continue
                j += 1
            if pre:
                return pre
            if j < len(rest):
                return rest[j]
    return None


def parse_tools(path):
    tools = None
    try:
        fh = open(path, encoding="utf-8", errors="replace")
    except OSError:
        return []
    with fh:
        for line in fh:
            try:
                o = json.loads(line)
            except ValueError:
                continue
            if o.get("dir") != "recv":
                continue
            try:
                m = json.loads(o.get("line", ""))
            except ValueError:
                continue
            r = m.get("result") if isinstance(m, dict) else None
            if isinstance(r, dict) and tools is None and isinstance(r.get("tools"), list):
                tools = r["tools"]
    return tools or []


def main():
    rows = json.load(open(LEDGER, encoding="utf-8"))["rows"]
    led = {r["server"]: r for r in rows}
    recs = []
    for f in sorted(glob.glob(os.path.join(FINDINGS, "*.check.json"))):
        try:
            d = json.load(open(f, encoding="utf-8"))
        except (ValueError, OSError):
            continue
        if not (d.get("ok") and d.get("tools")):
            continue
        slug = os.path.basename(f)[: -len(".check.json")]
        p = pkg_from_cmd(d.get("cmd", ""))
        row = led.get(p) if p else None
        dl = row.get("weekly_downloads") if row else None
        tools = parse_tools(os.path.join(FINDINGS, slug + ".raw.jsonl"))
        nt = len([t for t in tools if isinstance(t, dict)])
        anya = ro = 0
        for t in tools:
            if not isinstance(t, dict):
                continue
            a = t.get("annotations")
            if isinstance(a, dict) and a:
                anya += 1
                if a.get("readOnlyHint") is True:
                    ro += 1
        recs.append({"slug": slug, "pkg": p, "dl": dl if isinstance(dl, (int, float)) and dl > 0 else None, "tools": nt, "annotated": anya, "read_only": ro})

    known = [r for r in recs if r["dl"]]
    unknown = [r for r in recs if not r["dl"]]
    tot = sum(r["dl"] for r in known)

    def wsum(pred, pool=None):
        pool = known if pool is None else pool
        return sum(r["dl"] for r in pool if pred(r))

    def wshare(pred, pool=None):
        pool = known if pool is None else pool
        return p_(wsum(pred, pool), sum(r["dl"] for r in pool))

    def pack(pool):
        return {
            "servers": len(pool),
            "weekly_downloads": sum(r["dl"] for r in pool),
            "servers_annotating_no_tool": {"servers": sum(1 for r in pool if r["annotated"] == 0), "percent_downloads": wshare(lambda r: r["annotated"] == 0, pool)},
            "servers_annotating_at_least_one_tool": {"servers": sum(1 for r in pool if r["annotated"] > 0), "percent_downloads": wshare(lambda r: r["annotated"] > 0, pool)},
            "servers_with_readOnlyHint_true_on_at_least_one_tool": {"servers": sum(1 for r in pool if r["read_only"] > 0), "percent_downloads": wshare(lambda r: r["read_only"] > 0, pool)},
            "servers_with_readOnlyHint_true_on_every_tool": {"servers": sum(1 for r in pool if r["tools"] > 0 and r["read_only"] == r["tools"]), "percent_downloads": wshare(lambda r: r["tools"] > 0 and r["read_only"] == r["tools"], pool)},
            "tool_weighted_percent_annotated": p_(sum(r["dl"] * r["annotated"] for r in pool), sum(r["dl"] * r["tools"] for r in pool)),
            "tool_weighted_percent_readOnlyHint_true": p_(sum(r["dl"] * r["read_only"] for r in pool), sum(r["dl"] * r["tools"] for r in pool)),
        }

    noann = sorted((r for r in known if r["annotated"] == 0), key=lambda r: -r["dl"])
    ann = sorted((r for r in known if r["annotated"] > 0), key=lambda r: -r["dl"])
    pooled = [r for r in known if r["slug"] != "playwright-mcp"]
    top = sorted(known, key=lambda r: -r["dl"])[:1]

    out = {
        "generated_from": "findings/*.check.json + *.raw.jsonl joined to data/ledger.json by probe command",
        "servers_listing_tools": len(recs),
        "servers_with_download_number": len(known),
        "servers_without_download_number": {"servers": len(unknown), "annotating_at_least_one_tool": sum(1 for r in unknown if r["annotated"] > 0), "annotating_no_tool": sum(1 for r in unknown if r["annotated"] == 0)},
        "weekly_downloads_of_servers_with_number": tot,
        "median_weekly_downloads": {"annotating_at_least_one_tool": statistics.median([r["dl"] for r in ann]) if ann else None, "annotating_no_tool": statistics.median([r["dl"] for r in noann]) if noann else None},
        "all_servers_with_download_number": pack(known),
        "excluding_the_single_largest_server": {"excluded": [{"slug": r["slug"], "weekly_downloads": r["dl"], "share_percent": p_(r["dl"], tot)} for r in top], **pack(pooled)},
        "top10_servers_without_any_annotation": [{"slug": r["slug"], "weekly_downloads": r["dl"], "tools": r["tools"]} for r in noann[:10]],
        "note": "Weekly downloads are a per-package figure, not a per-tool or per-user figure. The tool-weighted "
        "view assumes a server's downloads spread evenly over its tools. A missing annotation is not a defect; "
        "hints are voluntary. A count is a snapshot, not a quality score.",
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print("wrote", OUT)
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()