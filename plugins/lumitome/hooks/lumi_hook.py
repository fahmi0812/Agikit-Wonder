#!/usr/bin/env python3
"""Lumitome lifecycle hook engine for Antigravity (SessionStart, PreInvocation, PreToolUse, PostToolUse, Stop)."""

import datetime
import json
import os
import re
import shlex
import sys
from pathlib import Path
from typing import Optional

SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from lumi_ctl import (
    MODES,
    get_state_path,
    load_state,
    load_witness,
    resolve_role_model,
    save_state,
    save_witness,
)  # noqa: E402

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
    re.compile(r"^(?:pytest|vitest|jest|mocha|mypy|ruff|eslint|tsc|phpunit|rspec)\b", re.IGNORECASE),
    re.compile(r"^(?:npm|pnpm|yarn|bun)\s+(?:test|run\s+(?:test|lint|validate|check|build))\b", re.IGNORECASE),
    re.compile(r"^(?:cargo|go)\s+(?:test|check|vet|clippy)\b", re.IGNORECASE),
    re.compile(r"^(?:python3?|py(?:\.exe)?|python\.exe)\s+(?:-B\s+)?(?:-m\s+(?:pytest|unittest|mypy|ruff)\b|(?:[^\s].*?)?(?:lumi_ctl\.py|skill_router\.py)\s+--self-test\b|(?:[^\s].*?)?\btest\w*\.py\b)", re.IGNORECASE),
    re.compile(r"^(?:node(?:\.exe)?)\s+--test\b", re.IGNORECASE),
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
    re.compile(r"^(?:python3?|py(?:\.exe)?|python\.exe)\s+(?:-B\s+)?(?:(?:[^\s\"';&|]+[\\/])?install\.py|\"(?:[^\s\"';&|]+[\\/])?install\.py\"|'(?:[^\s\"';&|]+[\\/])?install\.py')(?=\s)(?!.*(?:--help|--version)(?=\s|$)).*--verify(?=\s|$)", re.IGNORECASE),
]

