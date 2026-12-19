#!/usr/bin/env python3
"""
Installer Lintas-Platform (scripts/install.py)
Supports antigravity, claude, cursor, codex, opencode, generic targets.
Handles plugin copying, mcp_config.json placeholder replacement, binary downloads/installs, and verification.
"""

import hashlib
import os
import re
import sys
import shutil
import json
import tarfile
import urllib.request
import platform
import subprocess
import time
import zipfile
from pathlib import Path, PurePosixPath
from typing import Iterable, Optional

RULES_WARN_BYTES = 16384
RULES_FAIL_BYTES = 24000
AGENTS_MD_MAX_BYTES = 3584
SKILL_FILE_MAX_BYTES = 24000
SKILL_NAME_MAX_CHARS = 64
SKILL_DESC_MAX_CHARS = 1024
SKILL_META_WARN_TOKENS = 6000
DOWNLOAD_TIMEOUT_SEC = 30

CODEMEM_VERSION = "v0.13.0"
CODEMEM_ASSETS = {
    ("linux", "amd64"): (
        "codebase-memory-mcp-linux-amd64-portable.tar.gz",
        "1d5faa15a19db9237fc5ccba5820f9c8c097b9e5001e28e99df7af98614c7681",
    ),
    ("linux", "arm64"): (
        "codebase-memory-mcp-linux-arm64-portable.tar.gz",
        "499af48ba7988bb32c5a416bb7eadf1d199224fa9f0f05133d83bb6da300e558",
    ),
    ("darwin", "amd64"): (
        "codebase-memory-mcp-darwin-amd64.tar.gz",
        "b09ecd25a5c48c2488372cb499ede085375eb3fd5832b6eb4560051234eab2ca",
    ),
    ("darwin", "arm64"): (
        "codebase-memory-mcp-darwin-arm64.tar.gz",
        "c4ec889c02b6d002173090ac12edd4e4070186b09375650bdf42336be63093ba",
    ),
    ("windows", "amd64"): (
        "codebase-memory-mcp-windows-amd64.zip",
        "8b73424bf60e94f74ab8a87476d69f999c6285400ef9e3e42cf391e7ad5f5f1e",
    ),
    ("windows", "arm64"): (
        "codebase-memory-mcp-windows-arm64.zip",
        "5408391ec265530c1bd7c6f50a7f913ab9db9aafdc69ad8a2968c65d20377a27",
    ),
}

BLENDER_MCP_VERSION = "v0.5.7"
BLENDER_MCP_ASSETS = {
    ("linux", "amd64"): (
        "rust-blender-mcp-x86_64-unknown-linux-gnu.tar.gz",
        "ebb4554c7456b129c81c8772a5b4de3385120cf18be14c3be8211c6eea8e5cc9",
        "bmcp_bridge-linux-x64.so",
        "7aabfb3c9f455d743186ea5046e08c2f9535447c6180e66c4ce95cd74f08a531",
    ),
    ("linux", "arm64"): (
        "rust-blender-mcp-aarch64-unknown-linux-gnu.tar.gz",
        "18279073f1a3f06b281e55a421063d5d80e9e0356ebf47fadcdd6cca08ee9fc7",
        "bmcp_bridge-linux-arm64.so",
        "ce5accab5df75cb78b70b0c26f540a984e28e21005eddac90d2f2efcc1364de0",
    ),
    ("darwin", "amd64"): (
        "rust-blender-mcp-x86_64-apple-darwin.tar.gz",
        "405ad92794c052ff86ab76d7c142e4b32bee1e3e7034134d64018ef0bd29e1c5",
        "bmcp_bridge-macos-x64.so",
        "e568ba0c38f5109c3ce646bc54bfc9dab7b72b3dc4642e38addb1a7555ed1bf7",
    ),
    ("darwin", "arm64"): (
        "rust-blender-mcp-aarch64-apple-darwin.tar.gz",
        "796caf2c030938becf35f669ea8852a69828e97547cd6618b22ab800e74f4fd6",
        "bmcp_bridge-macos-arm64.so",
        "522499ec6195a77603602be2ccb5da5af30df728cf915c9e34b06ebaea4efba3",
    ),
    ("windows", "amd64"): (
        "rust-blender-mcp-x86_64-pc-windows-msvc.zip",
        "d854de33200818319916c5eb261a1e31003dbab645e9c876fdfdad4e71d625ab",
        "bmcp_bridge-windows-x64.pyd",
        "8dc4bd4fcd042643af66e8e95b76f213fe3cfc8c289f692c26e7e013afe1b3bb",
    ),
}

