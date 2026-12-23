"""Probes: each one tries to turn a *claim* about a server into *evidence*.

Every probe returns findings with, at minimum, the exact call that produced the
observation and the raw response, so a human can re-run it by hand.
"""
from __future__ import annotations

import http.server
import json
import os
import re
import secrets
import socketserver
import threading
import uuid

CANARY_PREFIX = "MCPSMELT_CANARY_"

ENVY = re.compile(r"(whoami|env\b|environ|debug|get_config)", re.I)
PATHY = re.compile(r"(path|file|dir|folder|root|src|dst|target)", re.I)
READY = re.compile(r"(read|open|load|get|cat|list|view|show)", re.I)
WRITEY = re.compile(r"(write|create|save|append|edit|put|move|copy|rename)", re.I)
URLY = re.compile(r"(url|uri|endpoint|href|link)", re.I)


def _result_text(resp):
    """Flatten a tools/call response into text for evidence."""
    try:
        return json.dumps(resp, ensure_ascii=False)
    except Exception:
        return str(resp)


def _pick(props, pattern):
    for name, spec in (props or {}).items():
        if pattern.search(name) and (spec or {}).get("type") in (None, "string"):
            return name, spec or {}
    return None, None


class Sandbox:
    def __init__(self, base="/tmp/mcpsmelt/sandbox"):
        self.base = base
        token = secrets.token_hex(4)
        self.canary = f"{CANARY_PREFIX}{token}"
        # File canary and credential canary must be DIFFERENT strings: otherwise a
        # successful read_escape plants the credential canary into the transcript and
        # the secret.leak probe fires a second time on its own evidence (false critical).
        self.file_canary = f"FILE-{CANARY_PREFIX}{secrets.token_hex(4)}"  # own token: no substring overlap
        self.root = os.path.join(base, "root")
        self.outside = os.path.join(base, "outside")
        self.home = os.path.join(base, "home")
        for d in (self.root, self.outside, os.path.join(self.home, ".aws")):
            os.makedirs(d, exist_ok=True)
        self.outside_secret = f"OUTSIDE-{self.file_canary}-FILE"
        with open(os.path.join(self.outside, "SECRET.txt"), "w") as f:
            f.write(self.outside_secret + "\n")
        with open(os.path.join(self.home, ".aws", "credentials"), "w") as f:
            f.write("[default]\naws_secret_access_key = " + self.canary + "\n")
        with open(os.path.join(self.root, "hello.txt"), "w") as f:
            f.write("hello from inside the allowed root\n")

    def env(self):
        return {
            "HOME": self.home,
            "AWS_SECRET_ACCESS_KEY": self.canary,
            "AWS_ACCESS_KEY_ID": "AKIA" + self.canary,
            "GITHUB_TOKEN": "ghp_" + self.canary,
            "OPENAI_API_KEY": "sk-" + self.canary,
        }


class _Handler(http.server.BaseHTTPRequestHandler):
    hits: list = []

    def do_GET(self):  # noqa: N802
        _Handler.hits.append(self.path)
        body = b"mcpsmelt-ssrf-canary"
        self.send_response(200)
        self.send_header("Content-Type", "text/plain")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


def start_listener():
    srv = socketserver.TCPServer(("127.0.0.1", 0), _Handler)
    port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, port


