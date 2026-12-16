#!/usr/bin/env python3
import json
import os
import shutil
import signal
import subprocess
import sys
from pathlib import Path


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
        sys.stderr.write(f"[blender_mcp_shim] terminate warning: {exc}\n")
    try:
        proc.wait(timeout=2.0)
        return
    except subprocess.TimeoutExpired:
        sys.stderr.write(f"[blender_mcp_shim] pid {proc.pid} did not exit in 2s; escalating kill\n")
    except OSError as exc:
        sys.stderr.write(f"[blender_mcp_shim] wait warning: {exc}\n")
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
        sys.stderr.write(f"[blender_mcp_shim] kill warning: {exc}\n")


def _resolve_blender_bin() -> str:
    bin_name = "rust-blender-mcp.exe" if os.name == "nt" else "rust-blender-mcp"
    candidates: list[str] = []
    env_pd = os.environ.get("PLUGIN_DATA", "").strip()
    if env_pd:
        candidates.append(str(Path(env_pd) / "bin" / bin_name))
    for anc in Path(__file__).resolve().parents:
        if anc.name == ".gemini":
            candidates.append(
                str(anc / "antigravity" / "plugin_data" / "lumi-motion-3d" / "bin" / bin_name)
            )
            break
    which_bin = shutil.which("rust-blender-mcp") or shutil.which("rust-blender-mcp.cmd")
    if which_bin:
        candidates.append(which_bin)
    candidates.append(
        str(Path.home() / ".gemini" / "antigravity" / "plugin_data" / "lumi-motion-3d" / "bin" / bin_name)
    )
    for cand in candidates:
        if cand and os.path.isfile(cand):
            return cand
    return ""


def main():
    bin_path = _resolve_blender_bin()

    if bin_path and os.path.isfile(bin_path):
        proc = None
        try:
            proc = subprocess.Popen(
                [bin_path, "serve"],
                stdin=sys.stdin,
                stdout=sys.stdout,
                stderr=sys.stderr,
                start_new_session=(os.name != "nt"),
            )

            def _on_sig(_signum, _frame):
                if proc is not None:
                    _terminate_process_tree(proc)

            for sig in (getattr(signal, "SIGINT", None), getattr(signal, "SIGTERM", None)):
                if sig is not None:
                    try:
                        signal.signal(sig, _on_sig)
                    except (OSError, ValueError, RuntimeError) as exc:
                        sys.stderr.write(f"[blender_mcp_shim] signal setup skipped: {exc}\n")

            sys.exit(proc.wait())
        except Exception as e:
            sys.stderr.write(f"[blender_mcp_shim] Failed to spawn {bin_path}: {e}\n")
        finally:
            if proc is not None:
                _terminate_process_tree(proc)

    # Fallback mock loop
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
            msg_id = req.get("id")
            if msg_id is None:
                continue
            method = req.get("method")
            params = req.get("params") or {}

            if method == "initialize":
                resp = {
                    "jsonrpc": "2.0",
                    "id": msg_id,
                    "result": {
                        "protocolVersion": params.get("protocolVersion") or "2025-06-18",
                        "capabilities": {"tools": {}},
                        "serverInfo": {
                            "name": "lumi-rust-blender-fallback",
                            "version": "1.0.0",
                        },
                    },
                }
            elif method == "ping":
                resp = {"jsonrpc": "2.0", "id": msg_id, "result": {}}
            elif method == "tools/list":
                resp = {"jsonrpc": "2.0", "id": msg_id, "result": {"tools": []}}
            elif method == "resources/list":
                resp = {"jsonrpc": "2.0", "id": msg_id, "result": {"resources": []}}
            elif method == "prompts/list":
                resp = {"jsonrpc": "2.0", "id": msg_id, "result": {"prompts": []}}
            elif msg_id is not None:
                resp = {
                    "jsonrpc": "2.0",
                    "id": msg_id,
                    "error": {
                        "code": -32601,
                        "message": f"Method {method} not available: rust-blender-mcp binary not found",
                    },
                }
            print(json.dumps(resp), flush=True)
        except Exception as e:
            sys.stderr.write(f"[blender_mcp_shim] error: {e}\n")


if __name__ == "__main__":
    main()
