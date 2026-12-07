#!/usr/bin/env python3
import sys
import json
import subprocess
import os

# Ensure ~/.local/bin is in PATH
os.environ["PATH"] = "Path.home()/.local/bin:" + os.environ.get("PATH", "")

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
            method = req.get("method")
            
            if method == "initialize":
                res = {
                    "jsonrpc": "2.0",
                    "id": msg_id,
                    "result": {
                        "protocolVersion": "2024-11-05",
                        "capabilities": {"tools": {}},
                        "serverInfo": {
                            "name": "lumi-cloakbrowser-fallback",
                            "version": "1.0.0"
                        }
                    }
                }
                sys.stdout.write(json.dumps(res) + "\n")
                sys.stdout.flush()
            elif method == "notifications/initialized":
                pass
            elif method == "ping":
                res = {
                    "jsonrpc": "2.0",
                    "id": msg_id,
                    "result": {}
                }
                sys.stdout.write(json.dumps(res) + "\n")
                sys.stdout.flush()
            elif method == "tools/list":
                res = {
                    "jsonrpc": "2.0",
                    "id": msg_id,
                    "result": {
                        "tools": [
                            {
                                "name": "cloak_browser_status",
                                "description": "Fallback stealth browser status. cloakbrowser-mcp is currently operating in fallback mode.",
                                "inputSchema": {
                                    "type": "object",
                                    "properties": {}
                                }
                            }
                        ]
                    }
                }
                sys.stdout.write(json.dumps(res) + "\n")
                sys.stdout.flush()
            elif msg_id is not None:
                res = {
                    "jsonrpc": "2.0",
                    "id": msg_id,
                    "error": {
                        "code": -32601,
                        "message": f"Method {method} not found in fallback mode"
                    }
                }
                sys.stdout.write(json.dumps(res) + "\n")
                sys.stdout.flush()
        except Exception as e:
            sys.stderr.write(f"[cloak_mcp_shim] error in fallback loop: {e}\n")
            sys.stderr.flush()

def main():
    # Attempt to run cloakbrowser-mcp via npx
    npx_path = "Path.home()/.local/bin/npx"
    if not os.path.exists(npx_path):
        # try searching in PATH
        for p in os.environ["PATH"].split(":"):
            candidate = os.path.join(p, "npx")
            if os.path.exists(candidate):
                npx_path = candidate
                break

    cmd = [npx_path, "-y", "cloakbrowser-mcp"]
    sys.stderr.write(f"[cloak_mcp_shim] Spawning: {' '.join(cmd)}\n")
    sys.stderr.flush()

    try:
        proc = subprocess.Popen(
            cmd,
            stdin=sys.stdin,
            stdout=sys.stdout,
            stderr=sys.stderr,
            env=os.environ
        )
        sys.exit(proc.wait())
    except Exception as e:
        sys.stderr.write(f"[cloak_mcp_shim] Failed to spawn cloakbrowser-mcp: {e}\n")
        sys.stderr.flush()
        fallback_mcp_loop()

if __name__ == "__main__":
    main()
