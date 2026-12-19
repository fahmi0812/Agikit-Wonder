#!/usr/bin/env python3
"""Lumitome lifecycle hook engine for Antigravity (SessionStart, PreInvocation, PreToolUse, PostToolUse, Stop)."""

from __future__ import annotations

import collections
import datetime
import json
import os
import re
import shlex
import sys
from pathlib import Path
from typing import Any, Optional

SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "scripts"
_CTL_LOADED = False

MODES: Any = None
get_state_path: Any = None
infer_reviewer_axis: Any = None
load_state: Any = None
load_witness: Any = None
resolve_role_model: Any = None
save_state: Any = None
save_witness: Any = None


def _ensure_ctl() -> None:
    global _CTL_LOADED
    if _CTL_LOADED:
        return
    if str(SCRIPTS_DIR) not in sys.path:
        sys.path.insert(0, str(SCRIPTS_DIR))
    import lumi_ctl

    g = globals()
    for name in (
        "MODES",
        "get_state_path",
        "infer_reviewer_axis",
        "load_state",
        "load_witness",
        "resolve_role_model",
        "save_state",
        "save_witness",
    ):
        if g.get(name) is None:
            g[name] = getattr(lumi_ctl, name)
    _CTL_LOADED = True

LUMITOME_ROLES = ("lumi-thinking", "lumi-search", "lumi-builder", "lumi-reviewer", "agikit-design-critic")

READONLY_CMD_VERBS = {
    "ls",
    "find",
    "rg",
    "grep",
    "cat",
    "head",
    "tail",
    "wc",
    "stat",
    "file",
    "pwd",
    "which",
    "echo",
    "printf",
    "jq",
    "cut",
    "sort",
    "uniq",
    "tr",
    "awk",
    "dirname",
    "basename",
    "realpath",
    "uname",
    "get-content",
    "get-childitem",
    "test-path",
    "get-command",
    "select-string",
    "where-object",
    "select-object",
    "format-table",
}
READONLY_GIT_SUBS = {"status", "diff", "log", "show", "branch", "rev-parse", "ls-files"}

TEST_CMD_PATTERNS = [
    re.compile(r"^(?:npm|pnpm|yarn|bun)\s+(?:test|run\s+(?:test|lint|validate|check|build))\b", re.IGNORECASE),
    re.compile(r"^(?:cargo|go)\s+(?:test|check|vet|clippy)\b", re.IGNORECASE),
    re.compile(r"^(?:deno|flutter|swift|dotnet)\s+(?:test|build)\b", re.IGNORECASE),
    re.compile(r"^(?:\.?[\\/]?mvnw(?:\.cmd)?|mvn|\.?[\\/]?gradlew(?:\.bat)?|gradle)\s+(?:test|check)\b", re.IGNORECASE),
    re.compile(r"^make\s+(?:-C\s+\S+\s+)?(?:test|check|lint|build)\b", re.IGNORECASE),
    re.compile(r"^(?:[^\s;&|]+[\\/])?godot(?:[\w.-]*)(?:\.exe)?\s(?!.*(?:--version|--help)(?=\s|$))(?:.*--headless(?=\s|$)|.*(?:gdunit|gut_cmdln|\bgut\b))", re.IGNORECASE),
    re.compile(r"^(?:[^\s;&|]+[\\/])?typst(?:\.exe)?\s+compile(?=\s)(?!.*(?:--version|--help)(?=\s|$))", re.IGNORECASE),
    re.compile(
        r"^(?:(?:node|bun|deno)(?:\.exe)?\s+)?(?:(?:[^\s\"';&|]+[\\/])?design-(?:loop|snapshot)\.mjs|\"(?:[^\s\"';&|]+[\\/])?design-(?:loop|snapshot)\.mjs\"|'(?:[^\s\"';&|]+[\\/])?design-(?:loop|snapshot)\.mjs')(?!.*(?:--help|--version)(?=\s|$))(?:\s|$)",
        re.IGNORECASE,
    ),
    re.compile(r"^(?:[^\s;&|]+[\\/])?blender(?:\.exe)?(?=\s)(?!.*(?:--version|--help)(?=\s|$))(?=.*\s(?:-b|--background)(?=\s|$)).*\s(?:--python(?:-expr)?|-P)(?:\s+\S|=\S)", re.IGNORECASE),
]

SYNTAX_CMD_PATTERNS = [
    re.compile(r"^(?:bash|sh|zsh)\s+-n\b", re.IGNORECASE),
    re.compile(r"^(?:ruby)\s+-c\b", re.IGNORECASE),
    re.compile(r"^(?:php)\s+-l\b", re.IGNORECASE),
]

NON_CODE_EXTS = {".md", ".markdown", ".txt", ".rst", ".adoc", ".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp", ".ico", ".pdf", ".lock"}
NON_CODE_NAMES = {"license", "notice", ".gitignore", ".gitattributes", ".editorconfig"}

SAFETY_CMD_PATTERNS = [
    re.compile(r"(^|[;&|]\s*)sudo\s+", re.IGNORECASE),
    re.compile(r"\brm\s+-[a-zA-Z]*r[a-zA-Z]*f[a-zA-Z]*\s+(/|~|\$HOME)(\s|$)"),
    re.compile(r"\brm\s+-[a-zA-Z]*f[a-zA-Z]*r[a-zA-Z]*\s+(/|~|\$HOME)(\s|$)"),
    re.compile(r"(\.ssh/id_|\.gnupg|\.aws/credentials|\.lumitome/credentials\.json)"),
]

# Layer A Daemon Guard token-level anti-ReDoS regexes (O(N), zero nested quantifiers)
_ENV_ASSIGN_TOKEN_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")
_TIMEOUT_DUR_RE = re.compile(r"^\d+(?:\.\d+)?[smhd]?$", re.IGNORECASE)
_TAIL_SHORT_FOLLOW_RE = re.compile(r"^-[A-EG-Za-eg-z0-9]*[fF][A-Za-z0-9]*$")
_TAIL_LONG_FOLLOW_RE = re.compile(r"^--follow(?:=(?:name|descriptor))?$")
_PYTEST_SHORT_LOOP_RE = re.compile(r"^-[fqvxs]+$")
_WATCH_FLAG_ON_RE = re.compile(r"^--watch(?:=(?:true|1))?$", re.IGNORECASE)
_WATCH_ALL_FLAG_ON_RE = re.compile(r"^--watchall(?:=(?:true|1))?$", re.IGNORECASE)
_WATCH_FLAG_OFF_RE = re.compile(r"^--watch(?:all)?=(?:false|0)$", re.IGNORECASE)
_DETACH_SHORT_FLAG_RE = re.compile(r"^-[A-Za-ce-z]*d[A-Za-z]*$")


def _parse_invocation_num(val) -> int:
    if isinstance(val, bool):
        return 0
    if isinstance(val, int):
        return val
    if isinstance(val, str):
        try:
            return int(val.strip())
        except Exception:
            return 0
    return 0


def _is_non_code_tool_call(tc: dict) -> bool:
    args = tc.get("args")
    if not isinstance(args, dict):
        return False
    target_path = str(args.get("Path") or "")
    if not target_path:
        return False
    base_lower = os.path.basename(target_path.replace("\\", "/")).lower()
    ext_lower = os.path.splitext(base_lower)[1]
    return base_lower in NON_CODE_NAMES or ext_lower in NON_CODE_EXTS


def emit(obj: dict) -> None:
    sys.stdout.write(json.dumps(obj, ensure_ascii=False) + "\n")
    sys.stdout.flush()


PLUGIN_ROOT_REAL = os.path.realpath(str(Path(__file__).resolve().parent.parent))


def resolve_all_workspaces(payload: dict) -> list[str]:
    roots: list[str] = []
    seen: set[str] = set()
    ws_list = payload.get("workspacePaths")
    if isinstance(ws_list, list):
        for item in ws_list:
            cand = str(item or "").strip()
            if cand and os.path.isdir(cand):
                real = os.path.realpath(cand)
                if real not in seen:
                    seen.add(real)
                    roots.append(real)
    if roots:
        return roots
    cwd = str(payload.get("cwd") or "").strip()
    if cwd and os.path.isdir(cwd):
        rc = os.path.realpath(cwd)
        if rc != PLUGIN_ROOT_REAL:
            return [rc]
    oc = os.path.realpath(os.getcwd())
    if oc != PLUGIN_ROOT_REAL:
        return [oc]
    return []


def resolve_workspace(payload: dict) -> str:
    roots = resolve_all_workspaces(payload)
    return roots[0] if roots else ""


def _resolve_base_cwd(payload: dict, roots: list[str]) -> str:
    cwd = str(payload.get("cwd") or "").strip()
    if cwd and os.path.isdir(cwd):
        rc = os.path.realpath(cwd)
        if rc != PLUGIN_ROOT_REAL:
            return rc
    return roots[0] if roots else os.path.realpath(os.getcwd())


def _match_workspace_root(hint_path: str, roots: list[str], base_cwd: str) -> str:
    if not roots or not hint_path:
        return ""
    try:
        expanded = os.path.expanduser(hint_path)
        abs_hint = expanded if os.path.isabs(expanded) else os.path.join(base_cwd, expanded)
        hint_p = Path(os.path.realpath(abs_hint))
    except Exception:
        return ""
    best = ""
    for r in roots:
        if hint_p.is_relative_to(Path(r)) and len(r) > len(best):
            best = r
    return best





