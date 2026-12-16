#!/usr/bin/env python3
"""L3 Structural Code Map generator (<=120 lines, zero LLM narrative)."""

import json
import os
import re
import subprocess
import sys
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from lumi_ctl import workspace_hash  # noqa: E402

SKIP_DIRS = {
    ".git",
    "node_modules",
    ".tmp",
    "dist",
    "build",
    "__pycache__",
    ".venv",
    "venv",
    ".next",
    "target",
    ".cache",
    "coverage",
}


def _is_agy_fast_installed(ws: Path) -> bool:
    try:
        home_plugin = Path.home() / ".gemini" / "config" / "plugins" / "agy-fast" / "plugin.json"
        ws_plugin = ws / ".agents" / "plugins" / "agy-fast" / "plugin.json"
        here = Path(__file__).resolve()
        rel_plugin = (
            len(here.parents) >= 3
            and here.parents[2].name == "plugins"
            and (here.parents[2] / "agy-fast" / "plugin.json").is_file()
        )
        return home_plugin.is_file() or ws_plugin.is_file() or rel_plugin
    except Exception:
        return False


def _extract_git_state(ws: Path) -> str:
    if not (ws / ".git").exists():
        return ""
    try:
        res = subprocess.run(
            ["git", "-C", str(ws), "--no-optional-locks", "status", "--porcelain=v1", "-b", "-uno"],
            capture_output=True,
            text=True,
            timeout=0.5 if os.name == "nt" else 0.3,
            env={**os.environ, "GIT_OPTIONAL_LOCKS": "0"},
            **({"creationflags": getattr(subprocess, "CREATE_NO_WINDOW", 0)} if os.name == "nt" else {}),
        )
        if res.returncode != 0 or not res.stdout.strip():
            return ""
        lines = res.stdout.splitlines()
        branch_line = lines[0] if lines else ""
        if branch_line.startswith("## "):
            branch_part = branch_line[3:].split("...")[0].strip()
            if "No commits yet on" in branch_part:
                branch = branch_part.split("No commits yet on")[-1].strip()
            elif "HEAD (no branch)" in branch_part or branch_part == "HEAD":
                branch = "detached"
            else:
                branch = branch_part.split()[0]
        else:
            branch = "unknown"

        dirty = len([l for l in lines[1:] if l.strip()])
        if dirty == 0:
            return f"Git: branch={branch}, clean"
        else:
            return f"Git: branch={branch}, dirty={dirty} files"
    except Exception:
        return ""


def _extract_commands(ws: Path) -> list[str]:
    cmds: list[str] = []

    pkg = ws / "package.json"
    if pkg.is_file():
        try:
            data = json.loads(pkg.read_text(encoding="utf-8", errors="replace"))
            scripts = data.get("scripts")
            if isinstance(scripts, dict):
                for k, v in list(scripts.items())[:14]:
                    cmds.append(f"- `npm run {k}`: `{str(v).strip()[:75]}`")
        except Exception:
            pass

    pyproj = ws / "pyproject.toml"
    if pyproj.is_file() and len(cmds) < 16:
        try:
            txt = pyproj.read_text(encoding="utf-8", errors="replace")
            if "pytest" in txt:
                cmds.append("- `pytest` (detected in pyproject.toml)")
            if "ruff" in txt:
                cmds.append("- `ruff check .` (detected in pyproject.toml)")
        except Exception:
            pass

    makefile = ws / "Makefile"
    if makefile.is_file() and len(cmds) < 16:
        try:
            for line in makefile.read_text(encoding="utf-8", errors="replace").splitlines():
                m = re.match(r"^([a-zA-Z0-9_.-]+)\s*:", line)
                if m and not m.group(1).startswith("."):
                    cmds.append(f"- `make {m.group(1)}`")
                    if len(cmds) >= 16:
                        break
        except Exception:
            pass

    if (ws / "Cargo.toml").is_file() and len(cmds) < 16:
        cmds.append("- `cargo test` / `cargo check`")
    if (ws / "go.mod").is_file() and len(cmds) < 16:
        cmds.append("- `go test ./...`")

    return cmds[:16]


