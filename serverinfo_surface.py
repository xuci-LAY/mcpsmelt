#!/usr/bin/env python3
"""Summarise what MCP servers put in `serverInfo` (the initialize result's name and version).

Usage: python3 serverinfo_surface.py
Reads findings/*.raw.jsonl for the same 544 servers that answered `initialize`
in data/capability_surface.json (the two slugs probed after that snapshot,
mcp-for-blender and deep-agentic-core-mcp, are excluded so the base matches)
and writes data/serverinfo_surface.json with:

* how many servers send a non-empty `name` / `version`,
* which optional fields (description, title, websiteUrl, icons) appear,
* which keys are not serverInfo fields at all (capabilities, package.json debris),
* placeholder / odd version strings and duplicate names.

A snapshot of declared metadata, not a quality score: `serverInfo` is free text
chosen by the server author.
"""
import collections
import glob
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
FINDINGS = os.path.join(HERE, "findings")
OUT = os.path.join(HERE, "data", "serverinfo_surface.json")

# Probed after data/capability_surface.json was generated; excluded so this
# file's denominator is the same 544 servers as that snapshot.
LATE = {"mcp-for-blender", "deep-agentic-core-mcp"}
STD = {"name", "version"}
OPTIONAL = ("description", "title", "websiteUrl", "icons")


def init_result(slug):
    try:
        fh = open(os.path.join(FINDINGS, slug + ".raw.jsonl"), encoding="utf-8", errors="replace")
    except OSError:
        return None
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
            if isinstance(r, dict) and "serverInfo" in r and "capabilities" in r:
                return r
    return None


def p_(n, d):
    return round(100.0 * n / d, 1) if d else None


def nonempty(x):
    return isinstance(x, str) and bool(x.strip())


def main():
    slugs = sorted(
        os.path.basename(c)[: -len(".check.json")]
        for c in glob.glob(os.path.join(FINDINGS, "*.check.json"))
    )
    slugs = [s for s in slugs if s not in LATE]
    inits = {}
    for s in slugs:
        r = init_result(s)
        if r is not None:
            inits[s] = r
    n = len(inits)

    si_present = 0
    name_ok = 0
    ver_ok = 0
    ver_empty = 0
    opt = collections.Counter()
    extra_keys = collections.Counter()
    extra_servers = []
    vers = collections.Counter()
    names = collections.Counter()
    placeholder = collections.Counter()
    odd_versions = []

    for s, r in inits.items():
        si = r.get("serverInfo")
        if not isinstance(si, dict):
            continue
        si_present += 1
        nm, v = si.get("name"), si.get("version")
        if nonempty(nm):
            name_ok += 1
            names[nm] += 1
        if nonempty(v):
            ver_ok += 1
            vers[v] += 1
            if not (v[0].isdigit() and v.replace(".", "").isdigit()):
                odd_versions.append({"server": s, "version": v})
        else:
            ver_empty += 1
            placeholder[repr(v) if not nonempty(v) else v] += 1
        for k in OPTIONAL:
            if k in si:
                opt[k] += 1
        xs = sorted(set(si) - STD - set(OPTIONAL))
        for k in xs:
            extra_keys[k] += 1
        if xs:
            extra_servers.append({"server": s, "name": nm, "extra_keys": xs})

    dup = {k: v for k, v in names.most_common() if v > 1}
    longest = sorted(
        ({"server": s, "name": r["serverInfo"].get("name"), "length": len(r["serverInfo"].get("name") or "")}
         for s, r in inits.items() if isinstance(r.get("serverInfo"), dict)),
        key=lambda d: -d["length"],
    )[:3]

    out = {
        "generated_from": "findings/*.raw.jsonl for the servers counted in data/capability_surface.json "
                          "(544 that answered initialize; excludes mcp-for-blender and deep-agentic-core-mcp)",
        "servers": n,
        "servers_with_serverInfo_dict": si_present,
        "non_empty_name": {"servers": name_ok, "percent": p_(name_ok, n)},
        "non_empty_version": {"servers": ver_ok, "percent": p_(ver_ok, n)},
        "empty_version": {"servers": ver_empty, "percent": p_(ver_empty, n)},
        "optional_fields": {k: {"servers": opt.get(k, 0), "percent": p_(opt.get(k, 0), n)} for k in OPTIONAL},
        "keys_outside_serverInfo": {
            "servers": len(extra_servers),
            "key_uses": dict(extra_keys.most_common()),
            "servers_list": extra_servers,
        },
        "top_versions": [{"version": k, "servers": v, "percent": p_(v, n)} for k, v in vers.most_common(10)],
        "placeholder_versions": {
            "empty_string": ver_empty,
            "unknown": vers.get("unknown", 0),
            "0.0.0": vers.get("0.0.0", 0),
        },
        "non_plain_versions": {"servers": len(odd_versions), "list": odd_versions},
        "duplicate_names": {
            "names": len(dup),
            "servers": sum(dup.values()),
            "list": [{"name": k, "servers": v} for k, v in dup.items()],
        },
        "longest_names": longest,
        "note": "Declared metadata only. serverInfo is free text chosen by the server author; "
                "a placeholder version or a duplicate name is not a defect, just a fact a client shows.",
    }

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print("wrote", OUT)
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