def classify_session(payload: dict) -> str:
    """Distinguish main orchestrator conversation from subagent or swarm conversations."""
    transcript_path = payload.get("transcriptPath") or ""
    last_input = str(payload.get("lastUserInput") or "")
    event = str(payload.get("hookEventName") or "")

    if "<SYSTEM_MESSAGE>" in last_input and "sender=" in last_input:
        return "subagent"

    if transcript_path and os.path.isfile(transcript_path):
        try:
            lines = []
            with open(transcript_path, "r", encoding="utf-8", errors="replace") as fh:
                for _ in range(6):
                    line = fh.readline()
                    if not line:
                        break
                    if line.strip():
                        lines.append(line)
            joined = "\n".join(lines)
            if '"tool":"swarm"' in joined or '"tool": "swarm"' in joined or "<swarm_worker>" in joined:
                return "swarm"

            has_user_input = False
            has_sender_msg = False
            for line in lines:
                try:
                    row = json.loads(line)
                except Exception:
                    continue
                if row.get("type") == "USER_INPUT" or row.get("source") == "USER_EXPLICIT":
                    has_user_input = True
                if (
                    row.get("type") == "SYSTEM_MESSAGE" or row.get("source") in ("SYSTEM", "SYSTEM_SDK")
                ) and "sender=" in str(row.get("content", "")):
                    has_sender_msg = True

            if has_user_input:
                return "orchestrator"
            if has_sender_msg:
                return "subagent"
        except Exception:
            pass

    # On very first PreInvocation before transcript has a USER_INPUT line:
    # subagent sessions have empty lastUserInput, while main user conversations have user text.
    if event == "PreInvocation" and not last_input.strip():
        return "subagent"

    return "orchestrator"


def detect_mode_command(text: str) -> tuple[str | None, str | None]:
    if not text:
        return None, None

    m = re.search(r"/lumitome-(low|normal|medium|high|ultra)\b", text, re.IGNORECASE)
    if m:
        return "mode", m.group(1).lower()

    if re.search(r"/lumitome-off\b", text, re.IGNORECASE):
        return "enabled", "off"
    if re.search(r"/lumitome-on\b", text, re.IGNORECASE):
        return "enabled", "on"

    m_flow = re.search(r"/lumitome-(serial|paralel|parallel)\b", text, re.IGNORECASE)
    if m_flow:
        return "flow", "paralel" if "paral" in m_flow.group(1).lower() else "serial"

    m_nat = re.search(
        r"\b(?:pakai|mode|switch|ganti|set|aktifkan)\s+lumitome\s+(low|normal|medium|high|ultra)\b",
        text,
        re.IGNORECASE,
    )
    if m_nat:
        return "mode", m_nat.group(1).lower()

    return None, None


def build_protocol_message(state: dict, parent_model_name: str) -> str:
    _ensure_ctl()
    mode_key = state["mode"]
    flow = state["flow"]
    cfg = MODES[mode_key]
    m_think = resolve_role_model(mode_key, "lumi-thinking", parent_model_name)
    m_search = resolve_role_model(mode_key, "lumi-search", parent_model_name)
    m_build = resolve_role_model(mode_key, "lumi-builder", parent_model_name)
    m_review = resolve_role_model(mode_key, "lumi-reviewer", parent_model_name)
    m_critic = resolve_role_model(mode_key, "agikit-design-critic", parent_model_name)
    axes = cfg.get("reviewer_axes") or {}
    if axes.get("spec") and axes.get("standards") and axes["spec"] != axes["standards"]:
        reviewer_line = (
            f"- Audit/verifikasi -> TypeName=`lumi-reviewer`, "
            f"Role=`[Reviewer-Spec] ...` Model=`{axes['spec']}` || "
            f"Role=`[Reviewer-Standards] ...` Model=`{axes['standards']}`\n"
        )
    else:
        reviewer_line = f"- Audit/verifikasi -> TypeName=`lumi-reviewer`, Model=`{m_review}`, Role=`[Reviewer] ...`\n"
    flow_note = "paralel maks 3 bila independen" if flow == "paralel" else "serial"
    return (
        f"[Mode Lumitome ON — {cfg['label']} | {flow}] "
        "Kamu adalah Orchestrator Lumitome: JANGAN edit/tulis file proyek atau jalankan build/test langsung. "
        "Delegasikan seluruh pekerjaan teknis via `invoke_subagent` dengan `Model` berikut:\n"
        f"- Perencanaan/spec/re-plan -> TypeName=`lumi-thinking`, Model=`{m_think}`, Role=`[Thinking] ...`\n"
        f"- Cari/peta kode -> TypeName=`lumi-search`, Model=`{m_search}`, Role=`[Search] ...`\n"
        f"- Implementasi/edit/test -> TypeName=`lumi-builder`, Model=`{m_build}`, Role=`[Builder] ...`\n"
        f"{reviewer_line}"
        f"- Audit desain UI/3D -> TypeName=`agikit-design-critic`, Model=`{m_critic}`, Role=`[Design Critic] ...`\n"
        f"Alur: thinking -> search -> builder -> reviewer ({flow_note}). {cfg['rigor']} "
        "Fallback Antigravity lama (jika enum eksplisit tidak tersedia): Helium->flash_lite, Neon->flash, Carbon->pro. "
        "Prompt delegasi wajib mandiri (tugas + file + acceptance + tag mode). "
        "Worker mentok wajib lapor `BLOCKED` ke kamu (satu pintu tanya ke user; maks 3 iterasi gagal -> anti-spin)."
    )


def build_user_badge(state: dict, parent_model_name: str) -> str:
    _ensure_ctl()
    mode_key = state["mode"]
    cfg = MODES[mode_key]
    m_think = resolve_role_model(mode_key, "lumi-thinking", parent_model_name)
    m_search = resolve_role_model(mode_key, "lumi-search", parent_model_name)
    m_build = resolve_role_model(mode_key, "lumi-builder", parent_model_name)
    m_review = resolve_role_model(mode_key, "lumi-reviewer", parent_model_name)
    m_critic = resolve_role_model(mode_key, "agikit-design-critic", parent_model_name)
    axes = cfg.get("reviewer_axes") or {}
    if axes.get("spec") and axes.get("standards") and axes["spec"] != axes["standards"]:
        review_badge = f"{axes['spec']} [Spec] || {axes['standards']} [Standards]"
    else:
        review_badge = m_review
    return (
        f"> **{cfg['label']} aktif** (`{state['flow']}`) — "
        f"Thinking: `{m_think}` · Search: `{m_search}` · Builder: `{m_build}` · "
        f"Reviewer: `{review_badge}` · Design Critic: `{m_critic}`"
    )


