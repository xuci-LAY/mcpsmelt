#!/usr/bin/env python3
"""How big is a server's `tools/list` payload?

Usage: python3 list_payload.py
Reads the same 541 tool-listing transcripts as tool_surface.py / schema_surface.py
and measures the compact JSON size of the `tools` array a server returns, plus
the distribution of parameter description lengths.

Why: tool definitions are shipped to the model on every session (often in every
request), so list size is a real cost to hosts and users. The same transcripts
also show how much of that payload is description text.

Writes data/list_payload.json. Snapshot only; bytes depend on the server's own
JSON encoder and on compact vs pretty-printed transport.
"""
import glob
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
FINDINGS = os.path.join(HERE, "findings")
OUT = os.path.join(HERE, "data", "list_payload.json")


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


def pctile(sorted_vals, p):
    if not sorted_vals:
        return None
    i = min(len(sorted_vals) - 1, max(0, int(len(sorted_vals) * p)))
    return sorted_vals[i]


def main():
    sizes = []       # compact bytes of tools array, per server
    tool_counts = []  # len(tools), per server
    param_lens = []  # non-empty property description lengths
    for cf in sorted(glob.glob(os.path.join(FINDINGS, "*.check.json"))):
        try:
            d = json.load(open(cf, encoding="utf-8"))
        except (ValueError, OSError):
            continue
        if not (d.get("ok") and d.get("tools")):
            continue
        slug = os.path.basename(cf)[: -len(".check.json")]
        tools = parse_tools(os.path.join(FINDINGS, slug + ".raw.jsonl"))
        if not tools:
            continue
        sizes.append(len(json.dumps(tools, ensure_ascii=False, separators=(",", ":")).encode()))
        tool_counts.append(len(tools))
        for t in tools:
            if not isinstance(t, dict):
                continue
            props = (t.get("inputSchema") or {}).get("properties")
            if not isinstance(props, dict):
                continue
            for spec in props.values():
                if isinstance(spec, dict) and isinstance(spec.get("description"), str):
                    param_lens.append(len(spec["description"]))

    s = sorted(sizes)
    tc = sorted(tool_counts)
    pd = sorted(param_lens)
    if not s:
        out = {"servers": 0}
    else:
        med = pctile(s, 0.5)
        out = {
            "generated_from": "findings/*.check.json + *.raw.jsonl for the 541 tool-listing transcripts",
            "method": "compact JSON bytes of the tools/list result `tools` array (ensure_ascii=False, separators=(',',':'))",
            "servers": len(s),
            "bytes": {
                "p25": pctile(s, 0.25), "median": med, "p75": pctile(s, 0.75),
                "p90": pctile(s, 0.9), "max": s[-1],
                "mean": round(sum(s) / len(s)),
            },
            "size_buckets": {
                "<=5KB": sum(1 for x in s if x <= 5000),
                "<=8KiB": sum(1 for x in s if x <= 8192),
                "<=9.6KB": sum(1 for x in s if x <= 9600),
                "<=16KiB": sum(1 for x in s if x <= 16384),
                "<=25KB": sum(1 for x in s if x <= 25000),
                "<=32KiB": sum(1 for x in s if x <= 32768),
                "<=64KiB": sum(1 for x in s if x <= 65536),
                ">100KB": sum(1 for x in s if x > 100000),
                ">1MB": sum(1 for x in s if x > 1000000),
            },
            "tools_in_small_catalogs": {
                "<=8KiB": {"servers": sum(1 for x in s if x <= 8192),
                           "tools": sum(t for x, t in zip(sizes, tool_counts) if x <= 8192)},
                "<=32KiB": {"servers": sum(1 for x in s if x <= 32768),
                            "tools": sum(t for x, t in zip(sizes, tool_counts) if x <= 32768)},
            },
            "tools_per_server": {
                "p25": pctile(tc, 0.25), "median": pctile(tc, 0.5),
                "p75": pctile(tc, 0.75), "p90": pctile(tc, 0.9), "max": tc[-1],
            },
            "param_description_chars": {
                "non_empty": len(pd),
                "p25": pctile(pd, 0.25), "median": pctile(pd, 0.5),
                "p75": pctile(pd, 0.75), "p90": pctile(pd, 0.9),
                "<=40": sum(1 for x in pd if x <= 40),
            },
            "note": "Declared surface only: no tool was called. Payload bytes are compact JSON of the saved tools array; servers may serialize with different whitespace. Size is a cost proxy, not a quality or safety score.",
        }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
