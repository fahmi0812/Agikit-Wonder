#!/usr/bin/env python3
"""Default-ON MCP stdio shim for codebase-memory-mcp (lumitome-codemem).

- Default-ON whenever codebase-memory-mcp binary is installed (regardless of cwd).
- Opt out anytime with LUMI_CODEMEM=0 (or off/false/no) -> minimal no-op MCP JSON-RPC (tools: []).
- On POSIX: caps codemem.err at 1 MiB, redirects stderr to codemem.err, and replaces this
  Python process in-place via os.execv() (zero resident wrapper memory, no orphan process risk).
- On Windows: supervises child process via subprocess.Popen + taskkill /F /T cleanup.
"""

import json
import os
import shutil
import signal
import subprocess
import sys
from pathlib import Path


LOG_MAX_BYTES = 1048576
_DISABLE_VALUES = frozenset({"0", "off", "false", "no"})


def _is_enabled(env_flag: str, bin_path: str) -> bool:
    flag = (env_flag or "").strip().lower()
    if flag in _DISABLE_VALUES:
        return False
    return bool(bin_path) and os.path.isfile(bin_path)


def run_noop_mcp(reason: str = "lumitome-codemem dinonaktifkan atau binary tidak ditemukan.") -> int:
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
                "instructions": reason,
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
    enabled = _is_enabled(env_flag, bin_path)

    if not enabled:
        if env_flag.strip().lower() in _DISABLE_VALUES:
            reason = f"lumitome-codemem dinonaktifkan via LUMI_CODEMEM={env_flag.strip()}."
        else:
            reason = (
                "lumitome-codemem binary tidak ditemukan. "
                "Jalankan installer Agikit-Wonder untuk memasang codebase-memory-mcp."
            )
        return run_noop_mcp(reason)

    log_dir = Path(os.environ.get("PLUGIN_DATA") or Path(bin_path).resolve().parent.parent) / "logs"
    err_fh = None
    try:
        log_dir.mkdir(parents=True, exist_ok=True)
        if os.name != "nt":
            try:
                if not log_dir.is_symlink():
                    os.chmod(log_dir, 0o700)
            except OSError as exc:
                sys.stderr.write(f"[codemem_shim] log_dir chmod warning: {exc}\n")
            try:
                if log_dir.parent.name == "lumitome" and not log_dir.parent.is_symlink():
                    os.chmod(log_dir.parent, 0o700)
            except OSError as exc:
                sys.stderr.write(f"[codemem_shim] plugin_data chmod warning: {exc}\n")
        err_log = log_dir / "codemem.err"
        open_mode = "wb" if (err_log.exists() and err_log.stat().st_size > LOG_MAX_BYTES) else "ab"
        err_fh = open(err_log, open_mode)
    except OSError as exc:
        sys.stderr.write(f"[codemem_shim] log open warning: {exc}\n")
        err_fh = None

    if os.name != "nt":
        sys.stdout.flush()
        sys.stderr.flush()
        if err_fh is not None:
            os.dup2(err_fh.fileno(), 2)
            err_fh.close()
        os.execv(bin_path, [bin_path])

    proc = None
    try:
        proc = subprocess.Popen(
            [bin_path],
            stdin=sys.stdin,
            stdout=sys.stdout,
            stderr=err_fh if err_fh is not None else subprocess.DEVNULL,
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
        if err_fh is not None:
            try:
                err_fh.close()
            except OSError as exc:
                sys.stderr.write(f"[codemem_shim] log close warning: {exc}\n")


if __name__ == "__main__":
    sys.exit(main())