def handle_session_start(payload: dict, state: dict, session: str) -> dict:
    _ensure_ctl()
    if not state.get("enabled", True) or session != "orchestrator":
        return {}
    home_path = Path(os.path.expanduser("~")).resolve()
    home = os.path.realpath(str(home_path))
    excluded = {home, "/"}
    if (
        len(home_path.parents) >= 3
        and home_path.parent.name == "profiles"
        and home_path.parents[1].name == ".antigravity-accounts"
    ):
        excluded.add(os.path.realpath(str(home_path.parents[2])))
    roots = [r for r in resolve_all_workspaces(payload) if r and r not in excluded]
    if not roots:
        return {}
    try:
        from l3_map import generate_structural_map
        plugin_data = get_state_path().parent
        if len(roots) == 1:
            l3_text = generate_structural_map(roots[0], plugin_data, max_lines=100, max_bytes=2400)
        else:
            sel = roots[:3]
            per_root_bytes = max(500, 2200 // len(sel))
            maps = [
                generate_structural_map(r, plugin_data, max_lines=60, max_bytes=per_root_bytes, write_cache=False)
                for r in sel
            ]
            l3_text = "\n".join(m.rstrip() for m in maps if m)
        return {
            "injectSteps": [
                {
                    "systemMessage": {
                        "systemMessage": f"[Lumitome L3 Map]\n{l3_text}",
                    }
                }
            ]
        }
    except Exception:
        return {}


def handle_pre_invocation(payload: dict, state: dict, session: str) -> dict:
    _ensure_ctl()
    if session != "orchestrator":
        return {}

    last_input = str(payload.get("lastUserInput") or "")
    conv_id = str(payload.get("conversationId") or "default")
    parent_model = str(payload.get("modelName") or "")

    kind, val = detect_mode_command(last_input)
    explicit_switch = kind is not None
    state_mutated = False
    if kind == "mode" and val in MODES:
        if state.get("mode") != val or not state.get("enabled", True):
            state_mutated = True
        state["mode"] = val
        state["enabled"] = True
    elif kind == "enabled":
        new_en = val == "on"
        if bool(state.get("enabled", True)) != new_en:
            state_mutated = True
        state["enabled"] = new_en
    elif kind == "flow" and val in ("serial", "paralel"):
        if state.get("flow") != val:
            state_mutated = True
        state["flow"] = val

    conv_injected = state.get("conv_injected")
    if not isinstance(conv_injected, dict):
        conv_injected = {}
        state["conv_injected"] = conv_injected

    if not state["enabled"]:
        if not explicit_switch:
            return {}
        if not state_mutated and conv_injected.get(conv_id) == "off":
            return {}
        conv_injected[conv_id] = "off"
        save_state(state)
        return {
            "injectSteps": [
                {
                    "systemMessage": {
                        "systemMessage": (
                            "[Lumitome OFF] Mode subagent Lumitome dimatikan. "
                            "Kamu boleh bekerja langsung tanpa delegasi 4 peran."
                        ),
                        "metadata": {
                            "user_markdown": "> **Lumitome Mode:** `OFF` (kerja langsung tanpa delegasi 4 peran)"
                        },
                    }
                }
            ]
        }

    sig = f"{state['mode']}:{state['flow']}:{parent_model}"
    already = conv_injected.get(conv_id)
    if not state_mutated and already == sig:
        return {}

    conv_injected[conv_id] = sig
    save_state(state)

    step_msg: dict = {"systemMessage": build_protocol_message(state, parent_model)}
    if explicit_switch:
        step_msg["metadata"] = {"user_markdown": build_user_badge(state, parent_model)}
    return {"injectSteps": [{"systemMessage": step_msg}]}


def is_readonly_shell_command(cmd: str) -> bool:
    s = (cmd or "").strip()
    if not s:
        return True
    if any(c in s for c in ("\n", "\r")):
        return False
    if re.search(r"\$\(|\`|<\(|>\(", s):
        return False
    if re.search(r"\b(sed|perl)\s+-[a-zA-Z]*i", s) or re.search(r"\btee\b", s):
        return False
    stripped = re.sub(r"[0-9]*>&[0-9]+", "", s)
    stripped = re.sub(r"[0-9]*>>?\s*/dev/null\b", "", stripped)
    if ">" in stripped:
        return False

    segments = re.split(r"(?:&&|\|\||;|\|)", stripped)
    for seg in segments:
        seg = seg.strip()
        if not seg:
            continue
        while re.match(r"^[A-Za-z_][A-Za-z0-9_]*=\S*\s+", seg):
            seg = re.sub(r"^[A-Za-z_][A-Za-z0-9_]*=\S*\s+", "", seg, count=1)
        try:
            tokens = shlex.split(seg, posix=(os.name != "nt"))
        except Exception:
            tokens = seg.split()
        if not tokens:
            continue

        for idx_tok in range(len(tokens)):
            t = tokens[idx_tok]
            if (t.startswith('"') and t.endswith('"')) or (t.startswith("'") and t.endswith("'")):
                tokens[idx_tok] = t[1:-1]
            elif t.startswith('"') or t.startswith("'"):
                tokens[idx_tok] = t.strip('"\'')

        verb_raw = tokens[0].replace("\\", "/")
        verb = os.path.basename(verb_raw).lower()
        verb_base = verb[:-4] if verb.endswith(".exe") else verb

        if verb_base in ("python", "python3", "py"):
            arg_idx = 1
            if len(tokens) > 2 and tokens[1] == "-B":
                arg_idx = 2
            if len(tokens) > arg_idx and not tokens[arg_idx].startswith("-"):
                script_base = os.path.basename(tokens[arg_idx].replace("\\", "/")).lower()
                if script_base == "lumi_ctl.py":
                    sub = tokens[arg_idx + 1].lower() if len(tokens) > arg_idx + 1 else ""
                    if not sub or sub in (
                        "status",
                        "low",
                        "normal",
                        "medium",
                        "high",
                        "ultra",
                        "on",
                        "off",
                        "serial",
                        "paralel",
                        "parallel",
                        "review-packet",
                        "digest",
                    ):
                        continue
            return False

        if verb_base == "git":
            forbidden_git = False
            i = 1
            while i < len(tokens):
                tok = tokens[i]
                if tok == "-c" and tok != "-C":
                    forbidden_git = True
                    break
                if tok.startswith("-c") and not tok.startswith("-C"):
                    forbidden_git = True
                    break
                if tok.startswith("--config-env") or tok.startswith("--output") or tok.startswith("--exec-path"):
                    forbidden_git = True
                    break
                i += 1
            if forbidden_git:
                return False

            idx = 1
            while idx < len(tokens) and tokens[idx].startswith("-"):
                idx += 2 if tokens[idx] in ("-C", "-c", "--git-dir", "--work-tree") else 1
            if idx >= len(tokens) or tokens[idx].lower() not in READONLY_GIT_SUBS:
                return False
            continue

        if verb_base == "find":
            forbidden_find = ("-delete", "-exec", "-execdir", "-ok", "-okdir", "-fprint", "-fprint0", "-fprintf", "-fls")
            if any(f in tokens for f in forbidden_find):
                return False

        if verb_base == "awk":
            if re.search(r"\bsystem\s*\(|\bgetline\b", seg, re.IGNORECASE):
                return False

        if verb_base not in READONLY_CMD_VERBS:
            return False
    return True


def _is_artifact_path(target_path: str, artifact_dir: str) -> bool:
    if not target_path:
        return False
    try:
        real_target = Path(os.path.realpath(os.path.expanduser(target_path)))
    except Exception:
        return False
    allowed_roots = [Path(os.path.realpath(Path.home() / ".gemini" / "antigravity" / "brain"))]
    try:
        for anc in Path(__file__).resolve().parents:
            if anc.name == ".gemini":
                allowed_roots.append(Path(os.path.realpath(anc / "antigravity" / "brain")))
                break
    except OSError as exc:
        sys.stderr.write(f"[Lumitome Artifact Path Check] {exc}\n")
    if artifact_dir:
        try:
            allowed_roots.append(Path(os.path.realpath(os.path.expanduser(artifact_dir))))
        except (OSError, ValueError, TypeError) as exc:
            sys.stderr.write(f"[Lumitome Artifact Path Check] {exc}\n")
    return any(real_target.is_relative_to(root) for root in allowed_roots)


def _split_shell_segments(cmd: str) -> list[str]:
    """Single-pass O(N) shell segment splitter respecting quotes, escapes, and comments."""
    if not cmd:
        return []
    if not any(ch in cmd for ch in ("'", '"', "\\", "&", "|", ";", "#", "\n", "\r")):
        stripped = cmd.strip()
        return [stripped] if stripped else []

    segments: list[str] = []
    buf: list[str] = []
    in_single = False
    in_double = False
    i = 0
    n = len(cmd)

    while i < n:
        ch = cmd[i]
        if in_single:
            buf.append(ch)
            if ch == "'":
                in_single = False
            i += 1
            continue

        if in_double:
            buf.append(ch)
            if ch == "\\" and i + 1 < n:
                buf.append(cmd[i + 1])
                i += 2
                continue
            if ch == '"':
                in_double = False
            i += 1
            continue

        if ch == "\\" and i + 1 < n:
            buf.append(ch)
            buf.append(cmd[i + 1])
            i += 2
            continue
        if ch == "'":
            in_single = True
            buf.append(ch)
            i += 1
            continue
        if ch == '"':
            in_double = True
            buf.append(ch)
            i += 1
            continue

        if ch == "#":
            at_seg_start = not buf or all(c in (" ", "\t") for c in buf)
            prev_ws = i > 0 and cmd[i - 1] in (" ", "\t")
            if at_seg_start or prev_ws:
                while i < n and cmd[i] not in ("\n", "\r"):
                    i += 1
                continue

        if ch in ("\n", "\r", ";"):
            seg = "".join(buf).strip()
            if seg:
                segments.append(seg)
            buf.clear()
            i += 1
            continue

        if ch == "|":
            seg = "".join(buf).strip()
            if seg:
                segments.append(seg)
            buf.clear()
            i += 2 if (i + 1 < n and cmd[i + 1] == "|") else 1
            continue

        if ch == "&":
            if i + 1 < n and cmd[i + 1] == "&":
                seg = "".join(buf).strip()
                if seg:
                    segments.append(seg)
                buf.clear()
                i += 2
                continue
            if i > 0 and cmd[i - 1] in (">", "<"):
                buf.append(ch)
                i += 1
                continue
            if i + 1 < n and cmd[i + 1] == ">":
                buf.append("&>")
                i += 2
                continue
            seg = "".join(buf).strip()
            if seg:
                segments.append(seg)
            buf.clear()
            i += 1
            continue

        buf.append(ch)
        i += 1

    tail = "".join(buf).strip()
    if tail:
        segments.append(tail)
    return segments


def _tokenize_segment(seg: str) -> list[str]:
    """Tokenize a shell segment with fast-path split and shlex fallback."""
    if not seg:
        return []
    if "'" not in seg and '"' not in seg and "\\" not in seg:
        return seg.split()
    used_fallback = False
    try:
        tokens = shlex.split(seg, posix=(os.name != "nt"))
    except ValueError:
        tokens = seg.split()
        used_fallback = True
    if used_fallback or os.name == "nt":
        cleaned: list[str] = []
        for tok in tokens:
            if len(tok) >= 2 and ((tok[0] == '"' and tok[-1] == '"') or (tok[0] == "'" and tok[-1] == "'")):
                tok = tok[1:-1]
            elif tok.startswith('"') or tok.startswith("'"):
                tok = tok.strip('"\'')
            if tok:
                cleaned.append(tok)
        return cleaned
    return tokens


def _norm_verb(tok: str) -> str:
    """Normalize an executable path/name to its lowercase base verb without Windows extensions."""
    base = os.path.basename(tok.replace("\\", "/")).lower()
    for ext in (".exe", ".cmd", ".bat"):
        if base.endswith(ext):
            return base[: -len(ext)]
    return base


def _skip_flags(arr: list[str], start: int, arg_flags: set[str]) -> int:
    """Advance index past leading flags (and their arguments when in arg_flags)."""
    idx = start
    while idx < len(arr):
        t = arr[idx]
        if t == "--":
            return idx + 1
        if t.startswith("-"):
            if "=" not in t and t in arg_flags:
                idx += 2
            else:
                idx += 1
            continue
        break
    return idx


def _first_positional(tokens: list[str], start: int, arg_flags: set[str]) -> tuple[int, Optional[str]]:
    """Return (index, lowercased_token) of the first positional non-flag token starting at `start`."""
    idx = start
    while idx < len(tokens):
        tok = tokens[idx]
        if tok == "--":
            return idx, None
        if tok.startswith("-"):
            if "=" not in tok and tok in arg_flags:
                idx += 2
            else:
                idx += 1
            continue
        return idx, tok.lower()
    return len(tokens), None


def _has_detach_flag(rest: list[str]) -> bool:
    """Return True if detached flag (-d / --detach / short bundle with d) appears before `--`."""
    for t in rest:
        if t == "--":
            return False
        if t == "--detach" or t.lower() == "--detach=true" or _DETACH_SHORT_FLAG_RE.match(t):
            return True
    return False


def _unwrap_segment_tokens(tokens: list[str]) -> tuple[list[str], bool]:
    """Strip grouping chars, env vars, OS/runner wrappers, and positive timeout guards."""
    toks = list(tokens)
    stripped_group = False

    while toks:
        if toks[0] in ("(", "{"):
            toks = toks[1:]
            stripped_group = True
            continue
        if toks[0].startswith(("(", "{")):
            rem = toks[0].lstrip("({")
            stripped_group = True
            if rem:
                toks[0] = rem
            else:
                toks = toks[1:]
            continue

        if toks[-1] in (")", "}"):
            toks = toks[:-1]
            continue
        if stripped_group and toks[-1].endswith((")", "}")):
            rem_end = toks[-1].rstrip(")}")
            if rem_end:
                toks[-1] = rem_end
            else:
                toks = toks[:-1]
            stripped_group = False
            continue

        if _ENV_ASSIGN_TOKEN_RE.match(toks[0]):
            toks = toks[1:]
            continue

        verb = _norm_verb(toks[0])

        if verb in ("timeout", "gtimeout"):
            idx = _skip_flags(toks, 1, {"-k", "--kill-after", "-s", "--signal"})
            if idx < len(toks) and _TIMEOUT_DUR_RE.match(toks[idx]):
                dur_tok = toks[idx]
                num_str = dur_tok[:-1] if dur_tok[-1].lower() in ("s", "m", "h", "d") else dur_tok
                try:
                    dur_val = float(num_str)
                except ValueError:
                    dur_val = 0.0
                if dur_val > 0.0 and idx + 1 < len(toks):
                    return ([], True)
                toks = toks[idx + 1 :]
                continue
            break

        if verb == "env":
            idx = _skip_flags(toks, 1, {"-u", "--unset", "-C", "--chdir", "-S", "--split-string"})
            toks = toks[idx:]
            continue
        if verb in ("nohup", "setsid"):
            toks = toks[1:]
            continue
        if verb == "exec":
            idx = _skip_flags(toks, 1, {"-a"})
            toks = toks[idx:]
            continue
        if verb == "command":
            if any(t in ("-v", "-V") for t in toks[1:3]):
                return ([], False)
            idx = _skip_flags(toks, 1, set())
            toks = toks[idx:]
            continue
        if verb == "nice":
            idx = _skip_flags(toks, 1, {"-n", "--adjustment"})
            toks = toks[idx:]
            continue
        if verb == "ionice":
            idx = _skip_flags(toks, 1, {"-c", "--class", "-n", "--classdata", "-p", "--pid", "-P", "--pgid", "-u", "--uid"})
            toks = toks[idx:]
            continue
        if verb == "stdbuf":
            idx = _skip_flags(toks, 1, {"-i", "--input", "-o", "--output", "-e", "--error"})
            toks = toks[idx:]
            continue
        if verb == "sudo":
            idx = _skip_flags(toks, 1, {"-u", "--user", "-g", "--group", "-C", "-D", "--chdir", "-h", "--host", "-p", "--prompt", "-r", "--role", "-t", "--type", "-U"})
            toks = toks[idx:]
            continue

        if verb in ("npx", "pnpx", "bunx"):
            idx = _skip_flags(toks, 1, {"-p", "--package", "-c", "--call", "--shell"})
            toks = toks[idx:]
            continue

        if verb == "npm" and len(toks) >= 2:
            sub_idx = _skip_flags(toks, 1, {"--prefix", "-C", "--workspace", "-w", "--userconfig", "--cache", "--registry", "--loglevel"})
            if sub_idx < len(toks) and toks[sub_idx].lower() == "exec":
                idx = _skip_flags(toks, sub_idx + 1, {"-p", "--package", "-w", "--workspace"})
                toks = toks[idx:]
                continue
        if verb in ("pnpm", "yarn") and len(toks) >= 2:
            sub_idx = _skip_flags(toks, 1, {"--filter", "-F", "--cwd", "-C", "--prefix", "--config", "--registry"})
            if sub_idx < len(toks) and toks[sub_idx].lower() in ("exec", "dlx"):
                idx = _skip_flags(toks, sub_idx + 1, {"--package", "-p"})
                toks = toks[idx:]
                continue
        if verb == "bun" and len(toks) >= 2:
            sub_idx = _skip_flags(toks, 1, {"--cwd", "--config", "-c", "--env-file"})
            if sub_idx < len(toks) and toks[sub_idx].lower() == "x":
                idx = _skip_flags(toks, sub_idx + 1, {"--package", "-p"})
                toks = toks[idx:]
                continue

        if verb in ("uv", "poetry", "pipenv") and len(toks) >= 2:
            sub_idx = _skip_flags(toks, 1, {"--directory", "--project", "--python", "-p"})
            if sub_idx < len(toks) and toks[sub_idx].lower() == "run":
                idx = _skip_flags(
                    toks,
                    sub_idx + 1,
                    {"--with", "--with-editable", "--with-requirements", "--extra", "--python", "-p", "--directory", "--project", "--env-file"},
                )
                toks = toks[idx:]
                continue

        if verb in ("python", "python3", "py"):
            idx = 1
            while idx < len(toks):
                t = toks[idx]
                if t == "-m" and idx + 1 < len(toks):
                    mod_name = toks[idx + 1].lower()
                    if mod_name == "pytest":
                        return (["pytest", *toks[idx + 2 :]], False)
                    if mod_name in ("ptw", "pytest_watch"):
                        return (["ptw", *toks[idx + 2 :]], False)
                    break
                if t.startswith("-"):
                    if "=" not in t and t in ("-W", "-X", "-Q"):
                        idx += 2
                    else:
                        idx += 1
                    continue
                break

        break

    return (toks, False)


def detect_unbounded_daemon_command(cmd: str, _depth: int = 0) -> Optional[str]:
    """Detect unbounded watcher/tail/dev-server commands that hang LogProgress (#208954)."""
    if not cmd or _depth >= 3:
        return None

    for seg in _split_shell_segments(cmd):
        tokens = _tokenize_segment(seg)
        if not tokens:
            continue
        tokens, has_timeout = _unwrap_segment_tokens(tokens)
        if has_timeout or not tokens:
            continue

        verb = _norm_verb(tokens[0])

        if verb in ("sh", "bash", "zsh", "dash", "ksh"):
            for idx in range(1, len(tokens)):
                tok = tokens[idx]
                if tok in ("--help", "--version"):
                    break
                if tok == "--":
                    break
                if tok == "-c" or (tok.startswith("-") and not tok.startswith("--") and "c" in tok[1:]):
                    if idx + 1 < len(tokens):
                        res = detect_unbounded_daemon_command(tokens[idx + 1], _depth + 1)
                        if res:
                            return res
                    break
            continue

        if any(tok in ("--help", "--version", "--once", "--run") for tok in tokens):
            continue

        if verb == "tail":
            idx = 1
            while idx < len(tokens):
                tok = tokens[idx]
                if tok == "--":
                    break
                if _TAIL_SHORT_FOLLOW_RE.match(tok) or _TAIL_LONG_FOLLOW_RE.match(tok):
                    return "Perintah `tail` dengan mode follow (`-f`/`-F`/`--follow`) berjalan tanpa batas."
                if tok in ("-n", "--lines", "-c", "--bytes", "-s", "--sleep-interval", "--pid", "--max-unchanged-stats"):
                    idx += 2
                    continue
                idx += 1
            continue

        if verb in ("nodemon", "watchexec", "ptw", "pytest-watch"):
            return f"File watcher `{verb}` berjalan terus-menerus tanpa batas waktu."

        if verb == "npm":
            sub_idx, sub = _first_positional(tokens, 1, {"--prefix", "-C", "--workspace", "-w", "--userconfig", "--cache", "--registry", "--loglevel"})
            if sub in ("run", "run-script"):
                _, script_name = _first_positional(tokens, sub_idx + 1, {"--workspace", "-w"})
                if script_name == "dev":
                    return "Perintah `npm run dev` menjalankan dev server tanpa batas waktu."
            continue

        if verb in ("pnpm", "yarn", "bun"):
            arg_flags = {"--filter", "-F", "--cwd", "-C", "--prefix", "--config", "--registry", "--env-file"}
            sub_idx, sub = _first_positional(tokens, 1, arg_flags)
            if verb == "yarn" and sub == "workspace" and sub_idx + 1 < len(tokens):
                sub_idx, sub = _first_positional(tokens, sub_idx + 2, arg_flags)
            if sub == "dev":
                return f"Perintah `{verb} dev` menjalankan dev server tanpa batas waktu."
            if sub in ("run", "run-script"):
                _, script_name = _first_positional(tokens, sub_idx + 1, arg_flags)
                if script_name == "dev":
                    return f"Perintah `{verb} run dev` menjalankan dev server tanpa batas waktu."
            continue

        if verb == "vite":
            if any(tok in ("-h", "-v", "-V") for tok in tokens[1:]):
                continue
            _, sub = _first_positional(tokens, 1, {"--port", "-p", "--host", "--mode", "-m", "--config", "-c", "--base", "--logLevel", "-l", "--outDir"})
            if sub in ("build", "optimize"):
                continue
            return "Perintah `vite` menjalankan dev/preview server tanpa batas waktu."

        if verb in ("next", "nuxt", "astro", "remix"):
            if any(tok in ("-h", "-v", "-V") for tok in tokens[1:]):
                continue
            _, sub = _first_positional(tokens, 1, {"--port", "-p", "--hostname", "-H", "--config", "-c", "--root"})
            if sub == "dev":
                return f"Perintah `{verb} dev` menjalankan dev server tanpa batas waktu."
            continue

        if verb == "cargo":
            idx = 1
            cargo_args = {"-Z", "-C", "--manifest-path", "--target-dir", "--color", "--config", "-j", "--jobs"}
            sub = None
            while idx < len(tokens):
                tok = tokens[idx]
                if tok == "--":
                    break
                if tok.startswith("+"):
                    idx += 1
                    continue
                if tok.startswith("-"):
                    if "=" not in tok and tok in cargo_args:
                        idx += 2
                    else:
                        idx += 1
                    continue
                sub = tok.lower()
                break
            if sub == "watch":
                return "Perintah `cargo watch` berjalan terus-menerus tanpa batas waktu."
            continue

        if verb == "pytest":
            for tok in tokens[1:]:
                if tok == "--":
                    break
                if _WATCH_FLAG_ON_RE.match(tok) or tok.lower() == "--looponfail" or (_PYTEST_SHORT_LOOP_RE.match(tok) and "f" in tok[1:]):
                    return "Perintah `pytest` dengan mode watch/looponfail berjalan tanpa batas waktu."
            continue

        if verb == "vitest":
            if any(_WATCH_FLAG_OFF_RE.match(tok) for tok in tokens[1:]):
                continue
            _, sub = _first_positional(tokens, 1, {"--config", "-c", "--root", "-r", "--dir", "--mode", "--environment", "--reporter", "--pool"})
            if sub == "watch" or any(_WATCH_FLAG_ON_RE.match(tok) for tok in tokens[1:]):
                return "Perintah `vitest` dengan mode watch berjalan tanpa batas waktu."
            continue

        if verb == "jest":
            for tok in tokens[1:]:
                if tok == "--":
                    break
                if _WATCH_FLAG_OFF_RE.match(tok):
                    continue
                if _WATCH_FLAG_ON_RE.match(tok) or _WATCH_ALL_FLAG_ON_RE.match(tok):
                    return "Perintah `jest` dengan mode `--watch`/`--watchAll` berjalan tanpa batas waktu."
            continue

        if verb in ("docker", "podman"):
            docker_global_args = {"-H", "--host", "-c", "--context", "--config", "-l", "--log-level", "--tlscacert", "--tlscert", "--tlskey"}
            compose_args = {"-f", "--file", "-p", "--project-name", "--profile", "--env-file", "--project-directory", "--ansi", "--progress"}
            sub_idx, sub = _first_positional(tokens, 1, docker_global_args)
            if sub == "compose":
                c_idx, c_sub = _first_positional(tokens, sub_idx + 1, compose_args)
                if c_sub == "up" and not _has_detach_flag(tokens[c_idx + 1 :]):
                    return f"Perintah `{verb} compose up` tanpa `-d`/`--detach` berjalan foreground tanpa batas waktu."
            continue

        if verb in ("docker-compose", "podman-compose"):
            compose_args = {"-f", "--file", "-p", "--project-name", "--profile", "--env-file", "--project-directory", "-H", "--host", "-c", "--context", "--ansi"}
            c_idx, c_sub = _first_positional(tokens, 1, compose_args)
            if c_sub == "up" and not _has_detach_flag(tokens[c_idx + 1 :]):
                return f"Perintah `{verb} up` tanpa `-d`/`--detach` berjalan foreground tanpa batas waktu."
            continue

    return None


def handle_pre_tool_use(
    payload: dict, state: Optional[dict] = None, session: Optional[str] = None
) -> dict:
    tool_call = payload.get("toolCall") or {}
    tool_name = str(tool_call.get("name") or "")
    args = tool_call.get("args") or {}
    if not isinstance(args, dict):
        args = {}

    # Layer A: Global Safety & Daemon Guard (applies to ALL sessions)
    if tool_name == "run_command":
        cmd = str(args.get("CommandLine") or "")
        for pat in SAFETY_CMD_PATTERNS:
            if pat.search(cmd):
                return {
                    "decision": "deny",
                    "reason": (
                        "[Lumitome Safety Guard] Perintah berbahaya/terlarang diblokir "
                        "(sudo lokal, rm -rf root/home, atau akses kredensial)."
                    ),
                }
        is_daemon_val = args.get("IsDaemon")
        is_daemon = (is_daemon_val is True) or (
            isinstance(is_daemon_val, str) and is_daemon_val.strip().lower() == "true"
        )
        if is_daemon:
            return {
                "decision": "deny",
                "reason": (
                    "[Lumitome Daemon Guard] Mode `IsDaemon=True` diblokir untuk mencegah "
                    "hang LogProgress (#208954). Jalankan perintah non-daemon dengan batas durasi eksplisit, "
                    "mis. `timeout <durasi> <cmd>`."
                ),
            }
        daemon_reason = detect_unbounded_daemon_command(cmd)
        if daemon_reason:
            return {
                "decision": "deny",
                "reason": (
                    f"[Lumitome Daemon Guard] {daemon_reason} (cegah hang LogProgress #208954). "
                    "Gunakan batas durasi eksplisit seperti `timeout <durasi> <cmd>` atau mode one-shot."
                ),
            }
    elif tool_name in ("edit_file", "write_file"):
        target_path = str(args.get("Path") or "")
        norm_path = os.path.normpath(target_path).replace("\\", "/") if target_path else ""
        if re.search(r"(^|/)\.git/(hooks(/|$)|config$)", norm_path, re.IGNORECASE):
            return {
                "decision": "deny",
                "reason": "[Lumitome TCB Guard] Modifikasi .git/hooks atau .git/config diblokir.",
            }

    _ensure_ctl()
    if state is None:
        state = load_state()
    if not state.get("enabled", True):
        return {"decision": "allow"}
    if session is None:
        session = classify_session(payload)
    if session in ("subagent", "swarm"):
        return {"decision": "allow"}

    # Layer B: Orchestrator Delegation Enforcement
    mode_key = state.get("mode", "normal")
    label = MODES.get(mode_key, MODES["normal"])["label"]
    parent_model = str(payload.get("modelName") or "")

    if tool_name == "invoke_subagent":
        type_name = str(args.get("TypeName") or "")
        if type_name in LUMITOME_ROLES:
            axis = ""
            if type_name == "lumi-reviewer":
                axis = infer_reviewer_axis(str(args.get("Role") or ""), str(args.get("Prompt") or ""))
            target_model = resolve_role_model(mode_key, type_name, parent_model, axis=axis)
            if args.get("Model") != target_model:
                return {"decision": "allow", "overwrite": {"Model": target_model}}
        return {"decision": "allow"}

    if tool_name in ("edit_file", "write_file"):
        target_path = str(args.get("Path") or "")
        artifact_dir = str(payload.get("artifactDirectoryPath") or "")
        if _is_artifact_path(target_path, artifact_dir):
            return {"decision": "allow"}
        return {
            "decision": "deny",
            "reason": (
                f"[{label}] Orchestrator dilarang mengubah file proyek langsung. "
                "Delegasikan ke subagent 'lumi-builder' melalui invoke_subagent."
            ),
        }

    if tool_name == "run_command":
        cmd = str(args.get("CommandLine") or "")
        if is_readonly_shell_command(cmd):
            return {"decision": "allow"}
        return {
            "decision": "deny",
            "reason": (
                f"[{label}] Orchestrator dilarang menjalankan build/test/mutasi shell langsung. "
                "Delegasikan ke 'lumi-builder' (atau 'lumi-search' untuk pencarian) via invoke_subagent."
            ),
        }

    return {"decision": "allow"}


_STRIP_QUOTED_ENV_PREFIX_RE = re.compile(
    r'^(?:[A-Za-z_][A-Za-z0-9_]*=(?:"(?:\\.|[^"])*"|\'[^\']*\'|\\.|[^\s"\'\\])*\s+)+'
)


def _split_verification_clauses(cmd: str) -> Optional[list[tuple[str, str]]]:
    """Single-pass O(N) quote-aware clause splitter returning [(prev_op, seg), ...]."""
    if not cmd:
        return []
    clauses: list[tuple[str, str]] = []
    buf: list[str] = []
    in_single = False
    in_double = False
    prev_op = ""
    i = 0
    n = len(cmd)

    while i < n:
        ch = cmd[i]
        if in_single:
            buf.append(ch)
            if ch == "'":
                in_single = False
            i += 1
            continue

        if in_double:
            if ch == "\\" and i + 1 < n and cmd[i + 1] in ('"', "\\"):
                buf.append(ch)
                buf.append(cmd[i + 1])
                i += 2
                continue
            buf.append(ch)
            if ch == '"':
                in_double = False
            i += 1
            continue

        if ch == "\\" and i + 1 < n and cmd[i + 1] in ('"', "'", "\\", " ", "\t", ";", "&", "|"):
            buf.append(ch)
            buf.append(cmd[i + 1])
            i += 2
            continue
        if ch == "'":
            in_single = True
            buf.append(ch)
            i += 1
            continue
        if ch == '"':
            in_double = True
            buf.append(ch)
            i += 1
            continue

        if ch in ("\n", "\r", "|"):
            return None

        if ch == "&":
            if i + 1 < n and cmd[i + 1] == "&":
                seg = "".join(buf).strip()
                if not seg:
                    return None
                clauses.append((prev_op, seg))
                buf.clear()
                prev_op = "&&"
                i += 2
                continue
            if i > 0 and cmd[i - 1] in (">", "<"):
                buf.append(ch)
                i += 1
                continue
            if i + 1 < n and cmd[i + 1] == ">":
                buf.append("&>")
                i += 2
                continue
            return None

        if ch == ";":
            seg = "".join(buf).strip()
            if seg:
                clauses.append((prev_op, seg))
            buf.clear()
            prev_op = ";"
            i += 1
            continue

        buf.append(ch)
        i += 1

    if in_single or in_double:
        return None
    tail = "".join(buf).strip()
    if prev_op == "&&" and not tail:
        return None
    if tail:
        clauses.append((prev_op, tail))
    return clauses


def _tokenize_verification_segment(seg: str) -> Optional[list[str]]:
    """Single-pass O(N) cross-OS quote-aware tokenizer preserving unquoted Windows backslashes."""
    if not seg:
        return []
    tokens: list[str] = []
    buf: list[str] = []
    has_token = False
    in_single = False
    in_double = False
    i = 0
    n = len(seg)

    while i < n:
        ch = seg[i]
        if in_single:
            if ch == "'":
                in_single = False
            else:
                buf.append(ch)
            i += 1
            continue

        if in_double:
            if ch == "\\" and i + 1 < n and seg[i + 1] in ('"', "\\"):
                buf.append(seg[i + 1])
                i += 2
                continue
            if ch == '"':
                in_double = False
            else:
                buf.append(ch)
            i += 1
            continue

        if ch in (" ", "\t"):
            if has_token:
                tokens.append("".join(buf))
                buf.clear()
                has_token = False
            i += 1
            continue
        if ch == "'":
            in_single = True
            has_token = True
            i += 1
            continue
        if ch == '"':
            in_double = True
            has_token = True
            i += 1
            continue
        if ch == "\\" and i + 1 < n and seg[i + 1] in (" ", "\t", '"', "'"):
            buf.append(seg[i + 1])
            has_token = True
            i += 2
            continue

        buf.append(ch)
        has_token = True
        i += 1

    if in_single or in_double:
        return None
    if has_token:
        tokens.append("".join(buf))
    return tokens


def _classify_single_segment(seg: str) -> Optional[str]:
    tokens = _tokenize_verification_segment(seg)
    if not tokens:
        return None
    if "--help" in tokens or "--version" in tokens:
        return None

    while tokens and _ENV_ASSIGN_TOKEN_RE.match(tokens[0]):
        tokens.pop(0)
    if not tokens:
        return None

    verb = _norm_verb(tokens[0])

    # 1. Python runners
    if re.fullmatch(r"python(?:\d+(?:\.\d+)?)?|py", verb):
        idx = 1
        while idx < len(tokens):
            t = tokens[idx]
            if t == "-c" or (t.startswith("-") and not t.startswith("--") and not t.startswith(("-W", "-X")) and "c" in t[1:]):
                return None
            if t == "-m":
                if idx + 1 >= len(tokens):
                    return None
                mod = tokens[idx + 1].lower()
                if mod in ("pytest", "unittest", "mypy", "ruff"):
                    return "test"
                if mod == "py_compile":
                    return "syntax"
                return None
            if t in ("-W", "-X"):
                if idx + 1 >= len(tokens):
                    return None
                idx += 2
                continue
            if t.startswith(("-W", "-X")) and len(t) > 2:
                idx += 1
                continue
            if re.fullmatch(r"-[BuEsSOIvq]+", t):
                idx += 1
                continue
            if t.startswith("-"):
                return None
            break

        if idx >= len(tokens):
            return None
        script_tok = tokens[idx]
        rest_toks = tokens[idx + 1 :]
        base = os.path.basename(script_tok.replace("\\", "/")).lower()
        if base in ("lumi_ctl.py", "skill_router.py") and "--self-test" in rest_toks:
            return "test"
        if base == "install.py" and ("--verify" in rest_toks or "--verify-only" in rest_toks):
            return "test"
        if re.fullmatch(r"test\w*\.py", base):
            return "test"
        return None

    # 2. Direct test/lint binaries
    if verb in ("pytest", "vitest", "jest", "mocha", "mypy", "ruff", "eslint", "tsc", "phpunit", "rspec"):
        return "test"

    # 3. Node built-in test/syntax & .mjs fallthrough
    if verb == "node":
        for t in tokens[1:]:
            if t in ("-e", "--eval", "-p", "--print") or (not t.startswith("--") and t.startswith(("-e", "-p"))):
                return None
        if "--test" in tokens[1:]:
            return "test"
        if "--check" in tokens[1:]:
            return "syntax"

    # 4. Retained domain regexes
    clean_seg = _STRIP_QUOTED_ENV_PREFIX_RE.sub("", seg).strip()
    if any(p.search(clean_seg) for p in TEST_CMD_PATTERNS):
        return "test"
    if any(p.search(clean_seg) for p in SYNTAX_CMD_PATTERNS):
        return "syntax"
    return None


def classify_verification_command(cmd: str) -> str | None:
    s = (cmd or "").strip()
    if not s:
        return None
    if re.search(r"(?:\|\||;)\s*(?:true\b|:(?:\s|$|;|\||&))", s, re.IGNORECASE):
        return None
    if is_readonly_shell_command(s):
        if not re.search(r"\b(?:lumi_ctl|skill_router)\.py\s+--self-test\b", s):
            return None

    clauses = _split_verification_clauses(s)
    if not clauses:
        return None

    has_test = False
    has_syntax = False

    for prev_op, seg in clauses:
        tier = _classify_single_segment(seg)
        if prev_op == ";" and (has_test or has_syntax):
            if tier is None or (has_test and tier != "test"):
                return None

        toks = _tokenize_verification_segment(seg)
        if toks and toks[0].lower() == "cd":
            continue

        if tier == "test":
            has_test = True
        elif tier == "syntax":
            has_syntax = True

    if has_test:
        return "test"
    if has_syntax:
        return "syntax"
    return None


def is_test_command(cmd: str) -> bool:
    return classify_verification_command(cmd) == "test"


def handle_post_tool_use(payload: dict) -> dict:
    """Track ATTESTED / FAILED / STALE runtime witness across all sessions and workspace roots."""
    tool_call = payload.get("toolCall") or {}
    tool_name = str(tool_call.get("name") or "")
    args = tool_call.get("args") or {}
    if not isinstance(args, dict):
        args = {}

    roots = resolve_all_workspaces(payload)
    if not roots:
        return {}
    base_cwd = _resolve_base_cwd(payload, roots)
    now_iso = datetime.datetime.now(datetime.timezone.utc).isoformat()

    if tool_name == "run_command":
        cmd = str(args.get("CommandLine") or "")
        overall_tier = classify_verification_command(cmd)
        if not overall_tier:
            return {}
        clauses = _split_verification_clauses(cmd) or []
        cur_cwd = base_cwd
        cwd_changed = False
        updates: list[tuple[str, str]] = []
        for _, seg in clauses:
            toks = _tokenize_verification_segment(seg)
            if toks and len(toks) == 2 and toks[0].lower() == "cd":
                target = os.path.expanduser(toks[1])
                cur_cwd = os.path.realpath(target if os.path.isabs(target) else os.path.join(cur_cwd, target))
                cwd_changed = True
                continue
            seg_tier = _classify_single_segment(seg)
            if seg_tier in ("test", "syntax"):
                if cwd_changed:
                    seg_ws = _match_workspace_root(cur_cwd, roots, base_cwd)
                else:
                    seg_ws = _match_workspace_root(base_cwd, roots, base_cwd) or (roots[0] if roots else "")
                if seg_ws:
                    updates.append((seg_ws, seg_tier))

        err = str(payload.get("error") or "")
        merged: dict[str, str] = {}
        for seg_ws, seg_tier in updates:
            if merged.get(seg_ws) != "test":
                merged[seg_ws] = seg_tier

        _ensure_ctl()
        for seg_ws, seg_tier in merged.items():
            existing = load_witness(seg_ws)
            if seg_tier == "syntax" and not err and existing and existing.get("status") == "FAILED":
                continue
            new_status = "FAILED" if err else "ATTESTED"
            save_witness(
                seg_ws,
                {
                    "status": new_status,
                    "tier": seg_tier,
                    "command": cmd[:200],
                    "error": err[:200],
                    "workspace": seg_ws,
                    "updatedAt": now_iso,
                },
            )
    elif tool_name in ("edit_file", "write_file"):
        if payload.get("error"):
            return {}
        target_path = str(args.get("Path") or "")
        artifact_dir = str(payload.get("artifactDirectoryPath") or "")
        if _is_artifact_path(target_path, artifact_dir):
            return {}

        if _is_non_code_tool_call(tool_call):
            return {}

        ws = _match_workspace_root(target_path, roots, base_cwd)
        if not ws:
            return {}

        _ensure_ctl()
        witness = load_witness(ws)
        current_status = witness.get("status") if witness else None
        if current_status == "FAILED":
            return {}

        stale_status = "STALE"
        stale_reason = f"File diubah setelah test terakhir: {os.path.basename(target_path)}"
        if not witness:
            witness = {"workspace": ws}
        witness["status"] = stale_status
        witness["staleReason"] = stale_reason
        witness["updatedAt"] = now_iso
        save_witness(ws, witness)

    return {}


MAX_GATE_RETRIES = 3
VERDICT_RE = re.compile(r"(?:^|\n|content=)\s*(?:\*\*|`)?VERDICT(?:\*\*|`)?:\s*(PASS|FAIL)\b(?!\s*\|)", re.IGNORECASE)
_BLOCKED_EMPTY_RE = re.compile(r"^(?:-+\s*)?(?:tidak\s+ada|none|n/?a|nihil|kosong|-)\.?$", re.IGNORECASE)


def _has_real_blocked(content: str) -> bool:
    lines = content.splitlines()
    for idx, line in enumerate(lines):
        m = re.match(r"^\s*BLOCKED:\s*(.*)$", line)
        if not m:
            continue
        rest = m.group(1).strip()
        if rest:
            if not _BLOCKED_EMPTY_RE.match(rest):
                return True
        else:
            for nxt in lines[idx + 1:]:
                nxt_s = nxt.strip()
                if not nxt_s:
                    continue
                if not _BLOCKED_EMPTY_RE.match(nxt_s):
                    return True
                break
    return False


def _parse_iso_utc(ts: str) -> Optional[datetime.datetime]:
    if not ts or not isinstance(ts, str):
        return None
    try:
        s = ts.strip()
        if s.endswith(("Z", "z")):
            s = s[:-1] + "+00:00"
        dt = datetime.datetime.fromisoformat(s)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=datetime.timezone.utc)
        return dt.astimezone(datetime.timezone.utc)
    except Exception:
        return None


