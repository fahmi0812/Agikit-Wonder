#!/usr/bin/env python3
"""Windows stdio MCP shim for fastsh (lumitome-fastsh).

- Active only if os.name == "nt" and os.environ.get("LUMI_FASTSH", "") != "0" and binary fastsh.exe found.
- If active: spawns subprocess.Popen([bin_path, "mcp"], stdin=sys.stdin, stdout=sys.stdout, stderr=err_fh)
  with logging to plugin_data/lumitome/logs/fastsh.err and SIGINT/SIGTERM forwarding.
- If inactive: runs run_noop_mcp() responding cleanly to JSON-RPC initialize, ping, tools/list, resources/list, prompts/list.
"""

import json
import os
import shutil
import signal
import subprocess
import sys
from pathlib import Path


def run_noop_mcp() -> int:
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except Exception:
            continue
        req_id = msg.get("id")
        if req_id is None:
            continue
        method = msg.get("method", "")
        params = msg.get("params") or {}
        if method == "initialize":
            result = {
                "protocolVersion": params.get("protocolVersion") or "2025-06-18",
                "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": {"name": "lumitome-fastsh-off", "version": "0.0.0"},
                "instructions": "lumitome-fastsh non-active.",
            }
            resp = {"jsonrpc": "2.0", "id": req_id, "result": result}
        elif method == "ping":
            resp = {"jsonrpc": "2.0", "id": req_id, "result": {}}
        elif method == "tools/list":
            resp = {"jsonrpc": "2.0", "id": req_id, "result": {"tools": []}}
        elif method == "resources/list":
            resp = {"jsonrpc": "2.0", "id": req_id, "result": {"resources": []}}
        elif method == "prompts/list":
            resp = {"jsonrpc": "2.0", "id": req_id, "result": {"prompts": []}}
        else:
            resp = {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32601, "message": f"Method not supported: {method}"},
            }
        sys.stdout.write(json.dumps(resp) + "\n")
        sys.stdout.flush()
    return 0


def main() -> int:
    bin_path = sys.argv[1] if len(sys.argv) >= 2 else ""
    if not bin_path or not os.path.isfile(bin_path):
        home_bin = Path.home() / ".gemini" / "antigravity" / "plugin_data" / "lumitome" / "bin" / "fastsh.exe"
        if home_bin.is_file():
            bin_path = str(home_bin)
        else:
            cand = shutil.which("fastsh")
            if cand:
                bin_path = cand

    env_flag = os.environ.get("LUMI_FASTSH", "")
    enabled = (
        os.name == "nt"
        and env_flag != "0"
        and bool(bin_path)
        and os.path.isfile(bin_path)
    )

    if not enabled:
        return run_noop_mcp()

    log_dir = Path(os.environ.get("PLUGIN_DATA") or Path(bin_path).resolve().parent.parent) / "logs"
    err_fh = subprocess.DEVNULL
    try:
        log_dir.mkdir(parents=True, exist_ok=True)
        err_fh = open(log_dir / "fastsh.err", "a", encoding="utf-8")
    except Exception:
        err_fh = subprocess.DEVNULL

    proc = subprocess.Popen([bin_path, "mcp"], stdin=sys.stdin, stdout=sys.stdout, stderr=err_fh)

    def _forward_signal(signum, frame):
        try:
            proc.send_signal(signum)
        except Exception:
            pass

    for sig in (getattr(signal, "SIGINT", None), getattr(signal, "SIGTERM", None)):
        if sig is not None:
            try:
                signal.signal(sig, _forward_signal)
            except Exception:
                pass

    return proc.wait()


if __name__ == "__main__":
    sys.exit(main())