FASTSH_VERSION = "v1.5.0"
FASTSH_ASSETS = {
    ("windows", "amd64"): (
        "fastsh-windows-x86_64.exe",
        "046610d0efe44779a141b7a0841a88f02cd82d963743ce61c731a7d918d3d89d",
    ),
    ("windows", "arm64"): (
        "fastsh-windows-arm64.exe",
        "153c1d828cb62233e84af70c5a01b8d08c96d2a15934333bcb986bc10479207b",
    ),
}

_PLACEHOLDER_RE = re.compile(r"\{\{[A-Z0-9_]+\}\}")
_REF_LINK_RE = re.compile(r"(?:\(\s*|`)(references/[A-Za-z0-9._/-]+\.md)(?:\s*\)|`)")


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
            parts: list[str] = [val_raw]
            j = idx + 1
            while j < len(fm_lines):
                nxt = fm_lines[j]
                if not nxt.strip():
                    k = j + 1
                    while k < len(fm_lines) and not fm_lines[k].strip():
                        k += 1
                    if k < len(fm_lines) and fm_lines[k][0] in (" ", "\t"):
                        j += 1
                        continue
                    break
                if nxt[0] in (" ", "\t"):
                    parts.append(nxt.strip())
                    j += 1
                else:
                    break
            joined = " ".join(parts).strip()
            if len(joined) >= 2 and (
                (joined[0] == '"' and joined[-1] == '"') or (joined[0] == "'" and joined[-1] == "'")
            ):
                joined = joined[1:-1].strip()
            fields[key] = joined
            idx = j
    return fields


def validate_plugins_eggbot(
    plugins_dir: Path,
    plugin_names: Optional[Iterable[str]] = None,
    allow_placeholders: bool = False,
) -> tuple[bool, list[str]]:
    plugins_dir = Path(plugins_dir)
    ok = True
    messages: list[str] = []
    skills_seen: dict[str, str] = {}
    plugin_count = 0
    skill_count = 0
    total_meta_bytes = 0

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
                    if not allow_placeholders:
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

                raw_bytes = skill_md.read_bytes()
                skill_size = len(raw_bytes)
                if skill_size > SKILL_FILE_MAX_BYTES:
                    ok = False
                    messages.append(
                        f"FAIL: {rel_s} ({skill_size} bytes) exceeds {SKILL_FILE_MAX_BYTES} bytes limit"
                    )

                raw_text = raw_bytes.decode("utf-8-sig", errors="replace")
                fm = _parse_frontmatter(raw_text)
                fm_name = fm.get("name", "").strip() if fm else ""
                fm_desc = fm.get("description", "").strip() if fm else ""
                if not fm or not fm_name or not fm_desc:
                    ok = False
                    messages.append(f"FAIL: Missing/invalid frontmatter (name/description) in {rel_s}")
                else:
                    if len(fm_name) > SKILL_NAME_MAX_CHARS:
                        ok = False
                        messages.append(
                            f"FAIL: Skill name in {rel_s} ({len(fm_name)} chars) exceeds {SKILL_NAME_MAX_CHARS} chars"
                        )
                    if len(fm_desc) > SKILL_DESC_MAX_CHARS:
                        ok = False
                        messages.append(
                            f"FAIL: Skill description in {rel_s} ({len(fm_desc)} chars) exceeds {SKILL_DESC_MAX_CHARS} chars"
                        )
                    total_meta_bytes += len(fm_name.encode("utf-8")) + len(fm_desc.encode("utf-8"))

                for ref_rel in sorted(set(_REF_LINK_RE.findall(raw_text))):
                    ref_target = skill_md.parent / ref_rel
                    if not ref_target.is_file():
                        ok = False
                        messages.append(f"FAIL: Dangling reference '{ref_rel}' in {rel_s}")

    est_tokens = total_meta_bytes // 4
    messages.append(f"Skill metadata budget: {total_meta_bytes} B (~{est_tokens} tok / 20000 tok cap)")
    if est_tokens > SKILL_META_WARN_TOKENS:
        messages.append(
            f"WARNING: Skill metadata estimate (~{est_tokens} tok) exceeds {SKILL_META_WARN_TOKENS} tok warning threshold"
        )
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
        os_name = "darwin"
    else:
        os_name = "windows"
    
    if machine in ["x86_64", "amd64"]:
        arch = "amd64"
    elif machine in ["aarch64", "arm64"]:
        arch = "arm64"
    else:
        arch = machine
    return os_name, arch


