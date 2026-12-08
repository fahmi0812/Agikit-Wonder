#!/usr/bin/env python3
"""Lumitome lifecycle hook engine for Antigravity (SessionStart, PreInvocation, PreToolUse, PostToolUse, Stop)."""

import datetime
import json
import os
import re
import sys
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from l3_map import generate_structural_map, workspace_hash  # noqa: E402
from lumi_ctl import MODES, get_state_path, load_state, resolve_role_model, save_state  # noqa: E402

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
    re.compile(r"\b(pytest|vitest|jest|mocha|unittest|mypy|ruff|eslint|tsc)\b", re.IGNORECASE),
    re.compile(r"\b(npm|pnpm|yarn|bun)\s+(test|run\s+(test|lint|validate|check|build))\b", re.IGNORECASE),
    re.compile(r"\b(cargo|go)\s+(test|check|vet|clippy)\b", re.IGNORECASE),
    re.compile(r"lumi_ctl\.py\s+--self-test\b"),
]

SAFETY_CMD_PATTERNS = [
    re.compile(r"\bgit\s+push\b.*(--force|-f|--delete)\b", re.IGNORECASE),
    re.compile(r"\bgit\s+push\b.*\b(main|master)\b", re.IGNORECASE),
    re.compile(r"(^|[;&|]\s*)sudo\s+", re.IGNORECASE),
    re.compile(r"\brm\s+-[a-zA-Z]*r[a-zA-Z]*f[a-zA-Z]*\s+(/|~|\$HOME)(\s|$)"),
    re.compile(r"\brm\s+-[a-zA-Z]*f[a-zA-Z]*r[a-zA-Z]*\s+(/|~|\$HOME)(\s|$)"),
    re.compile(r"(\.ssh/id_|\.gnupg|\.aws/credentials|\.lumitome/credentials\.json)"),
]


def emit(obj: dict) -> None:
    sys.stdout.write(json.dumps(obj, ensure_ascii=False) + "\n")
    sys.stdout.flush()


def resolve_workspace(payload: dict) -> str:
    ws_list = payload.get("workspacePaths")
    if isinstance(ws_list, list) and ws_list:
        cand = str(ws_list[0] or "").strip()
        if cand and os.path.isdir(cand):
            return os.path.realpath(cand)
    cwd = str(payload.get("cwd") or "").strip()
    if cwd and os.path.isdir(cwd):
        return os.path.realpath(cwd)
    return ""


def get_witness_path(workspace: str) -> Path:
    plugin_data = get_state_path().parent
    return plugin_data / "witness" / f"{workspace_hash(workspace)}.json"


def load_witness(workspace: str) -> dict | None:
    if not workspace:
        return None
    p = get_witness_path(workspace)
    if not p.is_file():
        return None
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else None
    except Exception:
        return None


def save_witness(workspace: str, data: dict) -> None:
    if not workspace:
        return
    p = get_witness_path(workspace)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, p)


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
    if "lumi_ctl.py" in s or "LanguageServerService/GetAllPlugins" in s:
        return True
    if re.search(r"\b(sed|perl)\s+-[a-zA-Z]*i", s) or re.search(r"\btee\b", s):
        return False
    stripped = re.sub(r"[0-9]*>&[0-9]+", "", s)
    stripped = re.sub(r"[0-9]*>>?\s*/dev/null\b", "", stripped)
    if ">" in stripped:
        return False

    segments = re.split(r"\s*(?:&&|\|\||;|\|)\s*", stripped)
    for seg in segments:
        seg = seg.strip()
        if not seg:
            continue
        while re.match(r"^[A-Za-z_][A-Za-z0-9_]*=\S*\s+", seg):
            seg = re.sub(r"^[A-Za-z_][A-Za-z0-9_]*=\S*\s+", "", seg, count=1)
        tokens = seg.split()
        if not tokens:
            continue
        verb = os.path.basename(tokens[0]).lower()
        if verb == "git":
            idx = 1
            while idx < len(tokens) and tokens[idx].startswith("-"):
                idx += 2 if tokens[idx] in ("-C", "-c", "--git-dir", "--work-tree") else 1
            if idx >= len(tokens) or tokens[idx] not in READONLY_GIT_SUBS:
                return False
        elif verb not in READONLY_CMD_VERBS:
            return False
    return True


