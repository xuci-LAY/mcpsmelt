#!/usr/bin/env python3
"""How do MCP tools describe their inputs? Counts over every `inputSchema`.

Usage: python3 schema_surface.py
Reads the same 541 tool-listing transcripts as tool_surface.py,
capability_surface.py, annotation_weight.py, instructions_surface.py and
annotation_plausibility.py, and tallies what each tool's top-level
`inputSchema` actually says:

* object vs non-object schema, presence of `properties`
* `additionalProperties` (false / true / schema / absent)
* `required` lists, including names that are not declared in `properties`
* whether each property has a description, its declared type, `enum`, `default`
* counts of tools with no parameters, or with every parameter optional

Writes data/schema_surface.json.

This describes the declared surface only. A permissive schema can be a
deliberate choice (pass-through proxies, free-form content), and a strict
schema does not make a tool safe. A snapshot, not a score.
"""
import collections
import glob
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
FINDINGS = os.path.join(HERE, "findings")
OUT = os.path.join(HERE, "data", "schema_surface.json")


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


def pct(n, d):
    return round(100.0 * n / d, 1) if d else None


def type_of(prop):
    if not isinstance(prop, dict):
        return "malformed"
    t = prop.get("type")
    if isinstance(t, str):
        return t
    if isinstance(t, list):
        return "multi:" + "+".join(sorted(str(x) for x in t))
    if "anyOf" in prop or "oneOf" in prop:
        return "anyOf/oneOf"
    if "$ref" in prop:
        return "$ref"
    return "untyped"