def _atomic_replace_executable(tmp_path: Path, dest_path: Path) -> None:
    dest_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        os.replace(tmp_path, dest_path)
    except PermissionError:
        if os.name == "nt" and dest_path.exists():
            old_path = dest_path.with_suffix(dest_path.suffix + ".old")
            try:
                old_path.unlink(missing_ok=True)
            except OSError:
                old_path = dest_path.with_name(
                    f"{dest_path.name}.{os.getpid()}.{int(time.time() * 1000)}.old"
                )
            os.replace(dest_path, old_path)
            os.replace(tmp_path, dest_path)
        else:
            raise


def _atomic_install_binary(src_path: Path, dest_path: Path) -> None:
    dest_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        if dest_path.exists() and os.path.samefile(src_path, dest_path):
            return
    except OSError as exc:
        print(f"Warning: samefile check skipped for {dest_path.name}: {exc}")
    tmp_path = dest_path.with_name(f".{dest_path.name}.{os.getpid()}.tmp")
    try:
        try:
            os.link(src_path, tmp_path)
        except OSError:
            shutil.copy2(src_path, tmp_path)
        try:
            tmp_path.chmod(0o755)
        except OSError as exc:
            print(f"Warning: chmod failed on {tmp_path.name}: {exc}")
        _atomic_replace_executable(tmp_path, dest_path)
    finally:
        try:
            tmp_path.unlink(missing_ok=True)
        except OSError as exc:
            print(f"Warning: could not remove {tmp_path.name}: {exc}")


def _safe_extract_binary(
    archive_path: Path, dest_bin: Path, target_names: set[str], max_extract_bytes: int = 209715200
) -> bool:
    archive_path = Path(archive_path)
    dest_bin = Path(dest_bin)
    dest_bin.parent.mkdir(parents=True, exist_ok=True)

    def _is_unsafe_name(norm: str) -> bool:
        return (
            not norm
            or norm.startswith("/")
            or bool(re.match(r"^[A-Za-z]:", norm))
            or ".." in norm.split("/")
        )

    def _stream_to_dest(src_stream) -> bool:
        total_bytes = 0
        tmp_path = dest_bin.with_name(f".{dest_bin.name}.{os.getpid()}.tmp")
        try:
            with open(tmp_path, "wb") as out_f:
                while True:
                    chunk = src_stream.read(65536)
                    if not chunk:
                        break
                    total_bytes += len(chunk)
                    if total_bytes > max_extract_bytes:
                        return False
                    out_f.write(chunk)
            try:
                tmp_path.chmod(0o755)
            except OSError as exc:
                print(f"Warning: chmod failed on {tmp_path.name}: {exc}")
            _atomic_replace_executable(tmp_path, dest_bin)
            return True
        finally:
            try:
                tmp_path.unlink(missing_ok=True)
            except OSError as exc:
                print(f"Warning: could not remove {tmp_path.name}: {exc}")

    try:
        if zipfile.is_zipfile(archive_path):
            with zipfile.ZipFile(archive_path, "r") as zf:
                target_info = None
                for info in zf.infolist():
                    norm = info.filename.replace("\\", "/")
                    is_symlink = ((info.external_attr >> 16) & 0o170000) == 0o120000
                    if is_symlink or info.file_size < 0 or info.file_size > max_extract_bytes:
                        return False
                    if info.is_dir():
                        if _is_unsafe_name(norm.rstrip("/")):
                            return False
                        continue
                    if _is_unsafe_name(norm):
                        return False
                    if target_info is None and PurePosixPath(norm).name in target_names:
                        target_info = info
                if target_info is None:
                    return False
                with zf.open(target_info, "r") as src_stream:
                    return _stream_to_dest(src_stream)
        else:
            with tarfile.open(archive_path, "r:*") as tf:
                target_member = None
                for member in tf.getmembers():
                    norm = member.name.replace("\\", "/")
                    if member.issym() or member.islnk() or not (member.isfile() or member.isdir()):
                        return False
                    if member.size < 0 or member.size > max_extract_bytes:
                        return False
                    if member.isdir():
                        clean_dir = norm.rstrip("/")
                        if clean_dir and clean_dir != "." and _is_unsafe_name(clean_dir):
                            return False
                        continue
                    if _is_unsafe_name(norm):
                        return False
                    if target_member is None and PurePosixPath(norm).name in target_names:
                        target_member = member
                if target_member is None:
                    return False
                src_stream = tf.extractfile(target_member)
                if src_stream is None:
                    return False
                with src_stream:
                    return _stream_to_dest(src_stream)
    except Exception as exc:
        print(f"Warning: Failed safe archive extraction from {archive_path.name}: {exc}")
        return False