def handle_pre_tool_use(payload: dict, state: dict, session: str) -> dict:
    tool_call = payload.get("toolCall") or {}
    tool_name = str(tool_call.get("name") or "")
    args = tool_call.get("args") or {}
    if not isinstance(args, dict):
        args = {}

    # Layer A: Global Safety Guard (applies to ALL sessions)
    if tool_name == "run_command":
        cmd = str(args.get("CommandLine") or "")
        for pat in SAFETY_CMD_PATTERNS:
            if pat.search(cmd):
                return {
                    "decision": "deny",
                    "reason": (
                        "[Lumitome Safety Guard] Perintah berbahaya/terlarang diblokir "
                        "(push main/force, sudo lokal, rm -rf root/home, atau akses kredensial)."
                    ),
                }
    elif tool_name in ("edit_file", "write_file"):
        target_path = str(args.get("Path") or "")
        norm_path = target_path.replace("\\", "/")
        if "/.git/hooks/" in norm_path or norm_path.endswith("/.git/config"):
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
        norm_path = target_path.replace("\\", "/")
        norm_artifact = artifact_dir.replace("\\", "/")
        if (norm_artifact and norm_path.startswith(norm_artifact)) or "/.gemini/antigravity/brain/" in norm_path:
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


def is_test_command(cmd: str) -> bool:
    return any(p.search(cmd or "") for p in TEST_CMD_PATTERNS)


def handle_post_tool_use(payload: dict) -> dict:
    """Track ATTESTED / FAILED / STALE runtime witness across all sessions."""
    tool_call = payload.get("toolCall") or {}
    tool_name = str(tool_call.get("name") or "")
    args = tool_call.get("args") or {}
    if not isinstance(args, dict):
        args = {}

    ws = resolve_workspace(payload)
    if not ws:
        return {}

    now_iso = datetime.datetime.now(datetime.timezone.utc).isoformat()
    if tool_name == "run_command":
        cmd = str(args.get("CommandLine") or "")
        if is_test_command(cmd):
            err = str(payload.get("error") or "")
            save_witness(
                ws,
                {
                    "status": "FAILED" if err else "ATTESTED",
                    "command": cmd[:200],
                    "error": err[:200],
                    "workspace": ws,
                    "updatedAt": now_iso,
                },
            )
    elif tool_name in ("edit_file", "write_file"):
        target_path = str(args.get("Path") or "")
        artifact_dir = str(payload.get("artifactDirectoryPath") or "")
        norm_path = target_path.replace("\\", "/")
        norm_artifact = artifact_dir.replace("\\", "/")
        if (norm_artifact and norm_path.startswith(norm_artifact)) or "/.gemini/antigravity/brain/" in norm_path:
            return {}
        witness = load_witness(ws)
        if witness and witness.get("status") == "ATTESTED":
            witness["status"] = "STALE"
            witness["staleReason"] = f"File diubah setelah test terakhir: {os.path.basename(target_path)}"
            witness["updatedAt"] = now_iso
            save_witness(ws, witness)

    return {}


def handle_stop(payload: dict, state: dict, session: str) -> dict:
    if not state.get("enabled", True) or session != "orchestrator":
        return {"decision": "allow"}
    if not payload.get("fullyIdle"):
        return {"decision": "allow"}
    if payload.get("continuationActive"):
        return {"decision": "allow"}
    if payload.get("terminationReason") != "NO_TOOL_CALL":
        return {"decision": "allow"}

    transcript_path = payload.get("transcriptPath") or ""
    if not transcript_path or not os.path.isfile(transcript_path):
        return {"decision": "allow"}

    try:
        rows = []
        with open(transcript_path, "r", encoding="utf-8", errors="replace") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    rows.append(json.loads(line))
                except Exception:
                    continue

        last_user_idx = -1
        for i, row in enumerate(rows):
            if row.get("type") == "USER_INPUT":
                last_user_idx = i

        turn_rows = rows[last_user_idx + 1 :] if last_user_idx >= 0 else rows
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
                if row.get("type") == "SYSTEM_MESSAGE" and "BLOCKED:" in str(row.get("content", "")):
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
    except Exception:
        pass

    return {"decision": "allow"}


def main() -> int:
    raw = sys.stdin.read()
    try:
        payload = json.loads(raw) if raw.strip() else {}
    except Exception:
        emit({})
        return 0

    event = str(payload.get("hookEventName") or "")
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
