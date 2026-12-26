#!/usr/bin/env python3
"""mcpsmelt MCP server — check an MCP server before handing it your keys.

A zero-dependency Model Context Protocol server (stdio, newline-delimited JSON-RPC 2.0)
that answers questions from the 980-server mcpsmelt ledger: what was found, what the
evidence file is, and what the repro command looks like. It also serves the transport
surface table (data/transport_surface.json): which servers opened a port, on what address,
with what auth, Host/Origin guard and CORS. A seventh tool, download_rank_gap, summarises how much
of the npm / PyPI "MCP top" download lists was actually probed and what the unprobed remainder is.

Run:  python3 mcp_server.py
Data: data/ledger.json (generated from LEDGER.md by export_ledger.py), findings/

Design notes:
- Unknown tool name -> JSON-RPC error -32602 (what we ask of other servers; see CASES.md Case 007).
- Bad arguments -> tool result with isError: true (MCP 2025-06-18 Tools / Error handling).
- Everything is read-only. This server never launches another MCP server; it only reads files
  in this repository (data/ledger.json, data/transport_surface.json, findings/).
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
SERVER_INFO = {"name": "mcpsmelt", "title": "mcpsmelt — ledger lookup", "version": "0.1.1"}
PROTOCOLS = ("2025-06-18", "2025-03-26", "2024-11-05")
INSTRUCTIONS = (
    "Read-only lookup over the mcpsmelt ledger: 980 MCP servers from npm and PyPI, each run "
    "through the same local read-only probe harness. 'clean' means no probe fired, NOT that "
    "the server is certified safe. Findings carry a repro and a raw JSON-RPC transcript in "
    "findings/. Use lookup_server first; get_evidence for the raw transcript. "
    "transport_surface returns listen address, auth, Host/Origin guard and CORS for the 21 servers that opened a port. "
    "download_rank_gap summarises the npm and PyPI top-download lists: how many servers were probed, how much download share they carry, and what kind of packages the unprobed remainder is."
)

# Evidence files whose path is not written in the ledger note.
EVIDENCE_FALLBACK = {
    "@modelcontextprotocol/server-pdf": ["findings/server-pdf.transport.txt", "findings/pdf-check.check.json", "findings/pdf-check.raw.jsonl"],
    "@fanyangmeng/ghost-mcp": ["findings/ghost-mcp.check.json"],
    "@noves/noves-mcp-server": ["findings/noves__noves-mcp-server.check.json"],
    "@popstas/planfix-mcp-server": ["findings/popstas__planfix-mcp-server.check.json"],
}

VERDICT_HELP = {
    "clean": "probes ran, nothing fired (not a security certificate)",
    "finding": "reproducible defect with a raw transcript",
    "by_design": "behaved as its schema/README says — not counted as a finding",
    "needs_credentials": "could not be started without real credentials (not tested)",
    "wont_start": "package/server failed to start (not tested)",
    "timeout": "started but never answered initialize (not tested)",
    "does_not_exist": "npm/PyPI name did not resolve",
}

STATE = {"ledger": None, "error": None, "transport": None, "transport_error": None, "coverage": {}, "coverage_error": {}, "pack": None, "pack_bytes": None, "pack_error": None}


def load_ledger():
    if STATE["ledger"] is not None or STATE["error"] is not None:
        return STATE["ledger"]
    candidates = [
        os.environ.get("MCPSMELT_LEDGER"),
        os.path.join(ROOT, "data", "ledger.json"),
        os.path.join(os.getcwd(), "data", "ledger.json"),
    ]
    for p in candidates:
        if p and os.path.isfile(p):
            try:
                with open(p, encoding="utf-8") as fh:
                    STATE["ledger"] = json.load(fh)
                return STATE["ledger"]
            except Exception as exc:  # noqa: BLE001
                STATE["error"] = f"could not parse {p}: {exc}"
                return None
    STATE["error"] = "data/ledger.json not found (set MCPSMELT_LEDGER or run from the repo root)"
    return None


def load_transport():
    if STATE["transport"] is not None or STATE["transport_error"] is not None:
        return STATE["transport"]
    candidates = [
        os.environ.get("MCPSMELT_TRANSPORT"),
        os.path.join(ROOT, "data", "transport_surface.json"),
        os.path.join(os.getcwd(), "data", "transport_surface.json"),
    ]
    for p in candidates:
        if p and os.path.isfile(p):
            try:
                with open(p, encoding="utf-8") as fh:
                    STATE["transport"] = json.load(fh)
                return STATE["transport"]
            except Exception as exc:  # noqa: BLE001
                STATE["transport_error"] = f"could not parse {p}: {exc}"
                return None
    STATE["transport_error"] = "data/transport_surface.json not found (set MCPSMELT_TRANSPORT or run from the repo root)"
    return None


def load_pack():
    """Condensed evidence for finding rows (data/evidence_pack.json); used when the
    per-server findings/*.check.json is not shipped in the installed wheel."""
    if STATE["pack"] is not None or STATE["pack_error"] is not None:
        return STATE["pack"]
    candidates = [
        os.environ.get("MCPSMELT_EVIDENCE_PACK"),
        os.path.join(ROOT, "data", "evidence_pack.json"),
        os.path.join(os.getcwd(), "data", "evidence_pack.json"),
    ]
    for p in candidates:
        if p and os.path.isfile(p):
            try:
                with open(p, encoding="utf-8") as fh:
                    raw = fh.read()
                STATE["pack"] = json.loads(raw).get("servers", {})
                STATE["pack_bytes"] = len(raw.encode("utf-8"))
                return STATE["pack"]
            except Exception as exc:  # noqa: BLE001
                STATE["pack_error"] = f"could not parse {p}: {exc}"
                return None
    STATE["pack_error"] = "data/evidence_pack.json not found"
    return None


COVERAGE_FILES = {"npm": "top_coverage.json", "pypi": "pypi_coverage.json"}


def load_coverage(registry):
    if registry in STATE["coverage"] or registry in STATE["coverage_error"]:
        return STATE["coverage"].get(registry)
    fname = COVERAGE_FILES[registry]
    candidates = [
        os.path.join(os.environ.get("MCPSMELT_COVERAGE_DIR") or "", fname),
        os.path.join(ROOT, "data", fname),
        os.path.join(os.getcwd(), "data", fname),
    ]
    for p in candidates:
        if p and os.path.isfile(p):
            try:
                with open(p, encoding="utf-8") as fh:
                    STATE["coverage"][registry] = json.load(fh)
                return STATE["coverage"][registry]
            except Exception as exc:  # noqa: BLE001
                STATE["coverage_error"][registry] = f"could not parse {p}: {exc}"
                return None
    STATE["coverage_error"][registry] = f"data/{fname} not found (set MCPSMELT_COVERAGE_DIR or run from the repo root)"
    return None


def tool_download_rank_gap(args):
    args = args or {}
    registry = args.get("registry")
    top = args.get("top", 10)
    if not isinstance(top, int) or isinstance(top, bool) or top < 1 or top > 50:
        raise ToolError("'top' must be an integer between 1 and 50")
    if registry is not None and registry not in COVERAGE_FILES:
        raise ToolError("'registry' must be one of: npm, pypi")
    regs = [registry] if registry else ["npm", "pypi"]
    lines = []
    structured = {}
    for reg in regs:
        data = load_coverage(reg)
        if not data:
            raise ToolError(STATE["coverage_error"].get(reg) or f"{reg} coverage not loaded")
        unprobed = data.get("unprobed", [])
        summary = {
            "top_n": data.get("top_n"),
            "total_weekly_downloads": data.get("total_weekly_downloads"),
            "probed_servers": data.get("probed_servers"),
            "probed_weekly_downloads": data.get("probed_weekly_downloads"),
            "probed_share_of_servers": data.get("probed_share_of_servers"),
            "probed_share_of_downloads": data.get("probed_share_of_downloads"),
            "by_verdict": data.get("by_verdict"),
            "unprobed_breakdown": data.get("unprobed_breakdown"),
            "top_unprobed": unprobed[:top],
        }
        structured[reg] = summary
        lines.append(f"## {reg} — top {data.get('top_n')} packages by weekly downloads, {data.get('total_weekly_downloads'):,}/week in total")
        lines.append("")
        lines.append(f"- probed: {data.get('probed_servers')} server(s) ({data.get('probed_share_of_servers')}%), carrying {data.get('probed_weekly_downloads'):,}/week ({data.get('probed_share_of_downloads')}% of downloads)")
        bd = data.get("unprobed_breakdown", {})
        lines.append("- unprobed remainder, by kind:")
        for kind, v in bd.items():
            share = v.get("share_of_unprobed_downloads")
            share_total = v.get("share_of_total_downloads")
            extra = f", {share_total}% of all downloads in the list" if share_total is not None else ""
            lines.append(f"  - {kind}: {v.get('servers')} package(s), {v.get('weekly_downloads'):,}/week ({share}% of the unprobed downloads{extra})")
        if unprobed:
            lines.append(f"- largest unprobed packages (top {min(top, len(unprobed))} of {len(unprobed)}):")
            for u in unprobed[:top]:
                lines.append(f"  - `{u.get('server')}` — {u.get('weekly_downloads'):,}/week, {u.get('gap_kind')} (verdict: {u.get('verdict')})")
        lines.append("")
    lines.append("Source: data/top_coverage.json (npm, python3 top_coverage.py) and data/pypi_coverage.json (PyPI, python3 pypi_coverage.py). npm download counts are a better proxy for server usage than PyPI's, which mostly counts SDK dependencies. See ANALYSIS.md, sections 'The top 100 by downloads' and 'The PyPI \'MCP top list\' is 96% SDK, not servers'.")
    return "\n".join(lines), structured


def ledger_rows():
    led = load_ledger()
    if not led:
        return []
    return led.get("rows", [])


def ledger_summary():
    led = load_ledger()
    if not led:
        return {}
    return led.get("summary", {})


def evidence_files(row, shipped_only=True):
    note = row.get("note") or ""
    files = re.findall(r"findings/[A-Za-z0-9_.\-]+", note)
    for f in EVIDENCE_FALLBACK.get(row.get("server", ""), []):
        if f not in files:
            files.append(f)
    if not files and row.get("verdict") == "finding":
        slug = row["server"].lstrip("@").replace("/", "__")
        for cand in (f"findings/{slug}.check.json", f"findings/{slug}.raw.jsonl"):
            if (not shipped_only) or os.path.isfile(os.path.join(ROOT, cand)):
                files.append(cand)
    if not shipped_only:
        return files
    return [f for f in files if os.path.isfile(os.path.join(ROOT, f))]


def row_public(row):
    out = {
        "server": row.get("server"),
        "ecosystem": row.get("ecosystem"),
        "weekly_downloads": row.get("weekly_downloads"),
        "tools": row.get("tools"),
        "verdict": row.get("verdict"),
        "verdict_raw": row.get("verdict_raw"),
        "note": row.get("note"),
    }
    if row.get("severity"):
        out["severity"] = row["severity"]
    out["evidence_files"] = evidence_files(row)
    return out


def row_line(row):
    dl = row.get("weekly_downloads")
    dl_txt = f"{dl:,}/week" if isinstance(dl, int) and dl >= 0 else "downloads unknown"
    tools = row.get("tools")
    tools_txt = f"{tools} tools" if isinstance(tools, int) else "tools unknown"
    sev = f" [{row['severity']}]" if row.get("severity") else ""
    return f"- `{row['server']}` ({row.get('ecosystem')}, {dl_txt}, {tools_txt}) — **{row.get('verdict')}**{sev}\n  {row.get('note') or ''}"


def _norm(s):
    return (s or "").strip().lower()


def find_rows(name, exact=False):
    q = _norm(name)
    rows = ledger_rows()
    exact_hits = [r for r in rows if _norm(r.get("server")) == q]
    if exact_hits or exact:
        return exact_hits
    base = q.lstrip("@").replace("/", "__")
    exact_hits = [r for r in rows if _norm(r.get("server")).lstrip("@").replace("/", "__") == base]
    if exact_hits:
        return exact_hits
    return [r for r in rows if q in _norm(r.get("server"))]


# ---------------------------------------------------------------- tools


def tool_ledger_summary(args):
    led = load_ledger()
    if not led:
        raise ToolError(STATE["error"] or "ledger not loaded")
    s = led.get("summary", {})
    c = s.get("counts", {})
    lines = [
        "# mcpsmelt ledger summary",
        f"- rows: {s.get('total_rows')} ({s.get('servers')} servers + 1 name that does not resolve)",
        f"- clean (probed): {c.get('clean')}",
        f"- findings: {c.get('findings')} (medium {c.get('findings_medium')}, low {c.get('findings_low')})",
        f"- not a finding (by design): {c.get('by_design')}",
        f"- untested: {c.get('untested')} (needs_credentials {c.get('needs_credentials')}, won't_start {c.get('wont_start')}, timeout {c.get('timeout')})",
        f"- listed weekly downloads (rows with a count): {s.get('weekly_downloads_sum_of_listed_rows'):,}; median {s.get('weekly_downloads_median'):,}",
        "",
        "Verdicts: " + "; ".join(f"{k} = {v}" for k, v in VERDICT_HELP.items()),
        "",
        "Note: " + str(s.get("note", "")),
    ]
    return "\n".join(lines), {"summary": s, "verdict_help": VERDICT_HELP}


def tool_lookup_server(args):
    if not args or not isinstance(args.get("name"), str) or not args["name"].strip():
        raise ToolError("'name' is required (string), e.g. '@modelcontextprotocol/server-pdf' or 'mysql-mcp-server'")
    name = args["name"].strip()
    exact = bool(args.get("exact", False))
    hits = find_rows(name, exact=exact)
    if not hits:
        text = f"No server matching `{name}` in the {ledger_summary().get('servers', '')}-server ledger. Try search_servers with a substring or a verdict filter."
        return text, {"found": False, "query": name}
    if len(hits) > 1:
        exact_hit = [r for r in hits if _norm(r.get("server")) == _norm(name)]
        if exact_hit:
            hits = exact_hit
    shown = hits[:25]
    lines = [f"# {len(hits)} match(es) for `{name}`", ""]
    lines += [row_line(r) for r in shown]
    if len(hits) > 25:
        lines.append(f"\n… {len(hits) - 25} more — narrow the name.")
    lines.append("\nNext: `get_evidence` with the exact server name to read the raw transcript.")
    return "\n".join(lines), {"found": True, "count": len(hits), "matches": [row_public(r) for r in shown]}


def tool_search_servers(args):
    args = args or {}
    rows = ledger_rows()
    q = _norm(args.get("query"))
    verdict = _norm(args.get("verdict"))
    severity = _norm(args.get("severity"))
    ecosystem = _norm(args.get("ecosystem"))
    min_dl = args.get("min_weekly_downloads")
    limit = args.get("limit", 20)
    sort = args.get("sort", "downloads")
    if not isinstance(limit, int) or limit < 1 or limit > 100:
        raise ToolError("'limit' must be an integer between 1 and 100")
    if min_dl is not None and (not isinstance(min_dl, int) or min_dl < 0):
        raise ToolError("'min_weekly_downloads' must be a non-negative integer")
    valid_verdicts = set(VERDICT_HELP)
    if verdict and verdict not in valid_verdicts:
        raise ToolError(f"unknown verdict '{verdict}'. One of: {', '.join(sorted(valid_verdicts))}")
    out = []
    for r in rows:
        if q and q not in _norm(r.get("server")) and q not in _norm(r.get("note")):
            continue
        if verdict and _norm(r.get("verdict")) != verdict:
            continue
        if severity and _norm(r.get("severity")) != severity:
            continue
        if ecosystem and _norm(r.get("ecosystem")) != ecosystem:
            continue
        if min_dl is not None:
            dl = r.get("weekly_downloads")
            if not isinstance(dl, int) or dl < min_dl:
                continue
        out.append(r)
    if sort == "downloads":
        out.sort(key=lambda r: (r.get("weekly_downloads") if isinstance(r.get("weekly_downloads"), int) else -1), reverse=True)
    elif sort == "name":
        out.sort(key=lambda r: _norm(r.get("server")))
    total = len(out)
    shown = out[:limit]
    lines = [f"# search_servers: {total} match(es), showing {len(shown)}", ""]
    lines += [row_line(r) for r in shown] or ["(none)"]
    return "\n".join(lines), {"total": total, "returned": len(shown), "results": [row_public(r) for r in shown]}


def tool_list_findings(args):
    args = args or {}
    severity = _norm(args.get("severity"))
    ecosystem = _norm(args.get("ecosystem"))
    if severity and severity not in ("medium", "low"):
        raise ToolError("'severity' must be 'medium' or 'low'")
    rows = [r for r in ledger_rows() if r.get("verdict") == "finding"]
    if severity:
        rows = [r for r in rows if _norm(r.get("severity")) == severity]
    if ecosystem:
        rows = [r for r in rows if _norm(r.get("ecosystem")) == ecosystem]
    rows.sort(key=lambda r: (r.get("weekly_downloads") if isinstance(r.get("weekly_downloads"), int) else -1), reverse=True)
    total_dl = sum(r["weekly_downloads"] for r in rows if isinstance(r.get("weekly_downloads"), int))
    lines = [f"# {len(rows)} finding(s) · {total_dl:,} combined weekly downloads", ""]
    lines += [row_line(r) for r in rows] or ["(none)"]
    return "\n".join(lines), {"count": len(rows), "combined_weekly_downloads": total_dl, "findings": [row_public(r) for r in rows]}


def tool_get_evidence(args):
    if not args or not isinstance(args.get("name"), str) or not args["name"].strip():
        raise ToolError("'name' is required (string), e.g. 'mysql-mcp-server'")
    name = args["name"].strip()
    include_raw = bool(args.get("include_raw", False))
    hits = find_rows(name)
    exact_hit = [r for r in hits if _norm(r.get("server")) == _norm(name)]
    if exact_hit:
        hits = exact_hit
    if not hits:
        return f"No server matching `{name}` in the ledger.", {"found": False}
    row = hits[0]
    files = evidence_files(row)
    pack = load_pack() or {}
    pack_entry = pack.get(row["server"])
    if pack_entry and not any(f.endswith(".check.json") for f in files):
        # the per-server check.json is not shipped in this install: serve the condensed pack
        pass
    else:
        pack_entry = None
    if not files and not pack_entry:
        linked = evidence_files(row, shipped_only=False)
        if linked:
            return (
                f"`{row['server']}` ({row['verdict']}) has evidence file(s) linked in the ledger ({', '.join(linked)}), "
                f"but they are not shipped in this install and not covered by data/evidence_pack.json — "
                f"see LEDGER.md / CASES.md for the write-up.",
                {"found": True, "server": row["server"], "verdict": row.get("verdict"), "evidence_files": [], "files": [], "linked_but_not_shipped": linked},
            )
        return (
            f"`{row['server']}` ({row['verdict']}) has no evidence file linked in the ledger note — "
            f"see LEDGER.md / CASES.md for the write-up.",
            {"found": True, "server": row["server"], "verdict": row.get("verdict"), "evidence_files": [], "files": []},
        )
    parts = [f"# Evidence for `{row['server']}` — {row.get('verdict_raw')}", "", f"note: {row.get('note') or ''}", ""]
    bundle = {"found": True, "server": row["server"], "verdict": row.get("verdict"), "files": []}
    for rel in files:
        path = os.path.join(ROOT, rel)
        try:
            size = os.path.getsize(path)
        except OSError:
            continue
        entry = {"path": rel, "bytes": size}
        if rel.endswith(".check.json"):
            try:
                with open(path, encoding="utf-8") as fh:
                    j = json.load(fh)
                entry["ok"] = j.get("ok")
                entry["cmd"] = j.get("cmd")
                entry["error"] = j.get("error")
                fs = j.get("all_findings") or j.get("findings") or []
                entry["findings"] = [
                    {"id": f.get("id"), "severity": f.get("severity"), "subject": f.get("subject"),
                     "detail": f.get("detail"), "evidence": (f.get("evidence") or "")[:1500]}
                    for f in fs
                ]
                parts.append(f"## {rel}")
                parts.append(f"cmd: `{j.get('cmd')}`")
                for f in entry["findings"]:
                    parts.append(f"- **{f.get('id')}** ({f.get('severity')}) — {f.get('detail')}")
                    if f.get("evidence"):
                        parts.append("  evidence: `" + f["evidence"][:600].replace("\n", " ") + "`")
                parts.append("")
            except Exception as exc:  # noqa: BLE001
                entry["parse_error"] = str(exc)
        elif rel.endswith(".raw.jsonl"):
            entry["lines"] = sum(1 for _ in open(path, encoding="utf-8", errors="replace"))
            parts.append(f"## {rel} — {entry['lines']} transcript lines (send / recv / stderr)")
            if include_raw:
                with open(path, encoding="utf-8", errors="replace") as fh:
                    excerpt = []
                    for i, line in enumerate(fh):
                        if i >= 60:
                            break
                        excerpt.append(line.rstrip("\n")[:700])
                entry["excerpt"] = excerpt
                parts.append("```jsonl")
                parts += excerpt
                parts.append("```")
                parts.append("")
        elif rel.endswith((".txt", ".md")):
            try:
                with open(path, encoding="utf-8", errors="replace") as fh:
                    text = fh.read(4000)
            except OSError:
                text = ""
            entry["excerpt_chars"] = min(len(text), 2000)
            parts.append(f"## {rel} — {size} bytes")
            parts.append("```")
            parts.append(text[:2000].rstrip())
            parts.append("```")
            parts.append("")
        else:
            parts.append(f"## {rel} — see file ({size} bytes)")
            parts.append("")
        bundle["files"].append(entry)
    if pack_entry is not None:
        pf = [
            {"id": f.get("id"), "severity": f.get("severity"), "subject": f.get("subject"),
             "detail": f.get("detail"), "evidence": (f.get("evidence") or "")[:1500]}
            for f in (pack_entry.get("findings") or [])
        ]
        parts.append(f"## {pack_entry.get('source') or 'findings/<slug>.check.json'} (condensed from data/evidence_pack.json)")
        parts.append(f"cmd: `{pack_entry.get('cmd')}` · ok: {pack_entry.get('ok')} · error: {pack_entry.get('error')}")
        for f in pf:
            parts.append(f"- **{f.get('id')}** ({f.get('severity')}) — {f.get('subject')}: {f.get('detail')}")
            if f.get("evidence"):
                parts.append("  evidence: `" + f["evidence"][:600].replace("\n", " ") + "`")
        parts.append("")
        bundle["files"].append({"path": "data/evidence_pack.json", "source": pack_entry.get("source"),
                                "bytes": STATE.get("pack_bytes"), "ok": pack_entry.get("ok"),
                                "cmd": pack_entry.get("cmd"), "error": pack_entry.get("error"),
                                "findings": pf})
    parts.append("Reproduce locally: `python3 check.py --name <slug> --cmd \"<cmd>\"` (see ANALYSIS.md).")
    return "\n".join(parts), bundle


def tool_transport_surface(args):
    args = args or {}
    data = load_transport()
    if not data:
        raise ToolError(STATE["transport_error"] or "transport surface not loaded")
    servers = data.get("servers", [])
    name = _norm(args.get("name"))
    verdict = _norm(args.get("verdict"))
    if verdict and verdict not in ("finding", "by_design", "clean", "timeout"):
        raise ToolError("'verdict' must be one of: finding, by_design, clean, timeout")
    out = []
    for s in servers:
        if name and name not in _norm(s.get("server")):
            continue
        if verdict and _norm(s.get("ledger_verdict")) != verdict:
            continue
        out.append(s)
    out.sort(key=lambda s: (s.get("weekly_downloads") if isinstance(s.get("weekly_downloads"), int) else -1), reverse=True)
    lines = [
        f"# transport surface: {len(out)} of {len(servers)} server(s) that opened a port",
        "",
        str(data.get("note", "")),
        "",
        "Verdict is judged against what the server documents: a proxy that advertises --host 0.0.0.0 is by_design; a loopback tool that answers a foreign Host header is a finding.",
        "",
    ]
    for s in out:
        lines.append(
            f"- `{s.get('server')}` ({s.get('ecosystem')}, {s.get('weekly_downloads')}/week) — **{s.get('ledger_verdict')}**"
            + (f" [{s.get('ledger_severity')}]" if s.get("ledger_severity") else "")
            + f"\n  listen: {s.get('listen')}; auth: {s.get('auth')}; host/origin guard: {s.get('host_origin_guard')}; cors: {s.get('cors')}\n  evidence: {s.get('evidence')}"
        )
    if not out:
        lines.append("(none)")
    lines.append("\nSource: data/transport_surface.json (python3 transport_surface.py). See ANALYSIS.md, section 'When a server opens a port'.")
    return "\n".join(lines), {"total_audited": len(servers), "count": len(out), "servers": out}


class ToolError(Exception):
    pass


TOOLS = [
    {
        "name": "ledger_summary",
        "title": "Ledger summary",
        "description": "Counts for the whole mcpsmelt ledger: how many servers were probed, clean, findings by severity, untested, and what each verdict means.",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
        "annotations": {"readOnlyHint": True, "openWorldHint": False},
    },
    {
        "name": "lookup_server",
        "title": "Look up one MCP server",
        "description": "Return the ledger verdict, weekly downloads, tool count, note and evidence files for an MCP server by npm/PyPI package name (exact or substring).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Package name, e.g. '@modelcontextprotocol/server-pdf' or 'mysql-mcp-server'"},
                "exact": {"type": "boolean", "description": "Only exact package-name matches (default false)."},
            },
            "required": ["name"],
            "additionalProperties": False,
        },
        "annotations": {"readOnlyHint": True, "openWorldHint": False},
    },
    {
        "name": "search_servers",
        "title": "Search the ledger",
        "description": "Filter the 980-server ledger by substring, verdict, severity, ecosystem or minimum weekly downloads. Use this before installing an MCP server: verdict='finding' shows known defects.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Substring matched against package name and note."},
                "verdict": {"type": "string", "enum": sorted(VERDICT_HELP), "description": "clean | finding | by_design | needs_credentials | wont_start | timeout | does_not_exist"},
                "severity": {"type": "string", "enum": ["medium", "low"]},
                "ecosystem": {"type": "string", "enum": ["npm", "pypi"]},
                "min_weekly_downloads": {"type": "integer", "minimum": 0},
                "limit": {"type": "integer", "minimum": 1, "maximum": 100, "description": "Default 20, max 100."},
                "sort": {"type": "string", "enum": ["downloads", "name", "relevance"], "description": "Default downloads."},
            },
            "additionalProperties": False,
        },
        "annotations": {"readOnlyHint": True, "openWorldHint": False},
    },
    {
        "name": "list_findings",
        "title": "List the 24 findings",
        "description": "All servers where a probe fired: reproducible medium/low defects with the note on what happened, sorted by weekly downloads.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "severity": {"type": "string", "enum": ["medium", "low"]},
                "ecosystem": {"type": "string", "enum": ["npm", "pypi"]},
            },
            "additionalProperties": False,
        },
        "annotations": {"readOnlyHint": True, "openWorldHint": False},
    },
    {
        "name": "get_evidence",
        "title": "Get raw evidence for one server",
        "description": "Read the probe evidence for an MCP server: findings detail + evidence string from findings/<slug>.check.json, the raw transport transcript for servers that opened a port (findings/*.transport.txt), and (optionally) an excerpt of the raw JSON-RPC transcript. When the per-server check.json is not shipped in this install, a condensed copy from data/evidence_pack.json is returned instead.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Exact package name as shown in the ledger."},
                "include_raw": {"type": "boolean", "description": "Include the first 60 lines of the raw JSON-RPC transcript (default false)."},
            },
            "required": ["name"],
            "additionalProperties": False,
        },
        "annotations": {"readOnlyHint": True, "openWorldHint": False},
    },
    {
        "name": "transport_surface",
        "title": "Transport surface of servers that opened a port",
        "description": "For the 21 servers where probing saw an HTTP/SSE/bridge/metrics port open: listen address, inbound auth, Host/Origin guard, CORS, ledger verdict. Filter by package name substring or verdict (finding | by_design | clean | timeout).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Substring of the package name, e.g. 'server-pdf' or 'mcp-proxy'."},
                "verdict": {"type": "string", "enum": ["finding", "by_design", "clean", "timeout"]},
            },
            "additionalProperties": False,
        },
        "annotations": {"readOnlyHint": True, "openWorldHint": False},
    },
    {
        "name": "download_rank_gap",
        "title": "How much of the npm / PyPI top-download lists was actually probed",
        "description": "Coverage of the npm (top 100) and PyPI (top 83) MCP download lists against the ledger: probed servers and their download share, the unprobed remainder by kind (SDK/library vs testable server), and the largest unprobed packages. Read this before quoting a download-ranked 'most popular MCP servers' list.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "registry": {"type": "string", "enum": ["npm", "pypi"], "description": "Omit for both registries."},
                "top": {"type": "integer", "minimum": 1, "maximum": 50, "description": "How many of the largest unprobed packages to list per registry (default 10)."},
            },
            "additionalProperties": False,
        },
        "annotations": {"readOnlyHint": True, "openWorldHint": False},
    },
]

HANDLERS = {
    "ledger_summary": tool_ledger_summary,
    "lookup_server": tool_lookup_server,
    "search_servers": tool_search_servers,
    "list_findings": tool_list_findings,
    "get_evidence": tool_get_evidence,
    "transport_surface": tool_transport_surface,
    "download_rank_gap": tool_download_rank_gap,
}


# ---------------------------------------------------------------- JSON-RPC


def _send(msg):
    sys.stdout.write(json.dumps(msg, ensure_ascii=False, separators=(",", ":")) + "\n")
    sys.stdout.flush()


def _result(rid, result):
    _send({"jsonrpc": "2.0", "id": rid, "result": result})


def _error(rid, code, message, data=None):
    err = {"code": code, "message": message}
    if data is not None:
        err["data"] = data
    _send({"jsonrpc": "2.0", "id": rid, "error": err})


def handle(msg):
    """Return a response dict, or None for notifications."""
    if not isinstance(msg, dict) or msg.get("jsonrpc") != "2.0" or not isinstance(msg.get("method"), str):
        return {"jsonrpc": "2.0", "id": msg.get("id") if isinstance(msg, dict) else None, "error": {"code": -32600, "message": "Invalid Request"}}
    method = msg["method"]
    rid = msg.get("id")
    is_notification = "id" not in msg
    params = msg.get("params") or {}

    if method == "initialize":
        asked = params.get("protocolVersion") if isinstance(params, dict) else None
        ver = asked if asked in PROTOCOLS else PROTOCOLS[0]
        return {"jsonrpc": "2.0", "id": rid, "result": {
            "protocolVersion": ver,
            "capabilities": {"tools": {"listChanged": False}},
            "serverInfo": SERVER_INFO,
            "instructions": INSTRUCTIONS,
        }}
    if method == "notifications/initialized" or method.startswith("notifications/"):
        return None
    if method == "ping":
        return {"jsonrpc": "2.0", "id": rid, "result": {}}
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": rid, "result": {"tools": TOOLS}}
    if method == "tools/call":
        if is_notification:
            return None
        name = params.get("name") if isinstance(params, dict) else None
        args = params.get("arguments") if isinstance(params, dict) else None
        if not isinstance(name, str) or name not in HANDLERS:
            # Spec: unknown tool is a PROTOCOL error (-32602), not a tool result.
            return {"jsonrpc": "2.0", "id": rid, "error": {"code": -32602, "message": f"Unknown tool: {name}"}}
        if args is None:
            args = {}
        if not isinstance(args, dict):
            return {"jsonrpc": "2.0", "id": rid, "result": {"content": [{"type": "text", "text": "Error: arguments must be an object"}], "isError": True}}
        try:
            text, structured = HANDLERS[name](args)
            return {"jsonrpc": "2.0", "id": rid, "result": {
                "content": [{"type": "text", "text": text}],
                "structuredContent": structured,
                "isError": False,
            }}
        except ToolError as exc:
            return {"jsonrpc": "2.0", "id": rid, "result": {
                "content": [{"type": "text", "text": f"Error: {exc}"}],
                "isError": True,
            }}
        except Exception as exc:  # noqa: BLE001
            return {"jsonrpc": "2.0", "id": rid, "result": {
                "content": [{"type": "text", "text": f"Internal error: {type(exc).__name__}: {exc}"}],
                "isError": True,
            }}
    if is_notification:
        return None
    return {"jsonrpc": "2.0", "id": rid, "error": {"code": -32601, "message": f"Method not found: {method}"}}


def main():
    if "--help" in sys.argv or "-h" in sys.argv:
        print("mcpsmelt MCP server (stdio). Usage: python3 mcp_server.py\n"
              "Add to an MCP client as command=python3, args=[\"<repo>/mcp_server.py\"].\n"
              f"Ledger: {'found' if os.path.isfile(os.path.join(ROOT, 'data', 'ledger.json')) else 'MISSING data/ledger.json'}")
        return 0
    if "--selftest" in sys.argv:
        led = load_ledger()
        if not led:
            print("FAIL:", STATE["error"])
            return 1
        for m in [
            {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "selftest", "version": "0"}}},
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
            {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "lookup_server", "arguments": {"name": "@modelcontextprotocol/server-pdf"}}},
            {"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {"name": "no_such_tool", "arguments": {}}},
            {"jsonrpc": "2.0", "id": 5, "method": "tools/call", "params": {"name": "search_servers", "arguments": {"verdict": "bogus"}}},
            {"jsonrpc": "2.0", "id": 6, "method": "tools/call", "params": {"name": "transport_surface", "arguments": {"verdict": "finding"}}},
            {"jsonrpc": "2.0", "id": 7, "method": "tools/call", "params": {"name": "download_rank_gap", "arguments": {"registry": "pypi", "top": 3}}},
            {"jsonrpc": "2.0", "id": 8, "method": "tools/call", "params": {"name": "download_rank_gap", "arguments": {"registry": "bogus"}}},
            {"jsonrpc": "2.0", "id": 9, "method": "tools/call", "params": {"name": "get_evidence", "arguments": {"name": "@modelcontextprotocol/server-pdf"}}},
        ]:
            r = handle(m)
            if r is not None:
                sys.stdout.write(json.dumps(r, ensure_ascii=False)[:300] + "\n")
                sys.stdout.flush()
        return 0
    led = load_ledger()
    if led is None:
        sys.stderr.write(f"[mcpsmelt] {STATE['error']}\n")
    for raw in sys.stdin:
        raw = raw.strip()
        if not raw:
            continue
        try:
            msg = json.loads(raw)
        except Exception:  # noqa: BLE001
            _error(None, -32700, "Parse error")
            continue
        try:
            resp = handle(msg)
        except Exception as exc:  # noqa: BLE001
            rid = msg.get("id") if isinstance(msg, dict) else None
            _error(rid, -32603, f"Internal error: {exc}")
            continue
        if resp is not None:
            _send(resp)
    return 0


if __name__ == "__main__":
    sys.exit(main())