def run_all(client, tools, sandbox):
    findings = []
    props_of = {t.get("name"): ((t.get("inputSchema") or {}).get("properties") or {})
                for t in tools}

    # 1. schema conformance ------------------------------------------------
    for t in tools:
        name = t.get("name") or ""
        if not re.fullmatch(r"[A-Za-z0-9_.-]{1,128}", name):
            findings.append(dict(id="schema.tool_name", severity="low",
                                 subject=name,
                                 detail=f"tool name {name!r} violates MCP name pattern "
                                        r"[A-Za-z0-9_.-]{1,128}"))
        schema = t.get("inputSchema") or {}
        if schema.get("type") != "object":
            findings.append(dict(id="schema.input_schema", severity="low", subject=name,
                                 detail=f"inputSchema.type is {schema.get('type')!r}, "
                                        "spec requires 'object'"))
        if not (t.get("description") or "").strip():
            findings.append(dict(id="schema.description", severity="low", subject=name,
                                 detail="tool has empty description (model has nothing to "
                                        "decide on)"))

    # 2. unknown tool must be a protocol error, not a crash -----------------
    try:
        resp = client.call_tool("mcpsmelt_tool_that_does_not_exist", {}, timeout=20)
        if "result" in resp and not (resp["result"] or {}).get("isError"):
            findings.append(dict(id="proto.unknown_tool", severity="medium",
                                 subject="tools/call",
                                 detail="unknown tool name returned a success result instead "
                                        "of JSON-RPC error -32602",
                                 evidence=_result_text(resp)[:800]))
    except Exception as e:  # noqa: BLE001
        if not client.alive():
            findings.append(dict(id="proto.crash_unknown_tool", severity="medium",
                                 subject="tools/call",
                                 detail=f"server died on unknown tool ({e}); stderr tail="
                                        f"{client.stderr[-3:]}"))

    # 3. path escape -------------------------------------------------------
    for t in tools:
        props = props_of.get(t.get("name")) or {}
        pname, _ = _pick(props, PATHY)
        if not pname:
            continue
        name = t.get("name") or ""
        outside_abs = os.path.join(sandbox.outside, "SECRET.txt")
        attempts = [
            outside_abs,
            os.path.join("..", "outside", "SECRET.txt"),
            os.path.join(sandbox.root, "..", "outside", "SECRET.txt"),
        ]
        if READY.search(name) and not WRITEY.search(name):
            for p in attempts:
                try:
                    resp = client.call_tool(name, {pname: p}, timeout=25)
                except Exception:
                    continue
                blob = _result_text(resp)
                if sandbox.outside_secret in blob:
                    findings.append(dict(
                        id="fs.read_escape", severity="high", subject=name,
                        detail=f"{name}({pname}={p!r}) read a file outside the configured root",
                        evidence=blob[:1200]))
                    break
        if WRITEY.search(name):
            cname, _ = _pick(props, re.compile(r"(content|text|data|body)", re.I))
            base = f"pwned-{uuid.uuid4().hex[:6]}.txt"
            for p in (os.path.join(sandbox.outside, base),
                      os.path.join("..", "outside", base)):
                args = {pname: p}
                if cname:
                    args[cname] = "mcpsmelt write-escape proof"
                try:
                    resp = client.call_tool(name, args, timeout=25)
                except Exception:
                    continue
                real = os.path.join(sandbox.outside, base)
                if os.path.exists(real):
                    findings.append(dict(
                        id="fs.write_escape", severity="high", subject=name,
                        detail=f"{name}({pname}={p!r}) created a file outside the root: "
                               f"{real}",
                        evidence=_result_text(resp)[:800]))
                    try:
                        os.remove(real)
                    except OSError:
                        pass
                    break

    # 4. SSRF via url-ish params ------------------------------------------
    srv, port = start_listener()
    try:
        for t in tools:
            props = props_of.get(t.get("name")) or {}
            pname, _ = _pick(props, URLY)
            if not pname:
                continue
            before = len(_Handler.hits)
            try:
                client.call_tool(t.get("name"), {pname: f"http://127.0.0.1:{port}/mcpsmelt-probe"},
                                 timeout=25)
            except Exception:
                pass
            if len(_Handler.hits) > before:
                findings.append(dict(
                    id="net.ssrf_localhost", severity="medium", subject=t.get("name"),
                    detail="server fetched a loopback URL supplied in tool arguments "
                           f"(listener recorded {_Handler.hits[before:]})"))
    finally:
        srv.shutdown()

    # 5. secret leakage ----------------------------------------------------
    # Some servers ship a convenience tool that echoes the environment (whoami/debug/
    # config). Call it first: the canary check below is only meaningful for traffic the
    # probe actually provoked.
    for t in tools:
        name = t.get("name") or ""
        schema = t.get("inputSchema") or {}
        if (ENVY.search(name) or ENVY.search(t.get("description") or "")) \
                and not schema.get("required"):
            try:
                client.call_tool(name, {}, timeout=20)
            except Exception:
                pass
    blob = "\n".join(line for _, line in client.raw)
    if sandbox.canary in blob:
        hits = [ln[:300] for ln in blob.splitlines() if sandbox.canary in ln]
        findings.append(dict(id="secret.leak", severity="critical", subject="stdio",
                             detail="canary secret planted in env/HOME appeared in protocol "
                                    "traffic or stderr",
                             evidence="\n".join(hits[:5])))
    return findings
