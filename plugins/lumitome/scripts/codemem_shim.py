#!/usr/bin/env python3
"""Git-only MCP stdio shim for codebase-memory-mcp (lumitome-codemem).

- Inside a git repo (or LUMI_CODEMEM=1): spawns codebase-memory-mcp directly with stdio forwarded.
- Outside a git repo (or LUMI_CODEMEM=0 / missing binary): answers minimal MCP JSON-RPC with empty tools
  so non-git folders incur zero heavy binary startup.
"""

import json
import os
import shutil
import signal
import subprocess
import sys
from pathlib import Path


def find_git_root(start_dir: str) -> str | None:
    cur = os.path.realpath(start_dir)
    while True:
        if os.path.exists(os.path.join(cur, ".git")):
            return cur
        parent = os.path.dirname(cur)
        if parent == cur:
            return None
        cur = parent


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
                "serverInfo": {"name": "lumitome-codemem-off", "version": "0.0.0"},
                "instructions": "lumitome-codemem hanya aktif di dalam repository git.",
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
        if bin_path and os.path.isfile(bin_path + ".exe"):
            bin_path = bin_path + ".exe"
        else:
            cand = shutil.which("codebase-memory-mcp")
            if cand:
                bin_path = cand
    env_flag = os.environ.get("LUMI_CODEMEM", "")
    in_git = find_git_root(os.getcwd()) is not None
    enabled = (
        env_flag != "0"
        and bool(bin_path)
        and os.path.isfile(bin_path)
        and (env_flag == "1" or in_git)
    )

    if not enabled:
        return run_noop_mcp()

    log_dir = Path(os.environ.get("PLUGIN_DATA") or Path(bin_path).resolve().parent.parent) / "logs"
    err_fh = subprocess.DEVNULL
    try:
        log_dir.mkdir(parents=True, exist_ok=True)
        err_fh = open(log_dir / "codemem.err", "a", encoding="utf-8")
    except Exception:
        err_fh = subprocess.DEVNULL

    proc = subprocess.Popen([bin_path], stdin=sys.stdin, stdout=sys.stdout, stderr=err_fh)

    def _forward_sig(signum, _frame):
        try:
            proc.terminate()
        except Exception:
            pass

    signal.signal(signal.SIGINT, _forward_sig)
    signal.signal(signal.SIGTERM, _forward_sig)
    code = proc.wait()
    if err_fh is not subprocess.DEVNULL:
        try:
            err_fh.close()
        except Exception:
            pass
    return code


if __name__ == "__main__":
    sys.exit(main())