def _read_last_turn_rows(
    transcript_path: str, initial_chunk: int = 65536, max_scan_bytes: int = 16777216
) -> tuple[list[dict], Optional[dict]]:
    """Read only the last turn from transcript.jsonl using reverse tail-chunk binary scanning."""
    rev_rows: list[dict] = []
    user_row: Optional[dict] = None
    with open(transcript_path, "rb") as fh:
        size = fh.seek(0, os.SEEK_END)
        if size <= 0:
            return ([], None)
        pos = size
        chunk_size = initial_chunk
        total_read = 0
        carry = b""
        found_user = False

        while pos > 0 and total_read < max_scan_bytes and not found_user:
            read_len = min(chunk_size, pos, max_scan_bytes - total_read)
            pos -= read_len
            total_read += read_len
            fh.seek(pos, os.SEEK_SET)
            data = fh.read(read_len)
            buf = data + carry
            parts = buf.split(b"\n")
            if pos > 0:
                carry = parts[0]
                complete_parts = parts[1:]
            else:
                carry = b""
                complete_parts = parts

            for raw_line in reversed(complete_parts):
                stripped = raw_line.strip()
                if not stripped:
                    continue
                try:
                    row = json.loads(stripped.decode("utf-8", errors="replace"))
                except Exception:
                    continue
                if not isinstance(row, dict):
                    continue
                if row.get("type") == "USER_INPUT" or row.get("source") == "USER_EXPLICIT":
                    user_row = row
                    found_user = True
                    break
                rev_rows.append(row)

            chunk_size = min(chunk_size * 2, 1048576)

        if not found_user and carry.strip():
            try:
                row = json.loads(carry.strip().decode("utf-8", errors="replace"))
                if isinstance(row, dict):
                    if row.get("type") == "USER_INPUT" or row.get("source") == "USER_EXPLICIT":
                        user_row = row
                    else:
                        rev_rows.append(row)
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                sys.stderr.write(f"[Lumitome Stop Tail] {exc}\n")

    rev_rows.reverse()
    return (rev_rows, user_row)