def _load_versions(bin_dir: Path) -> dict[str, str]:
    vf = bin_dir / ".versions.json"
    if not vf.is_file():
        return {}
    try:
        data = json.loads(vf.read_text(encoding="utf-8"))
        return {str(k): str(v) for k, v in data.items()} if isinstance(data, dict) else {}
    except Exception:
        return {}


def _harden_private_dir(path: Path) -> None:
    path = Path(path)
    path.mkdir(parents=True, exist_ok=True)
    if os.name != "nt" and not path.is_symlink():
        try:
            os.chmod(path, 0o700)
        except OSError as exc:
            print(f"Warning: chmod 0700 failed on {path}: {exc}")


def _atomic_write_text(path: Path, content: str) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    try:
        tmp_path.write_text(content, encoding="utf-8")
        os.replace(tmp_path, path)
    finally:
        try:
            tmp_path.unlink(missing_ok=True)
        except OSError as exc:
            print(f"Warning: could not remove {tmp_path.name}: {exc}")


def _backup_unreadable_json(cfg_path: Path, backup_dir: Path) -> Optional[Path]:
    cfg_path = Path(cfg_path)
    if not cfg_path.is_file():
        return None
    try:
        raw_bytes = cfg_path.read_bytes()
    except OSError as exc:
        print(f"Warning: could not read {cfg_path} for backup check: {exc}")
        return None
    try:
        json.loads(raw_bytes.decode("utf-8-sig"))
        return None
    except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
        _harden_private_dir(backup_dir)
        plugin_label = cfg_path.parent.name or "plugin"
        ts = int(time.time())
        backup_path = backup_dir / f"{plugin_label}.mcp_config.corrupt.{ts}.json"
        idx = 1
        while backup_path.exists():
            backup_path = backup_dir / f"{plugin_label}.mcp_config.corrupt.{ts}.{idx}.json"
            idx += 1
        backup_path.write_bytes(raw_bytes)
        if os.name != "nt" and not backup_path.is_symlink():
            try:
                os.chmod(backup_path, 0o600)
            except OSError as chmod_exc:
                print(f"Warning: chmod 0600 failed on {backup_path}: {chmod_exc}")
        print(f"Warning: Backed up unreadable {cfg_path.name} ({exc}) -> {backup_path}")
        return backup_path


def _save_versions(bin_dir: Path, data: dict[str, str]) -> None:
    _atomic_write_text(bin_dir / ".versions.json", json.dumps(data, indent=2) + "\n")


def discover_antigravity_homes(home: Path, sync_profiles: bool = True) -> list[Path]:
    base = Path(home)
    if not sync_profiles:
        return [base]
    if (
        len(base.parents) >= 3
        and base.parent.name == "profiles"
        and base.parents[1].name == ".antigravity-accounts"
    ):
        acct_root = base.parents[2]
        profiles_dir = base.parent
    elif (base / ".antigravity-accounts" / "profiles").is_dir():
        acct_root = base
        profiles_dir = base / ".antigravity-accounts" / "profiles"
    else:
        return [base]

    candidates: list[Path] = []
    seen: set[str] = set()

    def _add(p: Path) -> None:
        key = os.path.realpath(str(p))
        if key not in seen:
            seen.add(key)
            candidates.append(p)

    if base != acct_root or (acct_root / ".gemini" / "config").is_dir():
        _add(base)
    if (acct_root / ".gemini" / "config").is_dir():
        _add(acct_root)
    if profiles_dir.is_dir():
        for p in sorted(profiles_dir.iterdir()):
            if p.is_dir() and not p.name.startswith(".") and (p / ".gemini").is_dir():
                _add(p)
    return candidates or [base]


