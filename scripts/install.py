#!/usr/bin/env python3
"""
Installer Lintas-Platform (scripts/install.py)
Supports antigravity, claude, cursor, codex, opencode, generic targets.
Handles plugin copying, mcp_config.json placeholder replacement, binary downloads/installs, and verification.
"""

import os
import sys
import shutil
import json
import urllib.request
import platform
import subprocess
from pathlib import Path

def resolve_python_cmd():
    return Path(sys.executable).as_posix()

def get_platform_info():
    system = platform.system().lower()
    machine = platform.machine().lower()
    if system == "linux":
        os_name = "linux"
    elif system == "darwin":
        os_name = "macos"
    else:
        os_name = "windows"
    
    if machine in ["x86_64", "amd64"]:
        arch = "amd64"
    elif machine in ["aarch64", "arm64"]:
        arch = "arm64"
    else:
        arch = machine
    return os_name, arch

def download_file(url, dest_path, expected_sha256=None):
    dest_path.parent.mkdir(parents=True, exist_ok=True)
    print(f"Downloading {url} -> {dest_path} ...")
    try:
        urllib.request.urlretrieve(url, dest_path)
        dest_path.chmod(0o755)
        if expected_sha256:
            import hashlib
            h = hashlib.sha256()
            with open(dest_path, "rb") as f:
                while True:
                    chunk = f.read(65536)
                    if not chunk:
                        break
                    h.update(chunk)
            actual = h.hexdigest()
            if actual.lower() != expected_sha256.lower():
                print(f"Warning: SHA256 mismatch for {dest_path.name}! Expected {expected_sha256}, got {actual}")
                try:
                    dest_path.unlink()
                except Exception:
                    pass
                return False
        print(f"Successfully downloaded {dest_path.name}")
        return True
    except Exception as e:
        print(f"Warning: Failed to download {url}: {e}")
        return False