_SUBAGENT_ID_RE = re.compile(r'"conversationId"\s*:\s*"([0-9a-fA-F-]{8,})"')
_CHECKPOINT_PAIR_RE_1 = re.compile(
    r'"typeName"\s*:\s*"([^"]+)"[^}]*?"conversationId"\s*:\s*"([0-9a-fA-F-]{8,})"'
)
_CHECKPOINT_PAIR_RE_2 = re.compile(
    r'"conversationId"\s*:\s*"([0-9a-fA-F-]{8,})"[^}]*?"typeName"\s*:\s*"([^"]+)"'
)


def _update_subagent_map_from_row(
    row: dict,
    expected_results: collections.deque,
    conv_id_to_type: dict[str, str],
    send_recipients: Optional[set[str]] = None,
) -> None:
    tcs = row.get("tool_calls")
    if isinstance(tcs, list) and tcs:
        expected_results.clear()
        for tc in tcs:
            if not isinstance(tc, dict):
                continue
            tc_name = tc.get("name")
            tc_args = tc.get("args") or {}
            if not isinstance(tc_args, dict):
                tc_args = {}
            if tc_name == "invoke_subagent":
                tname = str(tc_args.get("TypeName") or "").strip('"')
                expected_results.append(tname or None)
            else:
                expected_results.append(None)
                if tc_name == "send_message" and send_recipients is not None:
                    recip = str(tc_args.get("Recipient") or "").strip('"')
                    if recip:
                        send_recipients.add(recip)
    elif row.get("tool") == "invoke_subagent":
        row_args = row.get("args") or {}
        tname = str((row_args if isinstance(row_args, dict) else {}).get("TypeName") or "").strip('"')
        res_obj = row.get("result")
        cid_direct = str(
            (res_obj.get("conversationId") if isinstance(res_obj, dict) else None)
            or row.get("conversationId")
            or ""
        ).strip('"')
        res_str = str(res_obj or row.get("content") or "")
        if not cid_direct and "Created the following subagent:" in res_str:
            m = _SUBAGENT_ID_RE.search(res_str)
            if m:
                cid_direct = m.group(1)
        if cid_direct and tname:
            conv_id_to_type[cid_direct] = tname
        elif tname:
            expected_results.append(tname)
    elif row.get("tool") == "send_message" and send_recipients is not None:
        row_args = row.get("args") or {}
        recip = str((row_args if isinstance(row_args, dict) else {}).get("Recipient") or "").strip('"')
        if recip:
            send_recipients.add(recip)

    if row.get("type") in ("GENERIC", "TOOL_RESULT") and expected_results:
        slot_tname = expected_results.popleft()
        r_content = str(row.get("content") or "")
        if slot_tname and "Created the following subagent:" in r_content:
            m = _SUBAGENT_ID_RE.search(r_content)
            if m:
                conv_id_to_type[m.group(1)] = slot_tname