def download_file(url, dest_path, expected_sha256=None):
    dest_path = Path(dest_path)
    dest_path.parent.mkdir(parents=True, exist_ok=True)
    print(f"Downloading {url} -> {dest_path} ...")
    dl_tmp = dest_path.with_name(f".{dest_path.name}.{os.getpid()}.dl.tmp")
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Agikit-Wonder-Installer/2.8"})
        with urllib.request.urlopen(req, timeout=DOWNLOAD_TIMEOUT_SEC) as resp, open(dl_tmp, "wb") as out_f:
            while True:
                chunk = resp.read(65536)
                if not chunk:
                    break
                out_f.write(chunk)
        dl_tmp.chmod(0o755)
        if expected_sha256:
            h = hashlib.sha256()
            with open(dl_tmp, "rb") as f:
                while True:
                    chunk = f.read(65536)
                    if not chunk:
                        break
                    h.update(chunk)
            actual = h.hexdigest()
            if actual.lower() != expected_sha256.lower():
                print(f"Warning: SHA256 mismatch for {dest_path.name}! Expected {expected_sha256}, got {actual}")
                return False
        _atomic_replace_executable(dl_tmp, dest_path)
        print(f"Successfully downloaded {dest_path.name}")
        return True
    except Exception as e:
        print(f"Warning: Failed to download {url}: {e}")
        return False
    finally:
        try:
            dl_tmp.unlink(missing_ok=True)
        except OSError as exc:
            print(f"Warning: could not remove {dl_tmp.name}: {exc}")