def generate_structural_map(
    workspace: str,
    plugin_data: Path,
    max_lines: int = 120,
    max_bytes: int = 2400,
    skip_if_agy_fast: bool = True,
    write_cache: bool = True,
) -> str:
    ws = Path(os.path.realpath(workspace))
    cap = max(20, min(150, int(max_lines)))

    boundaries_lines = [
        "## Boundaries",
        "- Secrets (`.env*`, `~/.ssh/id_*`, credentials) & `.git/hooks` diblokir.",
        "- Gunakan MCP `lumitome-codemem` (di repo git) untuk pencarian AST/call-graph hemat konteks.",
    ]

    if skip_if_agy_fast and _is_agy_fast_installed(ws):
        header_lines = [f"# L3 Structural Map: `{ws.name}`", f"Root: `{ws}`"]
        git_st = _extract_git_state(ws)
        if git_st:
            header_lines.append(git_st)
        header_lines.append("")
        content = "\n".join(header_lines + boundaries_lines) + "\n"
        if write_cache:
            try:
                maps_dir = Path(plugin_data) / "maps"
                maps_dir.mkdir(parents=True, exist_ok=True)
                out_path = maps_dir / f"{workspace_hash(str(ws))}.md"
                out_path.write_text(content, encoding="utf-8")
            except OSError as exc:
                sys.stderr.write(f"[l3_map] cache write skipped: {exc}\n")
        return content

    header_lines = [f"# L3 Structural Map: `{ws.name}`", f"Root: `{ws}`"]
    git_st = _extract_git_state(ws)
    if git_st:
        header_lines.append(git_st)

    footer_lines = [""] + boundaries_lines

    # Budget calculation for body items
    fixed_intro = "\n".join(header_lines) + "\n\n"
    fixed_footer = "\n" + "\n".join(footer_lines) + "\n"
    fixed_bytes = len((fixed_intro + fixed_footer).encode("utf-8"))

    body_candidates: list[str] = []
    cmds = _extract_commands(ws)
    if cmds:
        body_candidates.append("## Commands")
        body_candidates.extend(cmds)
        body_candidates.append("")

    body_candidates.append("## Layout (depth <= 2)")
    try:
        entries = sorted(
            [e for e in ws.iterdir() if e.name not in SKIP_DIRS],
            key=lambda p: (not p.is_dir(), p.name.lower()),
        )
        layout_lines = []
        for entry in entries[:28]:
            if entry.is_dir():
                sub_names: list[str] = []
                try:
                    subs = sorted(
                        [s for s in entry.iterdir() if s.name not in SKIP_DIRS],
                        key=lambda p: (not p.is_dir(), p.name.lower()),
                    )
                    for s in subs[:10]:
                        sub_names.append(f"{s.name}/" if s.is_dir() else s.name)
                    if len(subs) > 10:
                        sub_names.append(f"...(+{len(subs) - 10})")
                except Exception:
                    pass
                suffix = f" ({', '.join(sub_names)})" if sub_names else ""
                layout_lines.append(f"- `{entry.name}/`{suffix}")
            else:
                layout_lines.append(f"- `{entry.name}`")
        if len(entries) > 28:
            layout_lines.append(f"- ...(+{len(entries) - 28} more entries)")
        body_candidates.extend(layout_lines)
    except Exception:
        pass

    # Assemble body lines respecting max_bytes and max_lines (cap)
    selected_body = []
    current_bytes = fixed_bytes
    current_lines = len(header_lines) + len(footer_lines)

    for item in body_candidates:
        item_bytes = len((item + "\n").encode("utf-8"))
        if current_bytes + item_bytes > max_bytes or current_lines + 1 >= cap:
            break
        selected_body.append(item)
        current_bytes += item_bytes
        current_lines += 1

    final_lines = header_lines + [""] + selected_body + footer_lines
    content = "\n".join(final_lines) + "\n"

    if write_cache:
        try:
            maps_dir = Path(plugin_data) / "maps"
            maps_dir.mkdir(parents=True, exist_ok=True)
            out_path = maps_dir / f"{workspace_hash(str(ws))}.md"
            out_path.write_text(content, encoding="utf-8")
        except OSError as exc:
            sys.stderr.write(f"[l3_map] cache write skipped: {exc}\n")

    return content