def _resolve_prior_subagent_types(transcript_path: str, target_ids: set[str]) -> dict[str, str]:
    if not target_ids or not transcript_path or not os.path.isfile(transcript_path):
        return {}
    resolved: dict[str, str] = {}
    expected_results: collections.deque[Optional[str]] = collections.deque()
    try:
        with open(transcript_path, "r", encoding="utf-8", errors="replace") as fh:
            for line in fh:
                s = line.strip()
                if not s:
                    continue
                try:
                    row = json.loads(s)
                except json.JSONDecodeError:
                    continue
                if not isinstance(row, dict):
                    continue
                _update_subagent_map_from_row(row, expected_results, resolved)
                r_content = str(row.get("content") or "")
                if '"typeName"' in r_content and '"conversationId"' in r_content:
                    for m in _CHECKPOINT_PAIR_RE_1.finditer(r_content):
                        if m.group(2) in target_ids:
                            resolved.setdefault(m.group(2), m.group(1).strip('"'))
                    for m in _CHECKPOINT_PAIR_RE_2.finditer(r_content):
                        if m.group(1) in target_ids:
                            resolved.setdefault(m.group(1), m.group(2).strip('"'))
    except OSError as exc:
        sys.stderr.write(f"[Lumitome Stop Prior Subagent Scan] {exc}\n")
    return {k: v for k, v in resolved.items() if k in target_ids}


