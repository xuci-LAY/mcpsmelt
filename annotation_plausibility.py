#!/usr/bin/env python3
"""Compare `readOnlyHint` with the first verb in each tool's name.

Usage: python3 annotation_plausibility.py
Reads the same 541 tool-listing transcripts as tool_surface.py,
capability_surface.py, annotation_weight.py and instructions_surface.py, and
cross-tabulates each tool's `annotations.readOnlyHint` value against a
heuristic classification of the first word of its name:

* read     - verbs that strongly suggest inspection (get, list, search, read, ...)
* write    - verbs that strongly suggest a mutation (create, delete, update, ...)
* produce  - verbs that build or render something (generate, render, draw, ...)
* other    - anything else, including names that are not verb-first

Also counts the explicitly contradictory pair `readOnlyHint: true` with
`destructiveHint: true`, and lists the tools whose names suggest writing while
the server marks them read-only.

Writes data/annotation_plausibility.json.

Notes
-----
* A tool name is not a specification and the first word is not proof of what
  the tool does. Many `generate_*` / `render_*` tools are pure and some
  mutating tools have nouns for names. These counts are a plausibility check
  for a self-reported hint, not a defect list: nothing here was called to
  confirm the behaviour, and a mismatch in either direction can be intentional.
* Counts are a snapshot, not a quality score.
"""
import collections
import glob
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
FINDINGS = os.path.join(HERE, "findings")
OUT = os.path.join(HERE, "data", "annotation_plausibility.json")

READ_VERBS = set(
    "get list search read fetch find query show view describe inspect count lookup retrieve "
    "browse scan preview explain summarize analyze validate verify ping whoami diff compare "
    "stats status info grep ls enumerate resolve rank suggest recommend estimate calculate "
    "convert parse extract download dump check test health".split()
)
WRITE_VERBS = set(
    "create delete remove update set add insert send post put submit apply write edit publish "
    "push merge close cancel upload import move rename replace patch modify drop clear reset "
    "restart stop start kill terminate install uninstall enable disable grant revoke share "
    "invite assign attach detach commit deploy schedule trigger save append buy pay charge "
    "refund book reserve order register login logout authenticate authorize init initialize "
    "fix migrate upsert archive restore backup reject approve reply notify alert emit track "
    "play pause resume".split()
)
PRODUCE_VERBS = set(
    "generate render draw build compile format plot record make synthesize transcribe translate".split()
)
CLASSES = ("read", "write", "produce", "other")


def first_verb(name):
    n = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", name or "").lower()
    parts = re.split(r"[^a-z0-9]+", n)
    return parts[0] if parts and parts[0] else ""


def classify(verb):
    if verb in READ_VERBS:
        return "read"
    if verb in WRITE_VERBS:
        return "write"
    if verb in PRODUCE_VERBS:
        return "produce"
    return "other"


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


def p_(n, d):
    return round(100.0 * n / d, 1) if d else None


