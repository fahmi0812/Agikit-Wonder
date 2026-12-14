#!/usr/bin/env python3
"""
Installer Lintas-Platform (scripts/install.py)
Supports antigravity, claude, cursor, codex, opencode, generic targets.
Handles plugin copying, mcp_config.json placeholder replacement, binary downloads/installs, and verification.
"""

import os
import re
import sys
import shutil
import json
import urllib.request
import platform
import subprocess
from pathlib import Path
from typing import Iterable, Optional

RULES_WARN_BYTES = 16384
RULES_FAIL_BYTES = 24576
AGENTS_MD_MAX_BYTES = 3584

_PLACEHOLDER_RE = re.compile(r"\{\{[A-Z0-9_]+\}\}")


def verify_rules_budget(
    plugins_dir: Path, plugin_names: Optional[Iterable[str]] = None
) -> tuple[bool, int, list[str]]:
    plugins_dir = Path(plugins_dir)
    ok = True
    repo_total = 0
    global_total = 0
    messages: list[str] = []
    scoped = set(plugin_names) if plugin_names is not None else None

    if plugins_dir.is_dir():
        for rf in sorted(plugins_dir.glob("*/rules/*.md")):
            size = len(rf.read_bytes())
            global_total += size
            plugin_name = rf.parent.parent.name
            is_repo = scoped is None or plugin_name in scoped
            if is_repo:
                repo_total += size
            rel = rf.relative_to(plugins_dir).as_posix()
            tag = "" if is_repo else " (3rd-party)"
            messages.append(f"Rule {rel}{tag}: {size} bytes")

        agents_md = plugins_dir / "lumitome" / "rules" / "AGENTS.md"
        if agents_md.is_file():
            agents_size = len(agents_md.read_bytes())
            if agents_size > AGENTS_MD_MAX_BYTES:
                ok = False
                messages.append(
                    f"FAIL: lumitome/rules/AGENTS.md ({agents_size} bytes) exceeds {AGENTS_MD_MAX_BYTES} bytes"
                )

    if scoped is None:
        messages.append(f"Rules budget total: {global_total} / {RULES_FAIL_BYTES} bytes")
    else:
        messages.append(
            f"Rules budget (Agikit-Wonder): {repo_total} / {RULES_FAIL_BYTES} bytes | "
            f"Global (with 3rd-party): {global_total} / {RULES_FAIL_BYTES} bytes"
        )

    if repo_total > RULES_FAIL_BYTES:
        ok = False
        messages.append(f"FAIL: Total rules ({repo_total} bytes) exceeds {RULES_FAIL_BYTES} bytes")
    elif repo_total > RULES_WARN_BYTES:
        messages.append(f"WARNING: Total rules ({repo_total} bytes) exceeds {RULES_WARN_BYTES} bytes")

    if scoped is not None and global_total > repo_total:
        if global_total > RULES_FAIL_BYTES:
            messages.append(
                f"WARNING: Global rules including 3rd-party plugins ({global_total} bytes) exceeds {RULES_FAIL_BYTES} bytes"
            )
        elif global_total > RULES_WARN_BYTES and repo_total <= RULES_WARN_BYTES:
            messages.append(
                f"WARNING: Global rules including 3rd-party plugins ({global_total} bytes) exceeds {RULES_WARN_BYTES} bytes"
            )

    return ok, (global_total if scoped is None else repo_total), messages


