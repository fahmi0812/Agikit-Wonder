#!/usr/bin/env python3
"""L3 Structural Code Map generator (<=120 lines, zero LLM narrative)."""

import hashlib
import json
import os
import re
from pathlib import Path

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


def workspace_hash(workspace: str) -> str:
    return hashlib.sha1(os.path.realpath(workspace).encode("utf-8")).hexdigest()[:12]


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


def generate_structural_map(workspace: str, plugin_data: Path, max_lines: int = 120) -> str:
    ws = Path(os.path.realpath(workspace))
    lines: list[str] = [f"# L3 Structural Map: `{ws.name}`", f"Root: `{ws}`", ""]

    cmds = _extract_commands(ws)
    if cmds:
        lines.append("## Commands")
        lines.extend(cmds)
        lines.append("")

    lines.append("## Layout (depth <= 2)")
    try:
        entries = sorted(
            [e for e in ws.iterdir() if e.name not in SKIP_DIRS],
            key=lambda p: (not p.is_dir(), p.name.lower()),
        )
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
                lines.append(f"- `{entry.name}/`{suffix}")
            else:
                lines.append(f"- `{entry.name}`")
        if len(entries) > 28:
            lines.append(f"- ...(+{len(entries) - 28} more entries)")
    except Exception:
        pass

    lines.extend(
        [
            "",
            "## Boundaries",
            "- Secrets (`.env*`, `~/.ssh/id_*`, credentials) & `.git/hooks` diblokir.",
            "- Gunakan MCP `lumitome-codemem` (di repo git) untuk pencarian AST/call-graph hemat konteks.",
        ]
    )

    cap = max(20, min(150, int(max_lines)))
    content = "\n".join(lines[:cap]) + "\n"

    try:
        maps_dir = Path(plugin_data) / "maps"
        maps_dir.mkdir(parents=True, exist_ok=True)
        out_path = maps_dir / f"{workspace_hash(str(ws))}.md"
        out_path.write_text(content, encoding="utf-8")
    except Exception:
        pass

    return content