def _classify_subagent_call(
    call_name: str, call_args: dict, conv_id_to_type: dict[str, str]
) -> tuple[bool, bool]:
    if call_name == "invoke_subagent":
        tname = str(call_args.get("TypeName") or "").strip('"')
    elif call_name == "send_message":
        recip = str(call_args.get("Recipient") or "").strip('"')
        tname = conv_id_to_type.get(recip, "")
    else:
        return (False, False)
    return (tname == "lumi-builder", tname == "lumi-reviewer")


def handle_stop(payload: dict, state: dict, session: str) -> dict:
    if not state.get("enabled", True) or session != "orchestrator":
        return {"decision": "allow"}
    if not payload.get("fullyIdle"):
        return {"decision": "allow"}
    if payload.get("terminationReason") != "NO_TOOL_CALL":
        return {"decision": "allow"}

    transcript_path = payload.get("transcriptPath") or ""
    if not transcript_path or not os.path.isfile(transcript_path):
        return {"decision": "allow"}

    _ensure_ctl()
    try:
        turn_rows, user_row = _read_last_turn_rows(transcript_path)
        if not turn_rows and user_row is None:
            return {"decision": "allow"}

        expected_results: collections.deque[Optional[str]] = collections.deque()
        conv_id_to_type: dict[str, str] = {}
        send_recipients: set[str] = set()
        for row in turn_rows:
            _update_subagent_map_from_row(row, expected_results, conv_id_to_type, send_recipients)

        unknown_ids = send_recipients - set(conv_id_to_type.keys())
        if unknown_ids:
            conv_id_to_type.update(_resolve_prior_subagent_types(transcript_path, unknown_ids))

        gate_retries = 0
        last_gate_msg_idx = -1
        has_subagent_after_gate = False

        for i, row in enumerate(turn_rows):
            r_type = row.get("type")
            r_content = str(row.get("content") or "")
            if r_type == "SYSTEM_MESSAGE" and any(k in r_content for k in ("[Lumitome Witness Gate]", "[Lumitome Done-Gate", "[Lumitome Verdict Gate")):
                gate_retries += 1
                last_gate_msg_idx = i
                has_subagent_after_gate = False
            elif last_gate_msg_idx != -1:
                r_tool = row.get("tool")
                if r_tool == "invoke_subagent":
                    has_subagent_after_gate = True
                elif r_tool == "send_message":
                    r_args = row.get("args") or {}
                    if isinstance(r_args, dict) and str(r_args.get("Recipient") or "").strip('"'):
                        has_subagent_after_gate = True
                elif isinstance(row.get("tool_calls"), list):
                    for tc in row["tool_calls"]:
                        if not isinstance(tc, dict):
                            continue
                        if tc.get("name") == "invoke_subagent":
                            has_subagent_after_gate = True
                            break
                        if tc.get("name") == "send_message":
                            tc_args = tc.get("args") or {}
                            if isinstance(tc_args, dict) and str(tc_args.get("Recipient") or "").strip('"'):
                                has_subagent_after_gate = True
                                break

        if gate_retries >= MAX_GATE_RETRIES:
            return {"decision": "allow"}

        if payload.get("continuationActive") and not has_subagent_after_gate and last_gate_msg_idx != -1:
            return {"decision": "allow"}

        last_builder_idx = -1
        last_reviewer_idx = -1
        has_blocked = False

        for i, row in enumerate(turn_rows):
            is_builder = False
            is_reviewer = False

            tool = str(row.get("tool") or "")
            if tool in ("invoke_subagent", "send_message"):
                row_args = row.get("args") or {}
                b_flag, r_flag = _classify_subagent_call(
                    tool, row_args if isinstance(row_args, dict) else {}, conv_id_to_type
                )
                is_builder = is_builder or b_flag
                is_reviewer = is_reviewer or r_flag

            tcs = row.get("tool_calls")
            if isinstance(tcs, list):
                for tc in tcs:
                    if not isinstance(tc, dict):
                        continue
                    tc_name = str(tc.get("name") or "")
                    tc_args = tc.get("args") or {}
                    b_flag, r_flag = _classify_subagent_call(
                        tc_name, tc_args if isinstance(tc_args, dict) else {}, conv_id_to_type
                    )
                    is_builder = is_builder or b_flag
                    is_reviewer = is_reviewer or r_flag

            if is_builder:
                last_builder_idx = i
            if is_reviewer:
                last_reviewer_idx = i

            if last_builder_idx != -1 and i > last_builder_idx:
                if (
                    row.get("type") == "SYSTEM_MESSAGE"
                    and row.get("source") != "SYSTEM_SDK"
                    and _has_real_blocked(str(row.get("content") or ""))
                ):
                    has_blocked = True

        if last_builder_idx != -1 and not has_blocked:
            roots = resolve_all_workspaces(payload)
            turn_start_dt = (
                _parse_iso_utc(
                    str(user_row.get("created_at") or user_row.get("createdAt") or user_row.get("timestamp") or "")
                )
                if user_row
                else None
            )
            for r in roots:
                witness = load_witness(r)
                if witness and witness.get("status") in ("STALE", "FAILED"):
                    if len(roots) > 1 and turn_start_dt is not None:
                        w_dt = _parse_iso_utc(str(witness.get("updatedAt") or ""))
                        if w_dt is not None and w_dt < turn_start_dt:
                            continue
                    ws_label = os.path.basename(r) or r
                    return {
                        "decision": "continue",
                        "reason": (
                            f"[Lumitome Witness Gate] [workspace: {ws_label}] Status verifikasi terakhir adalah `{witness['status']}` "
                            f"({witness.get('staleReason') or witness.get('error') or witness.get('command', '')}). "
                            "Minta 'lumi-builder' menjalankan ulang test/verifikasi sebelum review & selesai."
                        ),
                    }
            if last_reviewer_idx < last_builder_idx:
                mode_key = state.get("mode", "normal")
                label = MODES.get(mode_key, MODES["normal"])["label"]
                return {
                    "decision": "continue",
                    "reason": (
                        f"[Lumitome Done-Gate ({label})] Perubahan dari 'lumi-builder' belum diaudit oleh 'lumi-reviewer'. "
                        f"Panggil 'lumi-reviewer' sesuai aturan mode {label} sebelum menyelesaikan tugas."
                    ),
                }

            # Verdict Gate (Fail-Closed for 1-axis & 2-axis parallel)
            fail_detected = False
            pass_msg_count = 0
            for row in turn_rows[last_builder_idx + 1:]:
                if row.get("type") == "SYSTEM_MESSAGE" and row.get("source") != "SYSTEM_SDK":
                    c_text = str(row.get("content") or "")
                    matches = [m_val.upper() for m_val in VERDICT_RE.findall(c_text)]
                    if "FAIL" in matches:
                        fail_detected = True
                    elif "PASS" in matches:
                        pass_msg_count += 1

            mode_key = state.get("mode", "normal")
            label = MODES.get(mode_key, MODES["normal"])["label"]
            if fail_detected:
                return {
                    "decision": "continue",
                    "reason": (
                        f"[Lumitome Verdict Gate ({label})] Reviewer melaporkan VERDICT: FAIL. "
                        f"Perbaiki temuan melalui 'lumi-builder' (wajib sertakan regression test untuk mencegah bug berulang), "
                        f"jalankan ulang verifikasi, lalu audit ulang via 'lumi-reviewer' "
                        f"(iterasi {gate_retries + 1}/{MAX_GATE_RETRIES})."
                    ),
                }
            if pass_msg_count == 0:
                return {
                    "decision": "continue",
                    "reason": (
                        f"[Lumitome Verdict Gate ({label})] Reviewer belum memberikan verdict eksplisit "
                        f"(VERDICT: PASS atau VERDICT: FAIL). Minta 'lumi-reviewer' menyelesaikan audit dan "
                        f"menulis VERDICT: PASS atau VERDICT: FAIL (iterasi {gate_retries + 1}/{MAX_GATE_RETRIES})."
                    ),
                }
            if mode_key in ("high", "ultra") and pass_msg_count < 2:
                return {
                    "decision": "continue",
                    "reason": (
                        f"[Lumitome Verdict Gate ({label})] Mode {label} mewajibkan 2 reviewer paralel "
                        f"([Standards] & [Spec]) yang keduanya memberikan VERDICT: PASS "
                        f"(baru ditemukan {pass_msg_count}/2; iterasi {gate_retries + 1}/{MAX_GATE_RETRIES})."
                    ),
                }
    except Exception as exc:
        sys.stderr.write(f"[Lumitome Stop Hook Error] {exc}\n")

    return {"decision": "allow"}