def install_antigravity(repo_root, home, skip_downloads, verify):
    home = Path(home)
    plugins_src = repo_root / "plugins"
    target_plugins_dir = home / ".gemini" / "config" / "plugins"
    target_plugins_dir.mkdir(parents=True, exist_ok=True)

    # 1. Install binaries FIRST before resolving {{CODEMEM_BIN}}
    cb_bin_dir = home / ".gemini" / "antigravity" / "plugin_data" / "lumitome" / "bin"
    cb_bin_dir.mkdir(parents=True, exist_ok=True)
    exe_ext = ".exe" if platform.system().lower() == "windows" else ""
    cb_bin_name = f"codebase-memory-mcp{exe_ext}"
    cb_bin = cb_bin_dir / cb_bin_name

    FASTSH_VERSION = "v1.4.0"
    FASTSH_WIN_URL = "https://github.com/QwinkleTee/fastsh/releases/download/v1.4.0/fastsh-windows-x86_64.exe"
    FASTSH_WIN_SHA256 = "fa9edce7f6946e05301cb5daba04a4f16d31af7731a56f40cb0cf60e3a2b52ac"

    if not skip_downloads:
        # codebase-memory-mcp
        if not shutil.which("codebase-memory-mcp") and not cb_bin.exists():
            print("Installing codebase-memory-mcp via pip...")
            try:
                subprocess.run([sys.executable, "-m", "pip", "install", "--upgrade", "codebase-memory-mcp"], check=False)
            except Exception as e:
                print(f"Warning: pip install codebase-memory-mcp failed: {e}")
        
        detected_cb = shutil.which("codebase-memory-mcp")
        if not detected_cb:
            scripts_dir = Path(sys.executable).parent / ("Scripts" if platform.system().lower() == "windows" else "bin")
            candidate = scripts_dir / cb_bin_name
            if candidate.exists():
                detected_cb = str(candidate)
        
        if detected_cb and not cb_bin.exists():
            try:
                shutil.copy(detected_cb, cb_bin)
                cb_bin.chmod(0o755)
            except Exception:
                pass
        
        if not cb_bin.exists():
            os_name, arch = get_platform_info()
            cb_url = f"https://github.com/EL4CTEO/codebase-memory-mcp/releases/download/v0.12.1/codebase-memory-mcp-{os_name}-{arch}{exe_ext}"
            download_file(cb_url, cb_bin)

        # rust-blender-mcp for lumi-motion-3d
        blender_bin_dir = home / ".gemini" / "antigravity" / "plugin_data" / "lumi-motion-3d" / "bin"
        blender_bin_dir.mkdir(parents=True, exist_ok=True)
        blender_bin_name = f"rust-blender-mcp{exe_ext}"
        blender_bin = blender_bin_dir / blender_bin_name

        def extract_rust_blender_from_npm():
            if os.name == "nt" and shutil.which("npm"):
                try:
                    npm_root_proc = subprocess.run(["npm", "root", "-g"], capture_output=True, text=True, check=False)
                    if npm_root_proc.returncode == 0:
                        npm_global_root = Path(npm_root_proc.stdout.strip())
                        candidate_dll_bin = npm_global_root / "@el4cteo" / "rust-blender-mcp" / "node_modules" / "@el4cteo" / "rust-blender-mcp-win32-x64" / "bin"
                        if candidate_dll_bin.is_dir():
                            exe_src = candidate_dll_bin / "rust-blender-mcp.exe"
                            dll_src = candidate_dll_bin / "bmcp_bridge.dll"
                            if exe_src.is_file():
                                try:
                                    shutil.copy(exe_src, blender_bin)
                                    blender_bin.chmod(0o755)
                                except Exception:
                                    pass
                            if dll_src.is_file():
                                try:
                                    shutil.copy(dll_src, blender_bin_dir / "bmcp_bridge.dll")
                                except Exception:
                                    pass
                except Exception:
                    pass

        if not shutil.which("rust-blender-mcp") and not blender_bin.exists():
            if shutil.which("npm"):
                print("Installing @el4cteo/rust-blender-mcp via npm...")
                try:
                    npm_cmd = shutil.which("npm")
                    subprocess.run([npm_cmd, "install", "-g", "@el4cteo/rust-blender-mcp"], check=False)
                except Exception as e:
                    print(f"Warning: npm install rust-blender-mcp failed: {e}")

            extract_rust_blender_from_npm()
            
            detected_blender = shutil.which("rust-blender-mcp")
            if detected_blender and not blender_bin.exists() and not detected_blender.lower().endswith((".cmd", ".bat")):
                try:
                    shutil.copy(detected_blender, blender_bin)
                    blender_bin.chmod(0o755)
                except Exception:
                    pass
            
            if not blender_bin.exists():
                os_name, arch = get_platform_info()
                blender_url = f"https://github.com/EL4CTEO/rust-blender-mcp/releases/download/latest/rust-blender-mcp-{os_name}-{arch}{exe_ext}"
                download_file(blender_url, blender_bin)
        else:
            extract_rust_blender_from_npm()

        # fastsh on Windows
        os_name, arch = get_platform_info()
        fastsh_bin = cb_bin_dir / "fastsh.exe"
        if os_name == "windows" and arch == "amd64":
            if not fastsh_bin.exists():
                download_file(FASTSH_WIN_URL, fastsh_bin, expected_sha256=FASTSH_WIN_SHA256)

    final_cb_bin = cb_bin if cb_bin.exists() else (Path(shutil.which("codebase-memory-mcp") or (Path(sys.executable).parent / ("Scripts" if platform.system().lower() == "windows" else "bin") / cb_bin_name)))
    codemem_bin_str = final_cb_bin.as_posix()

    os_name, arch = get_platform_info()
    fastsh_bin_path = cb_bin_dir / "fastsh.exe" if os_name == "windows" else (cb_bin_dir / "fastsh")
    fastsh_bin_str = fastsh_bin_path.as_posix()

    home_posix = home.as_posix()
    py_exec = resolve_python_cmd() # py_exec string

    print(f"Installing plugins to Antigravity config dir: {target_plugins_dir}")
    if plugins_src.exists():
        for p in plugins_src.iterdir():
            if p.is_dir():
                dest_plugin = target_plugins_dir / p.name
                if dest_plugin.exists():
                    try:
                        shutil.rmtree(dest_plugin)
                    except Exception:
                        for sub_root, dirs, files in os.walk(dest_plugin, topdown=False):
                            for name in files:
                                try:
                                    os.chmod(os.path.join(sub_root, name), 0o777)
                                    os.remove(os.path.join(sub_root, name))
                                except Exception:
                                    pass
                        try:
                            shutil.rmtree(dest_plugin)
                        except Exception:
                            pass
                if not dest_plugin.exists():
                    shutil.copytree(p, dest_plugin, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store"))
                else:
                    for sub_root, dirs, files in os.walk(p):
                        dirs[:] = [d for d in dirs if d != "__pycache__"]
                        rel = os.path.relpath(sub_root, p)
                        target_sub = dest_plugin if rel == "." else dest_plugin / rel
                        os.makedirs(target_sub, exist_ok=True)
                        for f in files:
                            if f.endswith(".pyc") or f == ".DS_Store":
                                continue
                            src_file = Path(sub_root) / f
                            dst_file = target_sub / f
                            try:
                                if dst_file.exists():
                                    os.chmod(dst_file, 0o777)
                                    dst_file.unlink()
                                shutil.copy2(src_file, dst_file)
                            except Exception as e:
                                print(f"Warning: could not copy {f}: {e}")
                
                # Replace placeholders in mcp_config.json via json.loads/dumps
                mcp_cfg = dest_plugin / "mcp_config.json"
                if mcp_cfg.exists():
                    try:
                        data = json.loads(mcp_cfg.read_text(encoding="utf-8"))
                        servers = data.get("mcpServers", {})
                        for srv_name, srv_cfg in servers.items():
                            if "command" in srv_cfg:
                                cmd_val = str(srv_cfg["command"])
                                if cmd_val in ("/usr/bin/python3", "{{PYTHON}}", "python3"):
                                    srv_cfg["command"] = py_exec
                            if "args" in srv_cfg and isinstance(srv_cfg["args"], list):
                                new_args = []
                                for arg in srv_cfg["args"]:
                                    arg_str = str(arg)
                                    arg_str = arg_str.replace("{{HOME}}", home_posix)
                                    arg_str = arg_str.replace("{{PLUGIN_DIR}}", dest_plugin.as_posix())
                                    arg_str = arg_str.replace("{{CODEMEM_BIN}}", codemem_bin_str)
                                    arg_str = arg_str.replace("{{FASTSH_BIN}}", fastsh_bin_str)
                                    new_args.append(arg_str)
                                srv_cfg["args"] = new_args
                        mcp_cfg.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
                    except Exception as e:
                        print(f"Warning: Failed to process mcp_config.json for {p.name}: {e}")

                # Replace placeholders in hooks.json via json.loads/dumps
                hooks_json = dest_plugin / "hooks.json"
                if hooks_json.exists():
                    try:
                        h_data = json.loads(hooks_json.read_text(encoding="utf-8"))
                        # hooks.json structure can be { "enforcer": { "SessionStart": [{ "command": "..." }] } }
                        def walk_and_fix_hooks(node):
                            if isinstance(node, dict):
                                for k, v in node.items():
                                    if k == "command" and isinstance(v, str):
                                        cmd_str = v.strip()
                                        for prefix in ("/usr/bin/python3", "{{PYTHON}}", "python3"):
                                            if cmd_str.startswith(prefix + " ") or cmd_str == prefix:
                                                remainder = cmd_str[len(prefix):].lstrip()
                                                node[k] = f"{py_exec} {remainder}".strip()
                                                break
                                    else:
                                        walk_and_fix_hooks(v)
                            elif isinstance(node, list):
                                for item in node:
                                    walk_and_fix_hooks(item)

                        walk_and_fix_hooks(h_data)
                        hooks_json.write_text(json.dumps(h_data, indent=2) + "\n", encoding="utf-8")
                    except Exception as e:
                        print(f"Warning: Failed to process hooks.json for {p.name}: {e}")

    if verify:
        lumitome_ctl = home / ".gemini" / "config" / "plugins" / "lumitome" / "scripts" / "lumi_ctl.py"
        if lumitome_ctl.exists():
            print("Running lumitome self-test...")
            subprocess.run([sys.executable, "-B", str(lumitome_ctl), "--self-test"], check=False)
        
        agy_bin = shutil.which("agy")
        if agy_bin:
            print("Validating installed plugins via agy plugin validate...")
            for p in plugins_src.iterdir():
                if p.is_dir():
                    dest_plugin = target_plugins_dir / p.name
                    if dest_plugin.is_dir():
                        res = subprocess.run([agy_bin, "plugin", "validate", str(dest_plugin)], capture_output=True, text=True, check=False)
                        if res.returncode != 0:
                            print(f"Warning: agy plugin validate failed for {p.name}: {res.stdout} {res.stderr}")

def export_skills_to_harness(repo_root, target_dir, selected_plugins):
    target_dir = Path(target_dir)
    target_dir.mkdir(parents=True, exist_ok=True)
    plugins_src = repo_root / "plugins"

    print(f"Exporting skills to {target_dir} ...")
    if plugins_src.exists():
        for p in plugins_src.iterdir():
            if p.is_dir():
                if selected_plugins != ["all"] and p.name not in selected_plugins:
                    continue
                skills_dir = p / "skills"
                if skills_dir.exists():
                    for skill in skills_dir.iterdir():
                        if skill.is_dir():
                            dest_skill = target_dir / skill.name
                            if dest_skill.exists():
                                shutil.rmtree(dest_skill)
                            shutil.copytree(skill, dest_skill, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store"))

    router_script = repo_root / "router" / "skill_router.py"
    agents_univ = repo_root / "router" / "AGENTS-UNIVERSAL.md"
    if router_script.exists():
        shutil.copy(router_script, target_dir / "skill_router.py")
        (target_dir / "skill_router.py").chmod(0o755)
    if agents_univ.exists():
        shutil.copy(agents_univ, target_dir / "AGENTS-UNIVERSAL.md")
    print(f"Export complete to {target_dir}")

def main():
    import argparse
    parser = argparse.ArgumentParser(description="Portable Skill Router & Installer")
    parser.add_argument("--target", choices=["antigravity", "claude", "cursor", "codex", "opencode", "generic"], default="antigravity", help="Target harness/environment")
    parser.add_argument("--plugins", default="all", help="Comma-separated list of plugins or 'all'")
    parser.add_argument("--home", default=str(Path.home()), help="Override home directory")
    parser.add_argument("--dest", help="Override destination path for generic target")
    parser.add_argument("--skip-downloads", action="store_true", help="Skip binary downloads")
    parser.add_argument("--verify", action="store_true", help="Verify installation")
    args = parser.parse_args()

    repo_root = Path(__file__).parent.parent.absolute()
    home = Path(args.home)
    selected_plugins = [p.strip() for p in args.plugins.split(",")] if args.plugins != "all" else ["all"]

    if args.target == "antigravity":
        install_antigravity(repo_root, home, args.skip_downloads, args.verify)
    else:
        if args.dest:
            dest = Path(args.dest)
        elif args.target == "claude":
            dest = home / ".claude" / "skills"
        elif args.target == "cursor":
            dest = repo_root / ".cursor" / "skills"
        elif args.target == "codex":
            dest = home / ".codex" / "skills"
        elif args.target == "opencode":
            dest = home / ".config" / "opencode" / "skills"
        else:
            dest = repo_root / "agikit-wonder-skills"

        export_skills_to_harness(repo_root, dest, selected_plugins)

if __name__ == "__main__":
    main()
