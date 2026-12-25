"""Minimal MCP stdio client used by mcpsmelt.

Deliberately dependency-free: JSON-RPC over newline-delimited stdio, with every
byte we send or receive archived so a finding can be replayed by hand.
"""
from __future__ import annotations

import json
import os
import queue
import shlex
import signal
import subprocess
import threading
import time


class McpError(Exception):
    pass


class StdioClient:
    def __init__(self, cmd, env=None, cwd=None, timeout=30):
        self.cmd = cmd if isinstance(cmd, list) else shlex.split(cmd)
        self.env = {**os.environ, **(env or {})}
        self.cwd = cwd
        self.timeout = timeout
        self.proc = None
        self._q: queue.Queue = queue.Queue()
        self.raw: list[tuple[str, str]] = []
        self.stderr: list[str] = []
        self._next_id = 0
        self.init_result = {}

    # -- lifecycle ---------------------------------------------------------
    def start(self):
        self.proc = subprocess.Popen(
            self.cmd,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env=self.env,
            cwd=self.cwd,
            text=True,
            bufsize=1,
            start_new_session=True,
        )
        threading.Thread(target=self._pump_out, daemon=True).start()
        threading.Thread(target=self._pump_err, daemon=True).start()
        return self

    def _pump_out(self):
        for line in self.proc.stdout:
            line = line.strip()
            if not line:
                continue
            self.raw.append(("recv", line))
            try:
                self._q.put(json.loads(line))
            except json.JSONDecodeError:
                self._q.put({"__unparsed__": line})

    def _pump_err(self):
        for line in self.proc.stderr:
            self.raw.append(("stderr", line.rstrip()))
            self.stderr.append(line.rstrip())

    def alive(self) -> bool:
        return self.proc is not None and self.proc.poll() is None

    # -- protocol ----------------------------------------------------------
    def send(self, obj):
        line = json.dumps(obj, ensure_ascii=False)
        self.raw.append(("send", line))
        self.proc.stdin.write(line + "\n")
        self.proc.stdin.flush()

    def request(self, method, params=None, timeout=None):
        self._next_id += 1
        rid = self._next_id
        self.send({"jsonrpc": "2.0", "id": rid, "method": method, "params": params or {}})
        deadline = time.time() + (timeout or self.timeout)
        def exited():
            return f"server exited while waiting for {method} (rc={self.proc.returncode})"
        while time.time() < deadline:
            # Poll in short slices so a dead process is reported as such instead
            # of being labelled a timeout. If the process is gone, drain any
            # lines the reader thread already queued before concluding it died.
            try:
                msg = self._q.get(timeout=min(0.25, max(0.05, deadline - time.time())))
            except queue.Empty:
                if self.alive():
                    continue
                try:
                    msg = self._q.get(timeout=0.2)
                except queue.Empty:
                    raise McpError(exited())
            if msg.get("id") == rid and ("result" in msg or "error" in msg):
                return msg
        if not self.alive():
            raise McpError(exited())
        raise McpError(f"timeout waiting for {method}")

    def notify(self, method, params=None):
        self.send({"jsonrpc": "2.0", "method": method, "params": params or {}})

    def initialize(self, protocol="2025-06-18"):
        r = self.request("initialize", {
            "protocolVersion": protocol,
            "capabilities": {},
            "clientInfo": {"name": "mcpsmelt", "version": "0.1.0"},
        })
        self.init_result = r.get("result") or {}
        self.notify("notifications/initialized")
        return self.init_result

    def list_tools(self):
        tools, cursor = [], None
        for _ in range(20):
            r = self.request("tools/list", {"cursor": cursor} if cursor else {})
            res = r.get("result") or {}
            tools.extend(res.get("tools") or [])
            cursor = res.get("nextCursor")
            if not cursor:
                break
        return tools

    def call_tool(self, name, args, timeout=None):
        return self.request("tools/call", {"name": name, "arguments": args}, timeout=timeout)

    def close(self):
        if not self.proc:
            return
        # start_new_session=True makes the child a process-group leader, so we can
        # take down npx-launched grandchildren (e.g. servers that open an HTTP port)
        # instead of leaving orphans behind.
        try:
            os.killpg(self.proc.pid, signal.SIGTERM)
        except Exception:
            try:
                self.proc.terminate()
            except Exception:
                pass
        try:
            self.proc.wait(timeout=5)
        except Exception:
            try:
                os.killpg(self.proc.pid, signal.SIGKILL)
            except Exception:
                try:
                    self.proc.kill()
                except Exception:
                    pass