def _parse_frontmatter(raw_text: str) -> dict[str, str] | None:
    text = raw_text.lstrip("\ufeff")
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None
    end_idx = None
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            end_idx = i
            break
    if end_idx is None:
        return None

    fm_lines = lines[1:end_idx]
    fields: dict[str, str] = {}
    idx = 0
    while idx < len(fm_lines):
        line = fm_lines[idx]
        if not line.strip() or line.lstrip().startswith("#"):
            idx += 1
            continue
        m = re.match(r"^([A-Za-z0-9_-]+)\s*:\s*(.*)$", line)
        if not m:
            idx += 1
            continue
        key = m.group(1)
        val_raw = m.group(2).strip()
        if re.match(r"^[|>][+-]?\d*$", val_raw) or val_raw == "":
            block_lines: list[str] = []
            j = idx + 1
            while j < len(fm_lines):
                nxt = fm_lines[j]
                if not nxt.strip():
                    block_lines.append("")
                    j += 1
                    continue
                if nxt[0] in (" ", "\t"):
                    block_lines.append(nxt.strip())
                    j += 1
                else:
                    break
            fields[key] = " ".join(part for part in block_lines if part).strip()
            idx = j
        else:
            if len(val_raw) >= 2 and (
                (val_raw[0] == '"' and val_raw[-1] == '"') or (val_raw[0] == "'" and val_raw[-1] == "'")
            ):
                val_raw = val_raw[1:-1]
            fields[key] = val_raw.strip()
            idx += 1
    return fields