def main() -> int:
    raw = sys.stdin.read()
    try:
        payload = json.loads(raw) if raw.strip() else {}
    except Exception:
        emit({})
        return 0
    if not isinstance(payload, dict):
        emit({})
        return 0

    event = str(
        payload.get("hookEventName")
        or payload.get("hook_event_name")
        or payload.get("event")
        or ""
    )

    # Zero-I/O fast-paths (before loading lumi_ctl)
    if event == "PreInvocation":
        inv_num = _parse_invocation_num(payload.get("invocationNum", 0))
        last_input = str(payload.get("lastUserInput") or "")
        if inv_num > 0 and (
            "lumitome" not in last_input.lower()
            or detect_mode_command(last_input) == (None, None)
        ):
            emit({})
            return 0
    elif event == "Stop":
        if not payload.get("fullyIdle") or payload.get("terminationReason") != "NO_TOOL_CALL":
            emit({"decision": "allow"})
            return 0
    elif event == "PostToolUse":
        tc = payload.get("toolCall")
        tool_name = str(tc.get("name") or "") if isinstance(tc, dict) else ""
        if tool_name in ("edit_file", "write_file") and (
            payload.get("error") or _is_non_code_tool_call(tc)
        ):
            emit({})
            return 0

    _ensure_ctl()
    if event == "PostToolUse":
        emit(handle_post_tool_use(payload))
        return 0
    if event == "PreToolUse":
        emit(handle_pre_tool_use(payload))
        return 0

    state = load_state()
    session = classify_session(payload)

    if event == "SessionStart":
        emit(handle_session_start(payload, state, session))
    elif event == "PreInvocation":
        emit(handle_pre_invocation(payload, state, session))
    elif event == "Stop":
        emit(handle_stop(payload, state, session))
    else:
        emit({})
    return 0


if __name__ == "__main__":
    sys.exit(main())
