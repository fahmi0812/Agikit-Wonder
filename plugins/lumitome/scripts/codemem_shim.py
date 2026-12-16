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


def _terminate_process_tree(proc: subprocess.Popen) -> None:
    if proc.poll() is not None:
        return
    try:
        if os.name != "nt":
            os.killpg(proc.pid, signal.SIGTERM)
        else:
            proc.terminate()
    except ProcessLookupError:
        return
    except OSError as exc:
        sys.stderr.write(f"[codemem_shim] terminate warning: {exc}\n")
    try:
        proc.wait(timeout=2.0)
        return
    except subprocess.TimeoutExpired:
        sys.stderr.write(f"[codemem_shim] pid {proc.pid} did not exit in 2s; escalating kill\n")
    except OSError as exc:
        sys.stderr.write(f"[codemem_shim] wait warning: {exc}\n")
    try:
        if os.name != "nt":
            os.killpg(proc.pid, signal.SIGKILL)
        else:
            subprocess.run(
                ["taskkill", "/F", "/T", "/PID", str(proc.pid)],
                capture_output=True,
                timeout=5,
            )
    except ProcessLookupError:
        return
    except (OSError, subprocess.SubprocessError) as exc:
        sys.stderr.write(f"[codemem_shim] kill warning: {exc}\n")


def _resolve_codemem_bin(arg_path: str) -> str:
    bin_name = "codebase-memory-mcp.exe" if os.name == "nt" else "codebase-memory-mcp"
    candidates: list[str] = []
    env_pd = os.environ.get("PLUGIN_DATA", "").strip()
    if env_pd:
        candidates.append(str(Path(env_pd) / "bin" / bin_name))
    if arg_path:
        candidates.append(arg_path)
        if not arg_path.endswith(".exe"):
            candidates.append(arg_path + ".exe")
    for anc in Path(__file__).resolve().parents:
        if anc.name == ".gemini":
            candidates.append(
                str(anc / "antigravity" / "plugin_data" / "lumitome" / "bin" / bin_name)
            )
            break
    candidates.append(
        str(Path.home() / ".gemini" / "antigravity" / "plugin_data" / "lumitome" / "bin" / bin_name)
    )
    which_bin = shutil.which("codebase-memory-mcp")
    if which_bin:
        candidates.append(which_bin)
    for cand in candidates:
        if cand and os.path.isfile(cand):
            return cand
    return ""


def main() -> int:
    arg_path = sys.argv[1] if len(sys.argv) >= 2 else ""
    bin_path = _resolve_codemem_bin(arg_path)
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

    proc = None
    try:
        proc = subprocess.Popen(
            [bin_path],
            stdin=sys.stdin,
            stdout=sys.stdout,
            stderr=err_fh,
            start_new_session=(os.name != "nt"),
        )

        def _forward_sig(_signum, _frame):
            if proc is not None:
                _terminate_process_tree(proc)

        for sig in (getattr(signal, "SIGINT", None), getattr(signal, "SIGTERM", None)):
            if sig is not None:
                try:
                    signal.signal(sig, _forward_sig)
                except (OSError, ValueError, RuntimeError) as exc:
                    sys.stderr.write(f"[codemem_shim] signal setup skipped: {exc}\n")
        return proc.wait()
    finally:
        if proc is not None:
            _terminate_process_tree(proc)
        if err_fh is not subprocess.DEVNULL:
            try:
                err_fh.close()
            except OSError as exc:
                sys.stderr.write(f"[codemem_shim] log close warning: {exc}\n")


if __name__ == "__main__":
    sys.exit(main())
