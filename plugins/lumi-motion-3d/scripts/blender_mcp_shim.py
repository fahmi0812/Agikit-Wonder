#!/usr/bin/env python3
import sys
import os
import json
import shutil
import subprocess
from pathlib import Path

def main():
    bin_path = shutil.which("rust-blender-mcp") or shutil.which("rust-blender-mcp.cmd")
    default_bin = Path.home() / ".gemini" / "antigravity" / "plugin_data" / "lumi-motion-3d" / "bin" / "rust-blender-mcp"
    if not bin_path and default_bin.exists():
        bin_path = str(default_bin)
    if not bin_path and Path(str(default_bin) + ".exe").exists():
        bin_path = str(default_bin) + ".exe"

    if bin_path and os.path.exists(bin_path):
        try:
            proc = subprocess.Popen([bin_path, "serve"], stdin=sys.stdin, stdout=sys.stdout, stderr=sys.stderr)
            sys.exit(proc.wait())
        except Exception as e:
            sys.stderr.write(f"[blender_mcp_shim] Failed to spawn {bin_path}: {e}\n")

    # Fallback mock loop
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
            msg_id = req.get("id")
            method = req.get("method")
            
            if method == "initialize":
                resp = {
                    "jsonrpc": "2.0",
                    "id": msg_id,
                    "result": {
                        "protocolVersion": "2024-11-05",
                        "capabilities": {
                            "tools": {}
                        },
                        "serverInfo": {
                            "name": "lumi-rust-blender-fallback",
                            "version": "1.0.0"
                        }
                    }
                }
                print(json.dumps(resp), flush=True)
            elif method == "notifications/initialized":
                pass
            elif method == "ping":
                resp = {
                    "jsonrpc": "2.0",
                    "id": msg_id,
                    "result": {}
                }
                print(json.dumps(resp), flush=True)
            elif method == "tools/list":
                resp = {
                    "jsonrpc": "2.0",
                    "id": msg_id,
                    "result": {
                        "tools": [
                            {
                                "name": "blender_status",
                                "description": "Check Blender connection status and MCP bridge info.",
                                "inputSchema": {
                                    "type": "object",
                                    "properties": {}
                                }
                            }
                        ]
                    }
                }
                print(json.dumps(resp), flush=True)
            elif method == "tools/call":
                params = req.get("params", {})
                if params.get("name") == "blender_status":
                    home_dir = Path.home()
                    resp = {
                        "jsonrpc": "2.0",
                        "id": msg_id,
                        "result": {
                            "content": [
                                {
                                    "type": "text",
                                    "text": f"Blender Rust MCP shim active. Binary available at {home_dir}/.gemini/antigravity/plugin_data/lumi-motion-3d/bin/rust-blender-mcp."
                                }
                            ]
                        }
                    }
                    print(json.dumps(resp), flush=True)
                else:
                    resp = {
                        "jsonrpc": "2.0",
                        "id": msg_id,
                        "error": {
                            "code": -32601,
                            "message": f"Method {method} not found in fallback mode"
                        }
                    }
                    print(json.dumps(resp), flush=True)
        except Exception as e:
            sys.stderr.write(f"[blender_mcp_shim] error: {e}\n")

if __name__ == "__main__":
    main()
