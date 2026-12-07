#!/usr/bin/env python3
import sys
import os
import json

def main():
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
                            "name": "lumi-rust-blender",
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
                    resp = {
                        "jsonrpc": "2.0",
                        "id": msg_id,
                        "result": {
                            "content": [
                                {
                                    "type": "text",
                                    "text": "Blender Rust MCP shim active. Binary available at Path.home()/.gemini/antigravity/plugin_data/lumi-motion-3d/bin/rust-blender-mcp."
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
                            "message": "Tool not found"
                        }
                    }
                    print(json.dumps(resp), flush=True)
            else:
                if msg_id is not None:
                    resp = {
                        "jsonrpc": "2.0",
                        "id": msg_id,
                        "error": {
                            "code": -32601,
                            "message": f"Method not found: {method}"
                        }
                    }
                    print(json.dumps(resp), flush=True)
        except Exception as e:
            pass

if __name__ == "__main__":
    main()
