#!/usr/bin/env python3
"""Measure the initialize `instructions` field across the probe transcripts.

Usage: python3 instructions_surface.py
Reads the same 541 tool-listing check transcripts (findings/*.check.json +
raw.jsonl) used by tool_surface.py, capability_surface.py and
annotation_weight.py, takes the initialize result of each, and summarises the
optional server-provided `instructions` string: how many servers send one, how
long it is, what words it uses, and how much weekly download volume sits behind
servers that send one.

Writes data/instructions_surface.json.

Notes
-----
* `instructions` is an optional string in the initialize result that the spec
  says clients may add to the system prompt. Not sending one is not a defect,
  and there is no length limit in the spec: a count here is a snapshot of what
  servers choose to send, not a grade.
* Downloads are a per-package weekly figure joined from data/ledger.json by the
  package name in the probe command, not a per-user figure.
"""
import glob
import json
import os
import re
import statistics

HERE = os.path.dirname(os.path.abspath(__file__))
FINDINGS = os.path.join(HERE, "findings")
LEDGER = os.path.join(HERE, "data", "ledger.json")
OUT = os.path.join(HERE, "data", "instructions_surface.json")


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


def parse_transcript(path):
    """Return (initialize_result, tools) from a raw.jsonl transcript."""
    init = None
    tools = None
    try:
        fh = open(path, encoding="utf-8", errors="replace")
    except OSError:
        return None, None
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
            if not isinstance(r, dict):
                continue
            if init is None and isinstance(r.get("serverInfo"), dict):
                init = r
            if tools is None and isinstance(r.get("tools"), list):
                tools = r["tools"]
    return init, tools


def q(sorted_vals, frac):
    if not sorted_vals:
        return None
    return sorted_vals[min(len(sorted_vals) - 1, int(len(sorted_vals) * frac))]


def main():
    rows = json.load(open(LEDGER, encoding="utf-8"))["rows"]
    led = {r["server"]: r for r in rows}
    recs = []
    for f in sorted(glob.glob(os.path.join(FINDINGS, "*.check.json"))):
        try:
            d = json.load(open(f, encoding="utf-8"))
        except (ValueError, OSError):
            continue
        slug = os.path.basename(f)[: -len(".check.json")]
        init, tools = parse_transcript(os.path.join(FINDINGS, slug + ".raw.jsonl"))
        if init is None:
            continue
        p = pkg_from_cmd(d.get("cmd", ""))
        row = led.get(p) if p else None
        dl = row.get("weekly_downloads") if row else None
        instr = init.get("instructions")
        instr = instr.strip() if isinstance(instr, str) and instr.strip() else None
        nt = len([t for t in (tools or []) if isinstance(t, dict)])
        anya = sum(1 for t in (tools or []) if isinstance(t, dict) and isinstance(t.get("annotations"), dict) and t.get("annotations"))
        recs.append({
            "slug": slug,
            "pkg": p,
            "dl": dl if isinstance(dl, (int, float)) and dl > 0 else None,
            "protocol": init.get("protocolVersion"),
            "instr": instr,
            "tools": nt,
            "annotated": anya,
        })

    with_i = [r for r in recs if r["instr"]]
    without_i = [r for r in recs if not r["instr"]]
    lens = sorted(len(r["instr"]) for r in with_i)

    keywords = ["confirm", "credential", "token", "secret", "security", "privacy", "permission", "sensitive", "prompt", "inject", "untrusted", "do not", "don't"]
    kw_counts = {}
    for k in keywords:
        kw_counts[k] = sum(1 for r in with_i if k in r["instr"].lower())

    def download_pack(pool):
        known = [r for r in pool if r["dl"]]
        tot = sum(r["dl"] for r in known)
        return {"servers": len(pool), "servers_with_download_number": len(known), "weekly_downloads": tot}

    ki = download_pack(with_i)
    kno = download_pack(without_i)
    ktot = ki["weekly_downloads"] + kno["weekly_downloads"]

    top = sorted((r for r in with_i if r["dl"]), key=lambda r: -r["dl"])[:10]
    longest = sorted(with_i, key=lambda r: -len(r["instr"]))[:10]

    out = {
        "generated_from": "findings/*.check.json + *.raw.jsonl initialize results, joined to data/ledger.json by probe command",
        "servers_that_completed_initialize": len(recs),
        "servers_with_instructions": {"servers": len(with_i), "percent_of_servers": p_(len(with_i), len(recs))},
        "servers_without_instructions": {"servers": len(without_i), "percent_of_servers": p_(len(without_i), len(recs))},
        "instructions_length_chars": {
            "median": statistics.median(lens) if lens else None,
            "p25": q(lens, 0.25),
            "p75": q(lens, 0.75),
            "p90": q(lens, 0.90),
            "max": max(lens) if lens else None,
            "min": min(lens) if lens else None,
        },
        "length_buckets": {
            "under_100": sum(1 for n in lens if n < 100),
            "100_to_499": sum(1 for n in lens if 100 <= n < 500),
            "500_to_999": sum(1 for n in lens if 500 <= n < 1000),
            "1000_to_4999": sum(1 for n in lens if 1000 <= n < 5000),
            "5000_and_over": sum(1 for n in lens if n >= 5000),
        },
        "servers_with_instructions_by_protocol_version": {
            v: sum(1 for r in with_i if r["protocol"] == v)
            for v in sorted({str(r["protocol"]) for r in with_i})
        },
        "overlap_with_annotations": {
            "servers_with_instructions_that_annotate_no_tool": sum(1 for r in with_i if r["annotated"] == 0),
            "servers_without_instructions_that_annotate_no_tool": sum(1 for r in without_i if r["annotated"] == 0),
        },
        "keyword_mentions_among_servers_with_instructions": kw_counts,
        "download_weight": {
            "servers_with_instructions": {**ki, "percent_of_weekly_downloads": p_(ki["weekly_downloads"], ktot)},
            "servers_without_instructions": {**kno, "percent_of_weekly_downloads": p_(kno["weekly_downloads"], ktot)},
        },
        "top10_by_weekly_downloads_among_servers_with_instructions": [
            {"slug": r["slug"], "pkg": r["pkg"], "weekly_downloads": r["dl"], "instructions_chars": len(r["instr"])} for r in top
        ],
        "top10_longest_instructions": [
            {"slug": r["slug"], "pkg": r["pkg"], "instructions_chars": len(r["instr"]), "weekly_downloads": r["dl"]} for r in longest
        ],
        "note": "`instructions` is an optional initialize-result string the spec lets clients add to the system prompt; "
        "not sending one is not a defect and the spec sets no length limit. Keyword counts are substring matches on "
        "lowercased text, not a judgement of quality or safety. Downloads are per-package weekly figures.",
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print("wrote", OUT)
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()