def main():
    servers = 0
    tools_total = 0
    hint_state = ("true", "false", "absent")
    cross = {s: collections.Counter() for s in hint_state}
    verb_counts = {s: collections.Counter() for s in hint_state}
    contradictory = {"tools": 0, "servers": []}
    flagged = []  # readOnlyHint:true with a write/produce verb
    flagged_servers = collections.defaultdict(list)
    false_with_read = []
    false_read_servers = set()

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
            name = t.get("name") or ""
            a = t.get("annotations")
            a = a if isinstance(a, dict) else {}
            ro = a.get("readOnlyHint")
            state = "true" if ro is True else "false" if ro is False else "absent"
            verb = first_verb(name)
            cls = classify(verb)
            tools_total += 1
            cross[state][cls] += 1
            verb_counts[state][verb] += 1
            if ro is True and a.get("destructiveHint") is True:
                contradictory["tools"] += 1
                if slug not in contradictory["servers"]:
                    contradictory["servers"].append(slug)
            if ro is True and cls in ("write", "produce"):
                flagged.append(
                    {
                        "server": slug,
                        "tool": name,
                        "first_verb": verb,
                        "verb_class": cls,
                        "description": (t.get("description") or "")[:160],
                    }
                )
                flagged_servers[slug].append(name)
            if ro is False and cls == "read":
                false_read_servers.add(slug)
                if len(false_with_read) < 200:
                    false_with_read.append({"server": slug, "tool": name, "first_verb": verb})

    ro_true = cross["true"]
    flagged_sorted = sorted(flagged, key=lambda r: (r["verb_class"] != "write", r["server"], r["tool"]))

    out = {
        "generated_from": "findings/*.check.json + *.raw.jsonl for the 541 tool-listing transcripts",
        "servers_listing_tools": servers,
        "tools_total": tools_total,
        "name_heuristic": {
            "method": "first word of the tool name, split on _ - . and camelCase; matched against fixed verb lists",
            "read_verbs": sorted(READ_VERBS),
            "write_verbs": sorted(WRITE_VERBS),
            "produce_verbs": sorted(PRODUCE_VERBS),
        },
        "contradictory_annotations": {
            "readOnlyHint_true_and_destructiveHint_true": {
                "tools": contradictory["tools"],
                "servers": len(contradictory["servers"]),
                "server_slugs": contradictory["servers"][:20],
            },
        },
        "by_readOnlyHint": {},
        "readOnlyHint_true_with_write_or_produce_verb": {
            "tools": len(flagged),
            "servers": len(flagged_servers),
            "by_verb_class": dict(collections.Counter(r["verb_class"] for r in flagged)),
            "by_first_verb": dict(collections.Counter(r["first_verb"] for r in flagged).most_common()),
            "examples_write_verbs": [r for r in flagged_sorted if r["verb_class"] == "write"],
            "examples_produce_verbs_top": [r for r in flagged_sorted if r["verb_class"] == "produce"][:20],
        },
        "readOnlyHint_false_with_read_verb": {
            "tools": cross["false"]["read"],
            "servers": len(false_read_servers),
            "examples": false_with_read[:25],
        },
        "note": "Tool names are not a specification and the first word is not proof of behaviour: many "
        "generate_*/render_* tools are pure, and mutating tools can have noun names. Nothing in the "
        "flagged list was called to confirm what it does. A hint that disagrees with a name is not a "
        "defect; a hint is a server self-report. Snapshot, not a quality score.",
    }

    # destructiveHint breakdown for readOnlyHint:true tools (needs second pass
    # over the same transcripts, cheap enough to fold into a small re-read).
    dh_counts = collections.Counter()
    for cf in sorted(glob.glob(os.path.join(FINDINGS, "*.check.json"))):
        try:
            d = json.load(open(cf, encoding="utf-8"))
        except (ValueError, OSError):
            continue
        if not (d.get("ok") and d.get("tools")):
            continue
        slug = os.path.basename(cf)[: -len(".check.json")]
        for t in parse_tools(os.path.join(FINDINGS, slug + ".raw.jsonl")):
            if not isinstance(t, dict):
                continue
            a = t.get("annotations") if isinstance(t.get("annotations"), dict) else {}
            if a.get("readOnlyHint") is True:
                dh = a.get("destructiveHint")
                dh_counts["true" if dh is True else "false" if dh is False else "omitted"] += 1
    out["contradictory_annotations"]["destructiveHint_when_readOnlyHint_true"] = {
        "true": dh_counts["true"],
        "false": dh_counts["false"],
        "omitted": dh_counts["omitted"],
    }

    for s in hint_state:
        out["by_readOnlyHint"][s] = {
            "tools": sum(cross[s].values()),
            "percent_of_tools": p_(sum(cross[s].values()), tools_total),
            **{f"name_{c}": cross[s][c] for c in CLASSES},
            "first_verbs_top": dict(verb_counts[s].most_common(12)),
        }

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print("wrote", OUT)
    print(json.dumps({k: v for k, v in out.items() if k not in ("name_heuristic",)}, ensure_ascii=False, indent=1)[:4000])


if __name__ == "__main__":
    main()