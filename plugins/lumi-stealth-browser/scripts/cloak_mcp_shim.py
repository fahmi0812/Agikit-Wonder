#!/usr/bin/env python3
import json
import os
import shutil
import signal
import subprocess
import sys
from pathlib import Path

# Ensure ~/.local/bin (and <acct_root>/.local/bin when HOME is inside .antigravity-accounts/profiles/<id>) are in PATH
_home = Path.home()
_extra_bins = [str(_home / ".local" / "bin")]
if (
    len(_home.parents) >= 3
    and _home.parent.name == "profiles"
    and _home.parents[1].name == ".antigravity-accounts"
):
    _extra_bins.append(str(_home.parents[2] / ".local" / "bin"))
os.environ["PATH"] = os.pathsep.join(_extra_bins) + os.pathsep + os.environ.get("PATH", "")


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
        sys.stderr.write(f"[cloak_mcp_shim] terminate warning: {exc}\n")
    try:
        proc.wait(timeout=2.0)
        return
    except subprocess.TimeoutExpired:
        sys.stderr.write(f"[cloak_mcp_shim] pid {proc.pid} did not exit in 2s; escalating kill\n")
    except OSError as exc:
        sys.stderr.write(f"[cloak_mcp_shim] wait warning: {exc}\n")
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
        sys.stderr.write(f"[cloak_mcp_shim] kill warning: {exc}\n")


def fallback_mcp_loop():
    """
    Fallback MCP JSON-RPC handler that responds cleanly if cloakbrowser-mcp cannot start,
    ensuring Antigravity / MCP client never hangs or errors out on startup.
    """
    sys.stderr.write("[cloak_mcp_shim] Falling back to safe mock JSON-RPC server.\n")
    sys.stderr.flush()
    while True:
        line = sys.stdin.readline()
        if not line:
            break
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
                res = {
                    "jsonrpc": "2.0",
                    "id": msg_id,
                    "result": {
                        "protocolVersion": params.get("protocolVersion") or "2025-06-18",
                        "capabilities": {"tools": {}},
                        "serverInfo": {
                            "name": "lumi-cloakbrowser-fallback",
                            "version": "1.0.0",
                        },
                    },
                }
            elif method == "ping":
                res = {"jsonrpc": "2.0", "id": msg_id, "result": {}}
            elif method == "tools/list":
                res = {"jsonrpc": "2.0", "id": msg_id, "result": {"tools": []}}
            elif method == "resources/list":
                res = {"jsonrpc": "2.0", "id": msg_id, "result": {"resources": []}}
            elif method == "prompts/list":
                res = {"jsonrpc": "2.0", "id": msg_id, "result": {"prompts": []}}
            else:
                res = {
                    "jsonrpc": "2.0",
                    "id": msg_id,
                    "error": {
                        "code": -32601,
                        "message": f"Method {method} not found in fallback mode",
                    },
                }
            sys.stdout.write(json.dumps(res) + "\n")
            sys.stdout.flush()
        except Exception as e:
            sys.stderr.write(f"[cloak_mcp_shim] error in fallback loop: {e}\n")
            sys.stderr.flush()


def main():
    direct_bin = shutil.which("cloakbrowser-mcp") or shutil.which("cloakbrowser-mcp.cmd")
    if direct_bin:
        cmd = [direct_bin]
    else:
        npx_path = shutil.which("npx") or shutil.which("npx.cmd")
        if not npx_path:
            fallback_mcp_loop()
            return
        cmd = [npx_path, "-y", "cloakbrowser-mcp"]

    sys.stderr.write(f"[cloak_mcp_shim] Spawning: {' '.join(cmd)}\n")
    sys.stderr.flush()

    proc = None
    try:
        proc = subprocess.Popen(
            cmd,
            stdin=sys.stdin,
            stdout=sys.stdout,
            stderr=sys.stderr,
            env=os.environ,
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
                    sys.stderr.write(f"[cloak_mcp_shim] signal setup skipped: {exc}\n")

        sys.exit(proc.wait())
    except Exception as e:
        sys.stderr.write(f"[cloak_mcp_shim] Failed to spawn cloakbrowser-mcp: {e}\n")
        sys.stderr.flush()
        fallback_mcp_loop()
    finally:
        if proc is not None:
            _terminate_process_tree(proc)


if __name__ == "__main__":
    main()
