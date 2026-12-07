#!/usr/bin/env python3
"""
Installer Lintas-Platform (scripts/install.py)
Supports antigravity, claude, cursor, codex, opencode, generic targets.
Handles plugin copying, mcp_config.json placeholder replacement, binary downloads (codebase-memory-mcp, rust-blender-mcp), and verification.
"""

import os
import sys
import shutil
import json
import urllib.request
import platform
import subprocess
from pathlib import Path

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

def download_file(url, dest_path):
    dest_path.parent.mkdir(parents=True, exist_ok=True)
    print(f"Downloading {url} -> {dest_path} ...")
    try:
        urllib.request.urlretrieve(url, dest_path)
        dest_path.chmod(0o755)
        print(f"Successfully downloaded {dest_path.name}")
        return True
    except Exception as e:
        print(f"Warning: Failed to download {url}: {e}")
        return False

def install_antigravity(repo_root, home, skip_downloads, verify):
    plugins_src = repo_root / "plugins"
    target_plugins_dir = home / ".gemini" / "config" / "plugins"
    target_plugins_dir.mkdir(parents=True, exist_ok=True)

    print(f"Installing plugins to Antigravity config dir: {target_plugins_dir}")
    if plugins_src.exists():
        for p in plugins_src.iterdir():
            if p.is_dir():
                dest_plugin = target_plugins_dir / p.name
                if dest_plugin.exists():
                    shutil.rmtree(dest_plugin)
                shutil.copytree(p, dest_plugin)
                
                # Replace {{HOME}} in mcp_config.json if present
                mcp_cfg = dest_plugin / "mcp_config.json"
                if mcp_cfg.exists():
                    try:
                        content = mcp_cfg.read_text(encoding="utf-8")
                        content = content.replace("{{HOME}}", str(home))
                        mcp_cfg.write_text(content, encoding="utf-8")
                    except Exception as e:
                        print(f"Warning: Failed to process mcp_config.json for {p.name}: {e}")

    if not skip_downloads:
        os_name, arch = get_platform_info()
        # codebase-memory-mcp v0.12.1
        cb_bin_dir = home / ".gemini" / "antigravity" / "plugin_data" / "lumitome" / "bin"
        cb_bin = cb_bin_dir / "codebase-memory-mcp"
        if not cb_bin.exists():
            # Fallback URL or mock release binary download
            cb_url = f"https://github.com/EL4CTEO/codebase-memory-mcp/releases/download/v0.12.1/codebase-memory-mcp-{os_name}-{arch}"
            download_file(cb_url, cb_bin)

        # rust-blender-mcp for lumi-motion-3d
        blender_bin_dir = home / ".gemini" / "antigravity" / "plugin_data" / "lumi-motion-3d" / "bin"
        blender_bin = blender_bin_dir / "rust-blender-mcp"
        if not blender_bin.exists():
            blender_url = f"https://github.com/EL4CTEO/rust-blender-mcp/releases/download/latest/rust-blender-mcp-{os_name}-{arch}"
            download_file(blender_url, blender_bin)

    if verify:
        lumitome_ctl = home / ".gemini" / "config" / "plugins" / "lumitome" / "scripts" / "lumi_ctl.py"
        if lumitome_ctl.exists():
            print("Running lumitome self-test...")
            subprocess.run([sys.executable, str(lumitome_ctl), "--self-test"], check=False)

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
                            shutil.copytree(skill, dest_skill)

    # Copy router & universal AGENTS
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
        # Determine default destination paths for other harnesses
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
        else: # generic
            dest = repo_root / "agikit-wonder-skills"

        export_skills_to_harness(repo_root, dest, selected_plugins)

if __name__ == "__main__":
    main()