SYNTAX_CMD_PATTERNS = [
    re.compile(r"^(?:python3?|py(?:\.exe)?|python\.exe)\s+(?:-B\s+)?-m\s+py_compile\b", re.IGNORECASE),
    re.compile(r"^(?:node(?:\.exe)?)\s+--check\b", re.IGNORECASE),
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


def emit(obj: dict) -> None:
    sys.stdout.write(json.dumps(obj, ensure_ascii=False) + "\n")
    sys.stdout.flush()


def resolve_workspace(payload: dict) -> str:
    ws_list = payload.get("workspacePaths")
    if isinstance(ws_list, list) and ws_list:
        cand = str(ws_list[0] or "").strip()
        if cand and os.path.isdir(cand):
            return os.path.realpath(cand)
    tool_call = payload.get("toolCall") or {}
    args = tool_call.get("args") or {}
    if isinstance(args, dict):
        p = str(args.get("Path") or "").strip()
        if p:
            p_abs = os.path.abspath(p)
            d = os.path.dirname(p_abs)
            if os.path.isdir(d):
                return os.path.realpath(d)
    cwd = str(payload.get("cwd") or "").strip()
    if cwd and os.path.isdir(cwd):
        return os.path.realpath(cwd)
    return os.path.realpath(os.getcwd())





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
    mode_key = state["mode"]
    flow = state["flow"]
    cfg = MODES[mode_key]
    m_think = resolve_role_model(mode_key, "lumi-thinking", parent_model_name)
    m_search = resolve_role_model(mode_key, "lumi-search", parent_model_name)
    m_build = resolve_role_model(mode_key, "lumi-builder", parent_model_name)
    m_review = resolve_role_model(mode_key, "lumi-reviewer", parent_model_name)
    flow_note = "paralel maks 3 bila independen" if flow == "paralel" else "serial"
    return (
        f"[Mode Lumitome ON — {cfg['label']} | {flow}] "
        "Kamu adalah Orchestrator Lumitome: JANGAN edit/tulis file proyek atau jalankan build/test langsung. "
        "Delegasikan seluruh pekerjaan teknis via `invoke_subagent` dengan `Model` berikut:\n"
        f"- Perencanaan/spec/re-plan -> TypeName=`lumi-thinking`, Model=`{m_think}`, Role=`[Thinking] ...`\n"
        f"- Cari/peta kode -> TypeName=`lumi-search`, Model=`{m_search}`, Role=`[Search] ...`\n"
        f"- Implementasi/edit/test -> TypeName=`lumi-builder`, Model=`{m_build}`, Role=`[Builder] ...`\n"
        f"- Audit/verifikasi -> TypeName=`lumi-reviewer`, Model=`{m_review}`, Role=`[Reviewer] ...`\n"
        f"Alur: thinking -> search -> builder -> reviewer ({flow_note}). {cfg['rigor']} "
        "Prompt delegasi wajib mandiri (tugas + file + acceptance + tag mode). "
        "Worker mentok wajib lapor `BLOCKED` ke kamu (satu pintu tanya ke user; maks 3 iterasi gagal -> anti-spin)."
    )


def build_user_badge(state: dict, parent_model_name: str) -> str:
    mode_key = state["mode"]
    cfg = MODES[mode_key]
    m_think = resolve_role_model(mode_key, "lumi-thinking", parent_model_name)
    m_search = resolve_role_model(mode_key, "lumi-search", parent_model_name)
    m_build = resolve_role_model(mode_key, "lumi-builder", parent_model_name)
    m_review = resolve_role_model(mode_key, "lumi-reviewer", parent_model_name)
    return (
        f"> **{cfg['label']} aktif** (`{state['flow']}`) — "
        f"Thinking: `{m_think}` · Search: `{m_search}` · Builder: `{m_build}` · Reviewer: `{m_review}`"
    )


def handle_session_start(payload: dict, state: dict, session: str) -> dict:
    if not state.get("enabled", True) or session != "orchestrator":
        return {}
    ws = resolve_workspace(payload)
    home = os.path.realpath(os.path.expanduser("~"))
    if not ws or ws == home or ws == "/":
        return {}
    try:
        from l3_map import generate_structural_map
        plugin_data = get_state_path().parent
        l3_text = generate_structural_map(ws, plugin_data, max_lines=100)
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
    if session != "orchestrator":
        return {}

    last_input = str(payload.get("lastUserInput") or "")
    conv_id = str(payload.get("conversationId") or "default")
    parent_model = str(payload.get("modelName") or "")

    kind, val = detect_mode_command(last_input)
    explicit_switch = False
    if kind == "mode" and val in MODES:
        state["mode"] = val
        state["enabled"] = True
        explicit_switch = True
    elif kind == "enabled":
        state["enabled"] = val == "on"
        explicit_switch = True
    elif kind == "flow" and val in ("serial", "paralel"):
        state["flow"] = val
        explicit_switch = True

    if not state["enabled"]:
        if explicit_switch:
            state["conv_injected"][conv_id] = "off"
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
        return {}

    sig = f"{state['mode']}:{state['flow']}:{parent_model}"
    already = state.get("conv_injected", {}).get(conv_id)
    if not explicit_switch and already == sig:
        return {}

    state.setdefault("conv_injected", {})[conv_id] = sig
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


def handle_pre_tool_use(payload: dict, state: dict, session: str) -> dict:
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
        if re.search(r"(^|/)\.git/(hooks(/|$)|config$)", norm_path):
            return {
                "decision": "deny",
                "reason": "[Lumitome TCB Guard] Modifikasi .git/hooks atau .git/config diblokir.",
            }

    if not state.get("enabled", True) or session in ("subagent", "swarm"):
        return {"decision": "allow"}

    # Layer B: Orchestrator Delegation Enforcement
    mode_key = state.get("mode", "normal")
    label = MODES.get(mode_key, MODES["normal"])["label"]
    parent_model = str(payload.get("modelName") or "")

    if tool_name == "invoke_subagent":
        type_name = str(args.get("TypeName") or "")
        if type_name in LUMITOME_ROLES:
            target_model = resolve_role_model(mode_key, type_name, parent_model)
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


def classify_verification_command(cmd: str) -> str | None:
    s = (cmd or "").strip()
    if not s:
        return None
    if any(c in s for c in ("\n", "\r")):
        return None
    # Reject single pipe `|` (not `||`), background `&` (not `&&` or fd redirect `2>&1`), and `||` fallbacks
    if re.search(r"(?<!\|)\|(?!\|)", s) or "||" in s:
        return None
    if re.search(r"(?<![>&])&(?![&])", s):
        return None
    if re.search(r"(?:^|\s)(?:--help|--version)(?=\s|$)", s):
        return None
    if re.search(r"(?:\|\||;)\s*(?:true\b|:(?:\s|$|;|\||&))", s, re.IGNORECASE):
        return None
    if is_readonly_shell_command(s):
        # Exception: lumi_ctl.py --self-test is readonly shell command but a valid test command
        if not re.search(r"\blumi_ctl\.py\s+--self-test\b", s):
            return None

    parts = re.split(r"(&&|;)", s)
    has_test = False
    has_syntax = False
    prev_op = ""

    for idx, part in enumerate(parts):
        if idx % 2 == 1:
            prev_op = part.strip()
            continue
        seg = part.strip()
        if not seg:
            continue
        while re.match(r"^[A-Za-z_][A-Za-z0-9_]*=\S*\s+", seg):
            seg = re.sub(r"^[A-Za-z_][A-Za-z0-9_]*=\S*\s+", "", seg, count=1)
        seg_lower = seg.lower()
        if prev_op == ";" and (has_test or has_syntax):
            # A trailing command after `;` overwrites the exit code of the verification run
            if not any(p.search(seg) for p in TEST_CMD_PATTERNS):
                if has_test or not any(p.search(seg) for p in SYNTAX_CMD_PATTERNS):
                    return None
        if seg_lower.startswith("cd ") or seg_lower == "cd":
            continue

        matched_t = any(p.search(seg) for p in TEST_CMD_PATTERNS)
        if matched_t:
            has_test = True
            continue

        matched_s = any(p.search(seg) for p in SYNTAX_CMD_PATTERNS)
        if matched_s:
            has_syntax = True

    if has_test:
        return "test"
    if has_syntax:
        return "syntax"
    return None


def is_test_command(cmd: str) -> bool:
    return classify_verification_command(cmd) == "test"


def handle_post_tool_use(payload: dict) -> dict:
    """Track ATTESTED / FAILED / STALE runtime witness across all sessions."""
    tool_call = payload.get("toolCall") or {}
    tool_name = str(tool_call.get("name") or "")
    args = tool_call.get("args") or {}
    if not isinstance(args, dict):
        args = {}

    ws = resolve_workspace(payload)
    if not ws:
        target_path = str(args.get("Path") or "")
        if target_path:
            p_abs = os.path.realpath(target_path)
            ws = os.path.dirname(p_abs)
    if not ws:
        return {}

    now_iso = datetime.datetime.now(datetime.timezone.utc).isoformat()
    if tool_name == "run_command":
        cmd = str(args.get("CommandLine") or "")
        v_tier = classify_verification_command(cmd)
        if v_tier:
            err = str(payload.get("error") or "")
            existing = load_witness(ws)
            if v_tier == "syntax" and not err and existing and existing.get("status") == "FAILED":
                return {}
            new_status = "FAILED" if err else "ATTESTED"
            save_witness(
                ws,
                {
                    "status": new_status,
                    "tier": v_tier,
                    "command": cmd[:200],
                    "error": err[:200],
                    "workspace": ws,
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
        
        base_lower = os.path.basename(target_path).lower()
        ext_lower = os.path.splitext(base_lower)[1]
        if base_lower in NON_CODE_NAMES or ext_lower in NON_CODE_EXTS:
            return {}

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

    try:
        with open(transcript_path, "r", encoding="utf-8", errors="replace") as fh:
            lines = fh.readlines()

        if not lines:
            return {"decision": "allow"}

        last_user_idx = -1
        for idx in range(len(lines) - 1, -1, -1):
            try:
                row = json.loads(lines[idx])
                if row.get("type") == "USER_INPUT" or row.get("source") == "USER_EXPLICIT":
                    last_user_idx = idx
                    break
            except Exception:
                continue

        scan_lines = lines[last_user_idx + 1 :] if last_user_idx >= 0 else lines
        turn_rows = []
        gate_retries = 0
        last_gate_msg_idx = -1
        has_subagent_after_gate = False

        for i, line in enumerate(scan_lines):
            try:
                row = json.loads(line)
            except Exception:
                continue
            turn_rows.append(row)
            
            # Check gate retries
            r_type = row.get("type")
            r_content = str(row.get("content") or "")
            if r_type == "SYSTEM_MESSAGE" and any(k in r_content for k in ("[Lumitome Witness Gate]", "[Lumitome Done-Gate", "[Lumitome Verdict Gate")):
                gate_retries += 1
                last_gate_msg_idx = len(turn_rows) - 1
                has_subagent_after_gate = False
            elif last_gate_msg_idx != -1:
                # check if invoke_subagent
                if row.get("tool") == "invoke_subagent" or (
                    isinstance(row.get("tool_calls"), list)
                    and any(isinstance(tc, dict) and tc.get("name") == "invoke_subagent" for tc in row["tool_calls"])
                ):
                    has_subagent_after_gate = True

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
            
            tool = row.get("tool")
            if tool == "invoke_subagent":
                tname = str((row.get("args") or {}).get("TypeName") or "").strip('"')
                if tname == "lumi-builder":
                    is_builder = True
                elif tname == "lumi-reviewer":
                    is_reviewer = True

            tcs = row.get("tool_calls")
            if isinstance(tcs, list):
                for tc in tcs:
                    if tc.get("name") == "invoke_subagent":
                        tname = str((tc.get("args") or {}).get("TypeName") or "").strip('"')
                        if tname == "lumi-builder":
                            is_builder = True
                        elif tname == "lumi-reviewer":
                            is_reviewer = True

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
            ws = resolve_workspace(payload)
            witness = load_witness(ws)
            if witness and witness.get("status") in ("STALE", "FAILED"):
                return {
                    "decision": "continue",
                    "reason": (
                        f"[Lumitome Witness Gate] Status verifikasi terakhir adalah `{witness['status']}` "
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

    event = str(payload.get("hookEventName") or "")
    if event == "PreInvocation":
        inv_num = _parse_invocation_num(payload.get("invocationNum", 0))
        last_input = str(payload.get("lastUserInput") or "")
        if inv_num > 0 and detect_mode_command(last_input) == (None, None):
            emit({})
            return 0

    state = load_state()
    session = classify_session(payload)

    if event == "SessionStart":
        emit(handle_session_start(payload, state, session))
    elif event == "PreInvocation":
        emit(handle_pre_invocation(payload, state, session))
    elif event == "PreToolUse":
        emit(handle_pre_tool_use(payload, state, session))
    elif event == "PostToolUse":
        emit(handle_post_tool_use(payload))
    elif event == "Stop":
        emit(handle_stop(payload, state, session))
    else:
        emit({})
    return 0


if __name__ == "__main__":
    sys.exit(main())