def main():
    servers = 0
    tools_total = 0
    schema_types = collections.Counter()
    props_count = collections.Counter()  # bucket
    props_buckets = collections.OrderedDict(
        [("0", 0), ("1-2", 0), ("3-5", 0), ("6-10", 0), ("11-25", 0), ("26+", 0)]
    )
    no_props_key = 0
    empty_props = 0
    addl = collections.Counter()
    required_state = collections.Counter()  # none / empty / nonempty
    dangling_tools = 0
    dangling_servers = set()
    dangling_examples = []
    required_total = 0
    props_total = 0
    props_no_desc = 0
    props_short_desc = 0
    prop_types = collections.Counter()
    props_enum = 0
    props_default = 0
    props_required_set = 0
    deepest_tools = collections.Counter()
    all_optional_tools = 0
    tools_with_required = 0
    servers_with_dangling = 0
    per_server_props = []
    non_object = []
    huge_schema = []  # tools with >25 properties
    props_per_tool_max = 0

    for cf in sorted(glob.glob(os.path.join(FINDINGS, "*.check.json"))):
        try:
            d = json.load(open(cf, encoding="utf-8"))
        except (ValueError, OSError):
            continue
        if not (d.get("ok") and d.get("tools")):
            continue
        servers += 1
        slug = os.path.basename(cf)[: -len(".check.json")]
        for t in parse_tools(os.path.join(FINDINGS, slug + ".raw.jsonl")):
            if not isinstance(t, dict):
                continue
            tools_total += 1
            s = t.get("inputSchema")
            if not isinstance(s, dict):
                schema_types["missing"] += 1
                continue
            st = s.get("type")
            schema_types[str(st) if isinstance(st, str) else ("missing" if st is None else "non-str")] += 1
            if st != "object":
                if len(non_object) < 25:
                    non_object.append({"server": slug, "tool": t.get("name"), "schema": json.dumps(s)[:160]})
            props = s.get("properties")
            if props is None:
                no_props_key += 1
                props = {}
            elif not isinstance(props, dict):
                schema_types["properties-not-object"] += 1
                props = {}
            n = len(props)
            if n == 0:
                empty_props += 1
            if n > props_per_tool_max:
                props_per_tool_max = n
            if n > 25:
                huge_schema.append({"server": slug, "tool": t.get("name") or "", "properties": n})
            for k, lo, hi in (
                ("0", 0, 0), ("1-2", 1, 2), ("3-5", 3, 5),
                ("6-10", 6, 10), ("11-25", 11, 25), ("26+", 26, 10**9),
            ):
                if lo <= n <= hi:
                    props_buckets[k] += 1
                    break
            ap = s.get("additionalProperties", None)
            if "additionalProperties" not in s:
                addl["absent"] += 1
            elif ap is False:
                addl["false"] += 1
            elif ap is True:
                addl["true"] += 1
            elif isinstance(ap, dict):
                addl["schema"] += 1
            else:
                addl["other"] += 1

            req = s.get("required")
            req_list = req if isinstance(req, list) else []
            if "required" not in s:
                required_state["absent"] += 1
            elif not req_list:
                required_state["empty"] += 1
            else:
                required_state["nonempty"] += 1
                tools_with_required += 1
            req_set = set(str(x) for x in req_list)
            dangling = [r for r in req_set if r not in props]
            if dangling:
                dangling_tools += 1
                dangling_servers.add(slug)
                if len(dangling_examples) < 30:
                    dangling_examples.append(
                        {"server": slug, "tool": t.get("name"), "dangling": sorted(dangling)[:6],
                         "declared_properties": sorted(props)[:10]}
                    )
            required_total += len(req_set)

            for k, v in props.items():
                props_total += 1
                if not isinstance(v, dict):
                    prop_types["malformed"] += 1
                    continue
                desc = v.get("description")
                if not isinstance(desc, str) or not desc.strip():
                    props_no_desc += 1
                elif len(desc.strip()) < 20:
                    props_short_desc += 1
                prop_types[type_of(v)] += 1
                if "enum" in v:
                    props_enum += 1
                if "default" in v:
                    props_default += 1
                if k in req_set:
                    props_required_set += 1

            if n > 0 and not req_set:
                all_optional_tools += 1
            per_server_props.append(n)

    per_server_props.sort()
    buckets_total = sum(props_buckets.values())
    out = {
        "generated_from": "findings/*.check.json + *.raw.jsonl for the 541 tool-listing transcripts",
        "servers_listing_tools": servers,
        "tools_total": tools_total,
        "schema_type": dict(schema_types.most_common()),
        "properties": {
            "tools_without_properties_key": no_props_key,
            "tools_with_zero_properties": empty_props,
            "percent_zero_properties": pct(empty_props, tools_total),
            "buckets": {k: {"tools": v, "percent": pct(v, buckets_total)} for k, v in props_buckets.items()},
            "properties_total": props_total,
            "max_properties_in_one_tool": props_per_tool_max,
            "tools_with_more_than_25_properties": len(huge_schema),
            "largest_examples": sorted(huge_schema, key=lambda r: -r["properties"])[:10],
        },
        "additionalProperties": {
            "counts": dict(addl),
            "percent_strict_false": pct(addl["false"], tools_total),
            "percent_absent": pct(addl["absent"], tools_total),
        },
        "required": {
            "state_counts": dict(required_state),
            "tools_with_required": tools_with_required,
            "tools_with_properties_but_all_optional": all_optional_tools,
            "percent_tools_with_properties_but_all_optional": pct(all_optional_tools, tools_total - empty_props),
            "required_names_total": required_total,
            "tools_with_undeclared_required": dangling_tools,
            "servers_with_undeclared_required": len(dangling_servers),
            "examples_undeclared_required": dangling_examples,
        },
        "property_details": {
            "total": props_total,
            "without_description": props_no_desc,
            "percent_without_description": pct(props_no_desc, props_total),
            "description_shorter_than_20_chars": props_short_desc,
            "percent_description_shorter_than_20_chars": pct(props_short_desc, props_total),
            "types": dict(prop_types.most_common()),
            "with_enum": props_enum,
            "with_default": props_default,
            "listed_in_required": props_required_set,
        },
        "non_object_schema_examples": non_object,
        "note": (
            "Declared surface only: no tool was called. additionalProperties absent does not mean "
            "extra keys are accepted by the server's own validation; it means the schema does not say. "
            "A permissive or strict schema is not a safety verdict."
        ),
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1, ensure_ascii=False)
        fh.write("\n")
    print(json.dumps({k: out[k] for k in ("schema_type", "additionalProperties", "required")}, indent=1))
    print(json.dumps(out["properties"], indent=1)[:1500])
    print(json.dumps(out["property_details"], indent=1))


if __name__ == "__main__":
    main()