def install_antigravity(
    repo_root,
    home,
    skip_downloads,
    verify,
    selected_plugins: Optional[list[str]] = None,
    sync_profiles: bool = True,
):
    repo_root = Path(repo_root)
    plugins_src = repo_root / "plugins"
    homes = discover_antigravity_homes(Path(home), sync_profiles=sync_profiles)
    primary_home = homes[0]

    os_name, arch = get_platform_info()
    exe_ext = ".exe" if os_name == "windows" else ""
    cb_bin_name = f"codebase-memory-mcp{exe_ext}"
    blender_bin_name = f"rust-blender-mcp{exe_ext}"
    canonical_bridge_name = "bmcp_bridge.pyd" if os_name == "windows" else "bmcp_bridge.so"

    # 1. Install/upgrade binaries ONCE into primary_home
    primary_lumitome_data = primary_home / ".gemini" / "antigravity" / "plugin_data" / "lumitome"
    _harden_private_dir(primary_lumitome_data)
    primary_cb_dir = primary_lumitome_data / "bin"
    primary_cb_dir.mkdir(parents=True, exist_ok=True)
    primary_cb_bin = primary_cb_dir / cb_bin_name

    primary_blender_dir = primary_home / ".gemini" / "antigravity" / "plugin_data" / "lumi-motion-3d" / "bin"
    primary_blender_dir.mkdir(parents=True, exist_ok=True)
    primary_blender_bin = primary_blender_dir / blender_bin_name

    upstream_bridge_name = ""
    blender_spec = BLENDER_MCP_ASSETS.get((os_name, arch))
    if blender_spec:
        upstream_bridge_name = blender_spec[2]

    if not skip_downloads:
        cb_versions = _load_versions(primary_cb_dir)

        # codebase-memory-mcp v0.13.0
        cb_spec = CODEMEM_ASSETS.get((os_name, arch))
        if cb_spec and not (
            primary_cb_bin.is_file() and cb_versions.get("codebase-memory-mcp") == CODEMEM_VERSION
        ):
            cb_arc_name, cb_arc_sha = cb_spec
            cb_url = f"https://github.com/DeusData/codebase-memory-mcp/releases/download/{CODEMEM_VERSION}/{cb_arc_name}"
            cb_arc_tmp = primary_cb_dir / f".{cb_arc_name}.{os.getpid()}.archive.tmp"
            try:
                if download_file(cb_url, cb_arc_tmp, expected_sha256=cb_arc_sha):
                    if _safe_extract_binary(
                        cb_arc_tmp,
                        primary_cb_bin,
                        {cb_bin_name, "codebase-memory-mcp"},
                        max_extract_bytes=536870912,
                    ):
                        cb_versions["codebase-memory-mcp"] = CODEMEM_VERSION
                        _save_versions(primary_cb_dir, cb_versions)
            finally:
                try:
                    cb_arc_tmp.unlink(missing_ok=True)
                except OSError as exc:
                    print(f"Warning: could not remove {cb_arc_tmp.name}: {exc}")

        # rust-blender-mcp v0.5.7 + bmcp_bridge
        if blender_spec:
            bl_versions = _load_versions(primary_blender_dir)
            bl_arc_name, bl_arc_sha, bridge_name, bridge_sha = blender_spec
            upstream_bridge_path = primary_blender_dir / bridge_name
            canonical_bridge_path = primary_blender_dir / canonical_bridge_name

            if not (
                primary_blender_bin.is_file()
                and bl_versions.get("rust-blender-mcp") == BLENDER_MCP_VERSION
            ):
                bl_url = f"https://github.com/EL4CTEO/rust-blender-mcp/releases/download/{BLENDER_MCP_VERSION}/{bl_arc_name}"
                bl_arc_tmp = primary_blender_dir / f".{bl_arc_name}.{os.getpid()}.archive.tmp"
                try:
                    if download_file(bl_url, bl_arc_tmp, expected_sha256=bl_arc_sha):
                        if _safe_extract_binary(
                            bl_arc_tmp, primary_blender_bin, {blender_bin_name, "rust-blender-mcp"}
                        ):
                            bl_versions["rust-blender-mcp"] = BLENDER_MCP_VERSION
                            _save_versions(primary_blender_dir, bl_versions)
                finally:
                    try:
                        bl_arc_tmp.unlink(missing_ok=True)
                    except OSError as exc:
                        print(f"Warning: could not remove {bl_arc_tmp.name}: {exc}")

            if not (
                upstream_bridge_path.is_file()
                and bl_versions.get("bmcp_bridge") == BLENDER_MCP_VERSION
            ):
                bridge_url = f"https://github.com/EL4CTEO/rust-blender-mcp/releases/download/{BLENDER_MCP_VERSION}/{bridge_name}"
                if download_file(bridge_url, upstream_bridge_path, expected_sha256=bridge_sha):
                    bl_versions["bmcp_bridge"] = BLENDER_MCP_VERSION
                    _save_versions(primary_blender_dir, bl_versions)

            if upstream_bridge_path.is_file():
                _atomic_install_binary(upstream_bridge_path, canonical_bridge_path)

        # fastsh v1.5.0 (Windows only)
        fastsh_spec = FASTSH_ASSETS.get((os_name, arch))
        primary_fastsh_bin = primary_cb_dir / "fastsh.exe"
        if os_name == "windows" and fastsh_spec:
            f_name, f_sha = fastsh_spec
            if not (primary_fastsh_bin.is_file() and cb_versions.get("fastsh") == FASTSH_VERSION):
                f_url = f"https://github.com/QwinkleTee/fastsh/releases/download/{FASTSH_VERSION}/{f_name}"
                if download_file(f_url, primary_fastsh_bin, expected_sha256=f_sha):
                    cb_versions["fastsh"] = FASTSH_VERSION
                    _save_versions(primary_cb_dir, cb_versions)

    # 2. Hardlink/atomic-copy binaries into sibling profiles
    for sib_home in homes[1:]:
        sib_lumitome_data = sib_home / ".gemini" / "antigravity" / "plugin_data" / "lumitome"
        _harden_private_dir(sib_lumitome_data)
        sib_cb_dir = sib_lumitome_data / "bin"
        sib_cb_dir.mkdir(parents=True, exist_ok=True)
        for fname in (cb_bin_name, "fastsh.exe"):
            src_f = primary_cb_dir / fname
            if src_f.is_file():
                _atomic_install_binary(src_f, sib_cb_dir / fname)
        cb_v = _load_versions(primary_cb_dir)
        if cb_v:
            _save_versions(sib_cb_dir, cb_v)

        sib_bl_dir = sib_home / ".gemini" / "antigravity" / "plugin_data" / "lumi-motion-3d" / "bin"
        sib_bl_dir.mkdir(parents=True, exist_ok=True)
        bl_files = [blender_bin_name, canonical_bridge_name]
        if upstream_bridge_name:
            bl_files.append(upstream_bridge_name)
        for fname in bl_files:
            src_f = primary_blender_dir / fname
            if src_f.is_file():
                _atomic_install_binary(src_f, sib_bl_dir / fname)
        bl_v = _load_versions(primary_blender_dir)
        if bl_v:
            _save_versions(sib_bl_dir, bl_v)

    py_exec = resolve_python_cmd()
    py_raw = os.path.normpath(sys.executable) if os.name == "nt" else Path(sys.executable).as_posix()
    _shell_meta = (
        " \t&()[]{}^=;!'+,`~"
        if os.name == "nt"
        else " \t&()[]{}^=;!'+,`~$*?<>|\\"
    )
    py_cmd = f'"{py_raw}"' if any(c in py_raw for c in _shell_meta) else py_raw

    sel_set = None if (not selected_plugins or selected_plugins == ["all"]) else set(selected_plugins)
    installed_plugin_names: list[str] = []
    seen_plugin_dirs: set[str] = set()

    # 3. Sync selected plugins into every profile home (deduped by realpath for symlinked config/plugins)
    for prof_home in homes:
        target_plugins_dir = prof_home / ".gemini" / "config" / "plugins"
        target_plugins_dir.mkdir(parents=True, exist_ok=True)
        real_plugins_dir = os.path.realpath(str(target_plugins_dir))
        if real_plugins_dir in seen_plugin_dirs:
            continue
        seen_plugin_dirs.add(real_plugins_dir)

        canonical_plugins_dir = Path(real_plugins_dir)
        if (
            len(canonical_plugins_dir.parents) >= 3
            and canonical_plugins_dir.name == "plugins"
            and canonical_plugins_dir.parent.name == "config"
            and canonical_plugins_dir.parents[1].name == ".gemini"
        ):
            config_owner_home = canonical_plugins_dir.parents[2]
        else:
            config_owner_home = prof_home

        prof_cb_dir = config_owner_home / ".gemini" / "antigravity" / "plugin_data" / "lumitome" / "bin"
        prof_cb_bin = prof_cb_dir / cb_bin_name
        if prof_cb_bin.is_file():
            final_cb_bin = prof_cb_bin
        else:
            which_cb = shutil.which("codebase-memory-mcp")
            if which_cb:
                final_cb_bin = Path(which_cb)
            else:
                scripts_dir = Path(sys.executable).parent / ("Scripts" if os.name == "nt" else "bin")
                cand_cb = scripts_dir / cb_bin_name
                final_cb_bin = cand_cb if cand_cb.is_file() else prof_cb_bin
        codemem_bin_str = final_cb_bin.as_posix()

        fastsh_bin_path = prof_cb_dir / ("fastsh.exe" if os_name == "windows" else "fastsh")
        fastsh_bin_str = fastsh_bin_path.as_posix()
        home_posix = config_owner_home.as_posix()

        backup_dir = config_owner_home / ".gemini" / "antigravity" / "plugin_data" / "lumitome" / "backups"
        prof_installed: list[str] = []
        print(f"Installing plugins to Antigravity config dir: {canonical_plugins_dir}")
        if plugins_src.exists():
            for p in sorted(plugins_src.iterdir()):
                if not (p.is_dir() and not p.name.startswith(".") and p.name != "__pycache__"):
                    continue
                if sel_set is not None and p.name not in sel_set:
                    continue
                prof_installed.append(p.name)
                dest_plugin = canonical_plugins_dir / p.name
                if dest_plugin.exists():
                    _backup_unreadable_json(dest_plugin / "mcp_config.json", backup_dir)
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
                        if isinstance(servers, dict):
                            if os_name != "windows":
                                servers.pop("lumitome-fastsh", None)
                            for srv_name, srv_cfg in servers.items():
                                if not isinstance(srv_cfg, dict):
                                    continue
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
                        _atomic_write_text(mcp_cfg, json.dumps(data, indent=2) + "\n")
                    except Exception as e:
                        print(f"Warning: Failed to process mcp_config.json for {p.name}: {e}")

                # Replace placeholders in hooks.json via json.loads/dumps
                hooks_json = dest_plugin / "hooks.json"
                if hooks_json.exists():
                    try:
                        h_data = json.loads(hooks_json.read_text(encoding="utf-8"))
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
                        _atomic_write_text(hooks_json, json.dumps(h_data, indent=2) + "\n")
                    except Exception as e:
                        print(f"Warning: Failed to process hooks.json for {p.name}: {e}")

        if prof_home == primary_home:
            installed_plugin_names = prof_installed

    if verify:
        if not verify_antigravity(
            homes,
            installed_plugin_names or selected_plugins,
            repo_root,
            run_self_test=True,
        ):
            sys.exit(1)


