#!/usr/bin/env python3
"""Summarise what MCP servers declare in `initialize` and how they annotate tools.

Usage: python3 capability_surface.py
Reads findings/*.raw.jsonl for every slug that has a findings/*.check.json
(the same 1,001 transcripts tool_surface.py counts) and writes
data/capability_surface.json with:

* protocol version each server answered with,
* top-level capability groups (tools / resources / prompts / logging /
  completions / extensions / experimental),
* tool annotation coverage (readOnlyHint, destructiveHint, idempotentHint,
  openWorldHint) and non-standard annotation keys,
* a few inputSchema shape counts.

Raw transcripts keep the full `tools/list` result (check.json stores only
name + description), so schema and annotation facts come from here.

Notes
-----
* A server counts once per check file. Re-probed slugs overwrite the same file.
* Counts are a snapshot, not a quality score: a missing hint is not a defect.
"""
import collections
import glob
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
FINDINGS = os.path.join(HERE, "findings")
OUT = os.path.join(HERE, "data", "capability_surface.json")

STD_HINTS = ("readOnlyHint", "destructiveHint", "idempotentHint", "openWorldHint")
STD_ANN_KEYS = set(STD_HINTS) | {"title"}
GROUPS = ("tools", "resources", "prompts", "logging", "completions", "extensions", "experimental")


def parse_raw(path):
    """Return (initialize_result, tools_list) from a raw JSONL transcript."""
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
            if not isinstance(m, dict):
                continue
            r = m.get("result")
            if not isinstance(r, dict):
                continue
            if init is None and "serverInfo" in r and "capabilities" in r:
                init = r
            if tools is None and isinstance(r.get("tools"), list):
                tools = r["tools"]
    return init, tools


def p_(n, d):
    return round(100.0 * n / d, 1) if d else None


def main():
    files = sorted(glob.glob(os.path.join(FINDINGS, "*.check.json")))
    init_servers = 0
    pv = collections.Counter()
    caps = collections.Counter()
    cap_sets = collections.Counter()
    ext = collections.Counter()
    only_tools = 0
    server_with_tools = 0
    srv_any_ann = 0
    srv_ro_any = 0
    srv_ro_all = 0
    tools_total = 0
    ann_any = 0
    nonstd_keys = collections.Counter()
    nonstd_only_tools = 0
    hint_present = collections.Counter()
    hint_true = collections.Counter()
    hint_false = collections.Counter()
    schema = collections.Counter()

    for cf in files:
        slug = os.path.basename(cf)[: -len(".check.json")]
        raw = os.path.join(FINDINGS, slug + ".raw.jsonl")
        init, tools = parse_raw(raw)
        if init is not None:
            init_servers += 1
            pv[init.get("protocolVersion") or "missing"] += 1
            c = init.get("capabilities") or {}
            keys = tuple(sorted(k for k in c))
            cap_sets[keys] += 1
            for k in keys:
                caps[k] += 1
            if keys == ("tools",):
                only_tools += 1
            e = c.get("extensions")
            if isinstance(e, dict):
                for k in e:
                    ext[k] += 1
        if not tools:
            continue
        server_with_tools += 1
        tools_total += len(tools)
        anya = ro = 0
        for t in tools:
            if not isinstance(t, dict):
                continue
            a = t.get("annotations")
            if isinstance(a, dict) and a:
                anya += 1
                ann_any += 1
                saw_std = False
                for k, v in a.items():
                    if k in STD_ANN_KEYS:
                        saw_std = True
                    else:
                        nonstd_keys[k] += 1
                    if k in STD_HINTS:
                        hint_present[k] += 1
                        if v is True:
                            hint_true[k] += 1
                        elif v is False:
                            hint_false[k] += 1
                if not saw_std:
                    nonstd_only_tools += 1
                if a.get("readOnlyHint") is True:
                    ro += 1
            s = t.get("inputSchema")
            if isinstance(s, dict):
                schema["present"] += 1
                if s.get("type") == "object":
                    schema["object_type"] += 1
                else:
                    schema["non_object_type"] += 1
                if "properties" in s and isinstance(s.get("properties"), dict) and s["properties"]:
                    schema["with_properties"] += 1
                else:
                    schema["without_properties"] += 1
                if s.get("additionalProperties") is False:
                    schema["additionalProperties_false"] += 1
            elif s is None:
                schema["missing"] += 1
            else:
                schema["other"] += 1
        if anya:
            srv_any_ann += 1
        if ro:
            srv_ro_any += 1
        if ro == len([t for t in tools if isinstance(t, dict)]) and tools:
            srv_ro_all += 1

    hints = {}
    for k in STD_HINTS:
        p = hint_present[k]
        t_ = hint_true[k]
        f_ = hint_false[k]
        hints[k] = {
            "present": p,
            "true": t_,
            "false": f_,
            "absent": tools_total - p,
            "percent_true": p_(t_, tools_total),
            "percent_present": p_(p, tools_total),
        }

    out = {
        "generated_from": "findings/*.raw.jsonl for the 1,001 slugs in findings/*.check.json",
        "check_files": len(files),
        "servers_answering_initialize": init_servers,
        "protocol_version": dict(pv.most_common()),
        "protocol_version_2025_06_18_percent": p_(pv.get("2025-06-18", 0), init_servers),
        "capabilities_declared": {k: {"servers": caps.get(k, 0), "percent": p_(caps.get(k, 0), init_servers)} for k in GROUPS},
        "servers_declaring_tools_only": {"servers": only_tools, "percent": p_(only_tools, init_servers)},
        "extensions_declared": dict(ext.most_common()),
        "servers_listing_tools": server_with_tools,
        "tools_total": tools_total,
        "tool_annotations": {
            "tools_with_any_annotation": {"tools": ann_any, "percent": p_(ann_any, tools_total)},
            "tools_without_annotation": {"tools": tools_total - ann_any, "percent": p_(tools_total - ann_any, tools_total)},
            "servers_annotating_at_least_one_tool": {"servers": srv_any_ann, "percent": p_(srv_any_ann, server_with_tools)},
            "servers_annotating_no_tool": {"servers": server_with_tools - srv_any_ann, "percent": p_(server_with_tools - srv_any_ann, server_with_tools)},
            "servers_with_readOnlyHint_true_on_at_least_one_tool": {"servers": srv_ro_any, "percent": p_(srv_ro_any, server_with_tools)},
            "servers_with_readOnlyHint_true_on_every_tool": {"servers": srv_ro_all, "percent": p_(srv_ro_all, server_with_tools)},
            "tools_with_only_nonstandard_annotation_keys": nonstd_only_tools,
            "nonstandard_annotation_key_uses": sum(nonstd_keys.values()),
            "nonstandard_annotation_keys_top": dict(nonstd_keys.most_common(10)),
        },
        "hints": hints,
        "input_schema": {
            "present": schema["present"],
            "missing": schema["missing"],
            "object_type": schema["object_type"],
            "non_object_type": schema["non_object_type"],
            "with_properties": {"tools": schema["with_properties"], "percent": p_(schema["with_properties"], tools_total)},
            "without_properties": {"tools": schema["without_properties"], "percent": p_(schema["without_properties"], tools_total)},
            "additionalProperties_false": {"tools": schema["additionalProperties_false"], "percent": p_(schema["additionalProperties_false"], tools_total)},
        },
        "note": "Counted over the same 1,001 check transcripts as tool_surface.json; raw transcripts are read "
        "for initialize and full tools/list. A missing annotation is not a defect; hints are voluntary. "
        "A count is a snapshot, not a quality score.",
    }

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print("wrote", OUT)
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()