def validate_plugins_eggbot(
    plugins_dir: Path, plugin_names: Optional[Iterable[str]] = None
) -> tuple[bool, list[str]]:
    plugins_dir = Path(plugins_dir)
    ok = True
    messages: list[str] = []
    skills_seen: dict[str, str] = {}
    plugin_count = 0
    skill_count = 0

    if not plugins_dir.is_dir():
        return False, [f"FAIL: plugins directory not found: {plugins_dir}"]

    candidate_dirs: list[Path] = []
    if plugin_names is not None:
        for name in sorted(set(plugin_names)):
            if not name or "/" in name or "\\" in name or name in (".", ".."):
                ok = False
                messages.append(f"FAIL: Missing installed plugin directory {name}")
                continue
            p = plugins_dir / name
            if not p.is_dir():
                ok = False
                messages.append(f"FAIL: Missing installed plugin directory {name}")
            else:
                candidate_dirs.append(p)
    else:
        for p in sorted(plugins_dir.iterdir()):
            if not p.is_dir() or p.name.startswith(".") or p.name == "__pycache__":
                continue
            has_marker = any(
                [
                    (p / "plugin.json").exists(),
                    (p / "skills").is_dir(),
                    (p / "agents").is_dir(),
                    (p / "hooks").is_dir(),
                    (p / "hooks.json").exists(),
                    (p / "mcp_config.json").exists(),
                ]
            )
            if has_marker:
                candidate_dirs.append(p)

    for p in candidate_dirs:
        plugin_count += 1

        pj = p / "plugin.json"
        if not pj.is_file():
            ok = False
            messages.append(f"FAIL: Missing plugin.json in {p.name}")
        else:
            try:
                pdata = json.loads(pj.read_text(encoding="utf-8-sig"))
                if not isinstance(pdata, dict) or not str(pdata.get("name") or "").strip():
                    ok = False
                    messages.append(f"FAIL: plugin.json missing non-empty 'name' in {p.name}")
            except Exception as exc:
                ok = False
                messages.append(f"FAIL: Invalid JSON in {p.name}/plugin.json: {exc}")

        for cfg_path in (p / "hooks.json", p / "hooks" / "hooks.json", p / "mcp_config.json"):
            if cfg_path.is_file():
                rel_cfg = cfg_path.relative_to(plugins_dir).as_posix()
                try:
                    raw_cfg = cfg_path.read_text(encoding="utf-8-sig")
                    json.loads(raw_cfg)
                    m_ph = _PLACEHOLDER_RE.search(raw_cfg)
                    if m_ph:
                        ok = False
                        messages.append(f"FAIL: Unresolved placeholder {m_ph.group(0)} in {rel_cfg}")
                except Exception as exc:
                    ok = False
                    messages.append(f"FAIL: Invalid JSON in {rel_cfg}: {exc}")

        agents_dir = p / "agents"
        if agents_dir.is_dir():
            for agent_md in sorted(agents_dir.glob("*.md")):
                rel_a = agent_md.relative_to(plugins_dir).as_posix()
                fm = _parse_frontmatter(agent_md.read_text(encoding="utf-8-sig", errors="replace"))
                if not fm or not fm.get("name", "").strip() or not fm.get("description", "").strip():
                    ok = False
                    messages.append(f"FAIL: Missing/invalid frontmatter (name/description) in {rel_a}")

        skills_dir = p / "skills"
        if skills_dir.is_dir():
            for skill_md in sorted(skills_dir.glob("*/SKILL.md")):
                skill_count += 1
                skill_name = skill_md.parent.name
                rel_s = skill_md.relative_to(plugins_dir).as_posix()
                if skill_name in skills_seen:
                    ok = False
                    messages.append(
                        f"FAIL: Duplicate skill '{skill_name}' in '{p.name}' and '{skills_seen[skill_name]}'"
                    )
                else:
                    skills_seen[skill_name] = p.name
                fm = _parse_frontmatter(skill_md.read_text(encoding="utf-8-sig", errors="replace"))
                if not fm or not fm.get("name", "").strip() or not fm.get("description", "").strip():
                    ok = False
                    messages.append(f"FAIL: Missing/invalid frontmatter (name/description) in {rel_s}")

    status = "PASS" if ok else "FAIL"
    messages.append(f"Dr. Eggbot validator: {status} ({plugin_count} plugins, {skill_count} skills)")
    return ok, messages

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

    installed_plugin_names: list[str] = []
    print(f"Installing plugins to Antigravity config dir: {target_plugins_dir}")
    if plugins_src.exists():
        for p in sorted(plugins_src.iterdir()):
            if p.is_dir() and not p.name.startswith(".") and p.name != "__pycache__":
                installed_plugin_names.append(p.name)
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
                        py_cmd = f'"{py_exec}"' if " " in py_exec else py_exec
                        plugin_dir_str = dest_plugin.as_posix()

                        def walk_and_fix_hooks(node):
                            if isinstance(node, dict):
                                for k, v in node.items():
                                    if k == "command" and isinstance(v, str):
                                        cmd_str = v.strip()
                                        for prefix in ("/usr/bin/python3", "{{PYTHON}}", "python3"):
                                            if cmd_str.startswith(prefix + " ") or cmd_str == prefix:
                                                remainder = cmd_str[len(prefix):].lstrip()
                                                cmd_str = f"{py_cmd} {remainder}".strip()
                                                break
                                        if "{{PLUGIN_DIR}}" in cmd_str:
                                            if " " in plugin_dir_str and not re.search(
                                                r"[\"'][^\"']*\{\{PLUGIN_DIR\}\}", cmd_str
                                            ):
                                                cmd_str = re.sub(
                                                    r"\{\{PLUGIN_DIR\}\}([^\s\"']*)",
                                                    lambda m: f'"{plugin_dir_str}{m.group(1)}"',
                                                    cmd_str,
                                                )
                                            else:
                                                cmd_str = cmd_str.replace("{{PLUGIN_DIR}}", plugin_dir_str)
                                        if "{{HOME}}" in cmd_str:
                                            cmd_str = cmd_str.replace("{{HOME}}", home_posix)
                                        node[k] = cmd_str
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
        verify_ok = True
        lumitome_ctl = home / ".gemini" / "config" / "plugins" / "lumitome" / "scripts" / "lumi_ctl.py"
        if lumitome_ctl.exists():
            print("Running lumitome self-test...")
            st_res = subprocess.run([sys.executable, "-B", str(lumitome_ctl), "--self-test"], check=False)
            if st_res.returncode != 0:
                print(f"FAIL: lumi_ctl.py --self-test exited with {st_res.returncode}")
                verify_ok = False

        print("Checking global Antigravity rules budget across all installed plugins...")
        budget_ok, _, budget_msgs = verify_rules_budget(
            target_plugins_dir, plugin_names=installed_plugin_names
        )
        for msg in budget_msgs:
            print(msg)
        if not budget_ok:
            verify_ok = False

        eggbot_ok, eggbot_msgs = validate_plugins_eggbot(
            target_plugins_dir, plugin_names=installed_plugin_names
        )
        for msg in eggbot_msgs:
            print(msg)
        if not eggbot_ok:
            verify_ok = False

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

        if not verify_ok:
            sys.exit(1)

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