def verify_antigravity(
    homes: list[Path],
    selected_plugins: Optional[list[str]],
    repo_root: Path,
    run_self_test: bool = False,
) -> bool:
    repo_root = Path(repo_root)
    plugins_src = repo_root / "plugins"
    if not selected_plugins or selected_plugins == ["all"]:
        if plugins_src.is_dir():
            plugin_names = sorted(
                p.name
                for p in plugins_src.iterdir()
                if p.is_dir() and not p.name.startswith(".") and p.name != "__pycache__"
            )
        else:
            plugin_names = []
    else:
        plugin_names = sorted(set(selected_plugins))

    if not homes:
        print("FAIL: No Antigravity home directories discovered.")
        return False

    verify_ok = True
    if run_self_test:
        lumitome_ctl = homes[0] / ".gemini" / "config" / "plugins" / "lumitome" / "scripts" / "lumi_ctl.py"
        if lumitome_ctl.is_file():
            print("Running lumitome self-test...")
            st_res = subprocess.run([sys.executable, "-B", str(lumitome_ctl), "--self-test"], check=False)
            if st_res.returncode != 0:
                print(f"FAIL: lumi_ctl.py --self-test exited with {st_res.returncode}")
                verify_ok = False
        elif not plugin_names or "lumitome" in plugin_names:
            print(f"FAIL: lumitome control script not found: {lumitome_ctl}")
            verify_ok = False

    agy_bin = shutil.which("agy")
    seen_plugin_dirs: set[str] = set()
    for prof_home in homes:
        target_plugins_dir = prof_home / ".gemini" / "config" / "plugins"
        real_plugins_dir = os.path.realpath(str(target_plugins_dir))
        if real_plugins_dir in seen_plugin_dirs:
            continue
        seen_plugin_dirs.add(real_plugins_dir)

        print(f"Checking Antigravity rules budget & Eggbot validator for {prof_home}...")
        if not target_plugins_dir.is_dir():
            print(f"FAIL: plugins directory not found: {target_plugins_dir}")
            verify_ok = False
            continue

        budget_ok, _, budget_msgs = verify_rules_budget(
            target_plugins_dir, plugin_names=plugin_names
        )
        for msg in budget_msgs:
            print(msg)
        if not budget_ok:
            verify_ok = False

        eggbot_ok, eggbot_msgs = validate_plugins_eggbot(
            target_plugins_dir, plugin_names=plugin_names
        )
        for msg in eggbot_msgs:
            print(msg)
        if not eggbot_ok:
            verify_ok = False

        if agy_bin:
            print(f"Validating installed plugins via agy plugin validate ({prof_home})...")
            for pname in plugin_names:
                dest_plugin = target_plugins_dir / pname
                if dest_plugin.is_dir():
                    res = subprocess.run(
                        [agy_bin, "plugin", "validate", str(dest_plugin)],
                        capture_output=True,
                        text=True,
                        check=False,
                    )
                    if res.returncode != 0:
                        print(f"Warning: agy plugin validate failed for {pname}: {res.stdout} {res.stderr}")

    os_name, _ = get_platform_info()
    exe_ext = ".exe" if os_name == "windows" else ""
    cb_bin_name = f"codebase-memory-mcp{exe_ext}"
    seen_pdata_dirs: set[str] = set()
    for prof_home in homes:
        pdata_dir = prof_home / ".gemini" / "antigravity" / "plugin_data" / "lumitome"
        real_pdata = os.path.realpath(str(pdata_dir))
        if real_pdata in seen_pdata_dirs:
            continue
        seen_pdata_dirs.add(real_pdata)
        cb_bin = pdata_dir / "bin" / cb_bin_name
        if cb_bin.is_file():
            print(f"Binary OK ({prof_home.name}): {cb_bin}")
        else:
            print(f"Warning: {cb_bin_name} not found in {pdata_dir / 'bin'}")

    return verify_ok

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
    parser.add_argument("--verify-only", action="store_true", help="Read-only verification of installed Antigravity plugins")
    parser.add_argument("--no-sync-profiles", action="store_true", help="Restrict Antigravity install to single profile")
    args = parser.parse_args()

    if args.verify_only and args.target != "antigravity":
        print("FAIL: --verify-only is only supported for --target antigravity", file=sys.stderr)
        sys.exit(1)

    repo_root = Path(__file__).parent.parent.absolute()
    home = Path(args.home)
    selected_plugins = [p.strip() for p in args.plugins.split(",")] if args.plugins != "all" else ["all"]

    if args.target == "antigravity":
        if args.verify_only:
            homes = discover_antigravity_homes(home, sync_profiles=not args.no_sync_profiles)
            ok = verify_antigravity(
                homes,
                selected_plugins,
                repo_root,
                run_self_test=False,
            )
            if not ok:
                sys.exit(1)
        else:
            install_antigravity(
                repo_root,
                home,
                args.skip_downloads,
                args.verify,
                selected_plugins=selected_plugins,
                sync_profiles=not args.no_sync_profiles,
            )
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
