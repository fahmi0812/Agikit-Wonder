#!/usr/bin/env python3
"""Lumitome Agentic Modes controller, review-packet generator, & self-test suite."""

import json
import os
import re
import shutil
import sys
from pathlib import Path

import hashlib

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

def workspace_hash(workspace: str) -> str:
    return hashlib.sha1(os.path.realpath(workspace).encode("utf-8")).hexdigest()[:12]


def get_witness_path(workspace: str) -> Path:
    return get_state_path().parent / "witness" / f"{workspace_hash(workspace)}.json"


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


def _atomic_write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        import fcntl
    except ImportError:
        fcntl = None
    import tempfile
    import time
    fd, tmp_name = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".tmp")
    tmp_path = Path(tmp_name)
    try:
        os.chmod(tmp_name, 0o600)
    except OSError:
        pass
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            if fcntl:
                try:
                    fcntl.flock(fh, fcntl.LOCK_EX)
                except OSError:
                    pass
            json.dump(data, fh, indent=2)
            fh.write("\n")
            if fcntl:
                try:
                    fcntl.flock(fh, fcntl.LOCK_UN)
                except OSError:
                    pass
        replaced = False
        for attempt in range(20):
            try:
                os.replace(tmp_name, path)
                replaced = True
                break
            except PermissionError:
                if attempt == 19:
                    raise
                time.sleep(0.005 * (attempt + 1))
        if not replaced:
            os.replace(tmp_name, path)
    except Exception:
        try:
            if tmp_path.exists():
                tmp_path.unlink()
        except OSError:
            pass
        raise


def save_witness(workspace: str, data: dict) -> None:
    if not workspace:
        return
    p = get_witness_path(workspace)
    _atomic_write_json(p, data)

DEFAULT_PLUGIN_DATA = Path.home() / ".gemini" / "antigravity" / "plugin_data" / "lumitome"

MODES = {
    "low": {
        "label": "Lumitome Low",
        "models": {
            "lumi-thinking": "flash",
            "lumi-search": "flash_lite",
            "lumi-builder": "flash_lite",
            "lumi-reviewer": "flash",
            "agikit-design-critic": "flash",
        },
        "display_models": {
            "Thinking": "Gemini 4 Neon (effort Medium -> tier `flash`)",
            "Search": "Gemini 4 Hydrogen (effort Medium -> tier `flash_lite`)",
            "Builder": "Gemini 4 Hydrogen (effort Medium -> tier `flash_lite`)",
            "Reviewer": "Gemini 4 Neon (effort Medium -> tier `flash`)",
        },
        "rigor": (
            "Fast-path diizinkan untuk tugas kecil 1-2 file berisiko rendah (boleh langsung ke 'lumi-builder'). "
            "Spec Thinking ringkas 3-5 poin; Builder WAJIB jalankan cek/test nyata + bukti FACT; "
            "Reviewer WAJIB cek review-packet & jalankan verifikasi sendiri bila Witness UNRUN/STALE/FAILED."
        ),
        "review_axes": "1-axis-quick",
    },
    "normal": {
        "label": "Lumitome Normal",
        "models": {
            "lumi-thinking": "flash",
            "lumi-search": "flash_lite",
            "lumi-builder": "flash",
            "lumi-reviewer": "flash",
            "agikit-design-critic": "flash",
        },
        "display_models": {
            "Thinking": "Gemini 4 Neon (effort Medium -> tier `flash`)",
            "Search": "Gemini 4 Hydrogen (effort Medium -> tier `flash_lite`)",
            "Builder": "Gemini 4 Neon (effort Medium -> tier `flash`)",
            "Reviewer": "Gemini 4 Neon (effort High -> tier `flash`, rigor tinggi)",
        },
        "rigor": (
            "Fast-path hanya untuk edit trivial 1-file. Thinking buat spec + acceptance criteria jelas. "
            "Builder kelas Neon ('flash') WAJIB jalankan test/verifikasi nyata dan lampirkan bukti FACT. "
            "Reviewer WAJIB cek review-packet (Standards + Spec + git diff + Witness) & jalankan verifikasi sendiri bila Witness UNRUN/STALE/FAILED."
        ),
        "review_axes": "1-axis-full",
    },
    "medium": {
        "label": "Lumitome Medium",
        "models": {
            "lumi-thinking": "flash",
            "lumi-search": "flash_lite",
            "lumi-builder": "flash",
            "lumi-reviewer": "pro",
            "agikit-design-critic": "pro",
        },
        "display_models": {
            "Thinking": "Gemini 4 Neon (effort High -> tier `flash`, rigor tinggi)",
            "Search": "Gemini 4 Hydrogen (effort Medium -> tier `flash_lite`)",
            "Builder": "Gemini 4 Neon (effort High -> tier `flash`, rigor tinggi)",
            "Reviewer": "Gemini 4 Carbon (effort Medium -> tier `pro`)",
        },
        "rigor": (
            "Thinking susun rencana bertahap + identifikasi edge cases & dampak lintas file. "
            "Builder tulis implementasi rapi + unit/integration test terkait + bukti FACT. "
            "Reviewer kelas Carbon (`pro`) lakukan 1x audit menyeluruh terhadap spec, kualitas kode, & test."
        ),
        "review_axes": "1-axis-carbon",
    },
    "high": {
        "label": "Lumitome High",
        "models": {
            "lumi-thinking": "pro",
            "lumi-search": "flash_lite",
            "lumi-builder": "flash",
            "lumi-reviewer": "pro",
            "agikit-design-critic": "pro",
        },
        "display_models": {
            "Thinking": "Gemini 4 Carbon (effort Medium -> tier `pro`)",
            "Search": "Gemini 4 Hydrogen (effort Medium -> tier `flash_lite`)",
            "Builder": "Gemini 4 Neon (effort High -> tier `flash`, rigor tinggi)",
            "Reviewer": "Gemini 4 Carbon (effort Medium -> tier `pro`, 2 sumbu paralel)",
        },
        "rigor": (
            "Thinking kelas Carbon (`pro`) buat analisis arsitektur, kontrak I/O, & strategi test. "
            "Builder wajib Repro-Before-Edit untuk bugfix + jalankan seluruh test/lint terkait + bukti FACT. "
            "Reviewer kelas Carbon (`pro`) WAJIB 2 sumbu paralel: `[Reviewer-Spec]` (kesetiaan terhadap acceptance criteria & "
            "satu-satunya sumbu runner test independen penuh) || `[Reviewer-Standards]` (audit review-packet/diff/lint/safety/konvensi "
            "tanpa rerun test suite penuh)."
        ),
        "review_axes": "2-axis-parallel",
    },
    "ultra": {
        "label": "Lumitome Ultra",
        "models": {
            "lumi-thinking": "pro",
            "lumi-search": "flash_lite",
            "lumi-builder": "flash",
            "lumi-reviewer": "pro",
            "agikit-design-critic": "pro",
        },
        "display_models": {
            "Thinking": "Gemini 4 Carbon (effort High -> tier `pro`, deep rigor)",
            "Search": "Gemini 4 Hydrogen (effort Medium -> tier `flash_lite`, paralel <=3)",
            "Builder": "Gemini 4 Neon (effort ExtraHigh -> `inherit` jika chat utama Neon, else `flash`)",
            "Reviewer": "Gemini 4 Carbon (effort High -> tier `pro`, 2 sumbu + adversarial)",
        },
        "rigor": (
            "Thinking kelas Carbon (`pro`) lakukan deep architecture + Pre-Mortem 3 risiko/edge-cases. "
            "Search boleh paralel <=3 untuk peta dependensi lengkap. "
            "Builder wajib Repro-Before-Edit + implementasi standar produksi + full test suite & lint + FACT lengkap. "
            "Reviewer kelas Carbon (`pro`) WAJIB 2 sumbu paralel + Adversarial Audit: "
            "`[Reviewer-Spec & Adversarial]` (satu-satunya sumbu runner test independen penuh) || "
            "`[Reviewer-Standards & Security]` (audit review-packet/diff/konvensi/keamanan tanpa rerun test suite penuh)."
        ),
        "review_axes": "2-axis-adversarial",
    },
}

DEFAULT_STATE = {
    "enabled": True,
    "mode": "normal",
    "flow": "serial",
    "conv_injected": {},
}


def get_state_path() -> Path:
    base = Path(os.environ.get("PLUGIN_DATA") or str(DEFAULT_PLUGIN_DATA))
    return base / "state.json"


def load_state() -> dict:
    path = get_state_path()
    state = dict(DEFAULT_STATE)
    state["conv_injected"] = {}
    if path.exists():
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                if isinstance(raw.get("enabled"), bool):
                    state["enabled"] = raw["enabled"]
                if raw.get("mode") in MODES:
                    state["mode"] = raw["mode"]
                if raw.get("flow") in ("serial", "paralel"):
                    state["flow"] = raw["flow"]
                if isinstance(raw.get("conv_injected"), dict):
                    state["conv_injected"] = raw["conv_injected"]
        except Exception:
            pass
    return state


def save_state(state: dict) -> None:
    path = get_state_path()
    conv = state.get("conv_injected")
    if isinstance(conv, dict) and len(conv) > 50:
        keys = list(conv.keys())[-50:]
        state["conv_injected"] = {k: conv[k] for k in keys}
    _atomic_write_json(path, state)


def resolve_role_model(mode: str, role: str, parent_model_name: str = "") -> str:
    cfg = MODES.get(mode, MODES["normal"])
    if mode == "ultra" and role == "lumi-builder":
        pm = (parent_model_name or "").lower()
        if "neon" in pm or "flash" in pm:
            return "inherit"
        return "flash"
    return cfg["models"].get(role, "inherit")


def digest_text(text: str, max_bytes: int = 8192) -> str:
    encoded = text.encode("utf-8")
    if len(encoded) <= max_bytes:
        return text

    lines = text.splitlines()
    total_lines = len(lines)
    total_bytes = len(encoded)

    err_count = 0
    fail_count = 0
    warn_count = 0

    error_lines_indices = set()
    for idx, line in enumerate(lines):
        low = line.lower()
        if any(k in low for k in ("error", "exception", "traceback", "failed", "failure", "fatal", "crit")):
            err_count += 1
            if "fail" in low:
                fail_count += 1
            start_ctx = max(0, idx - 2)
            end_ctx = min(total_lines, idx + 3)
            for c_idx in range(start_ctx, end_ctx):
                error_lines_indices.add(c_idx)
        if "warn" in low:
            warn_count += 1

        if line.startswith("diff --git") or line.startswith("--- ") or line.startswith("+++ "):
            error_lines_indices.add(idx)

    sorted_indices = sorted(list(error_lines_indices))
    snippet_lines = []
    last_i = -999
    for i in sorted_indices:
        if i != last_i + 1 and snippet_lines:
            snippet_lines.append("...")
        snippet_lines.append(f"{i+1:4d} | {lines[i]}")
        last_i = i

    tail_lines = [f"{i+1:4d} | {lines[i]}" for i in range(max(0, total_lines - 15), total_lines)]

    header = (
        f"[DIGEST SUMMARY]\n"
        f"- Total lines: {total_lines}, Total bytes: {total_bytes} (exceeds limit {max_bytes} bytes)\n"
        f"- Errors: {err_count}, Fails: {fail_count}, Warnings: {warn_count}\n"
        f"--- RELEVANT EXTRACTS & TRACEBACKS (+/-2 context) ---"
    )

    body_chunks = [header] + snippet_lines + ["--- TAIL (last 15 lines) ---"] + tail_lines
    result_text = "\n".join(body_chunks)

    res_bytes = result_text.encode("utf-8")
    while len(res_bytes) > max_bytes and len(result_text) > 0:
        result_text = result_text[:-100] if len(result_text) > 100 else result_text[:-1]
        res_bytes = result_text.encode("utf-8")

    return result_text


_HYGIENE_SUPPRESSION_RE = re.compile(
    r"(?:eslint-disable|@ts-ignore|@ts-expect-error|#\s*type:\s*ignore\b|#\s*noqa\b|#\[allow\(|//\s*nolint\b|pylint:\s*disable)",
    re.IGNORECASE,
)
_HYGIENE_SWALLOW_1LINE_RE = re.compile(
    r"(?:\bexcept\s*:\s*pass\b|\bexcept\s+[^:\n]+:\s*pass\b|\bcatch\s*(?:\([^)]*\))?\s*\{\s*\})"
)
_HYGIENE_EXCEPT_HEAD_RE = re.compile(r"^\s*except(?:\s+[^:\n]+)?:\s*(?:#.*)?$")
_HYGIENE_PASS_ONLY_RE = re.compile(r"^\s*pass\b")
_HYGIENE_CATCH_HEAD_RE = re.compile(r"\bcatch\s*(?:\([^)]*\))?\s*\{\s*(?://.*|/\*.*\*/\s*)?$")
_HYGIENE_CLOSE_BRACE_RE = re.compile(r"^\s*\}\s*$")
_HYGIENE_DOC_EXTS = {".md", ".markdown", ".txt", ".rst", ".adoc"}
_HUNK_HDR_RE = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@")


def compute_net_diff_delta(git_fn) -> str:
    has_head = bool(git_fn(["rev-parse", "--verify", "HEAD"]))
    if has_head:
        numstat = git_fn(["diff", "HEAD", "--numstat"])
    else:
        staged_ns = git_fn(["diff", "--cached", "--numstat"])
        unstaged_ns = git_fn(["diff", "--numstat"])
        numstat = "\n".join(part for part in (staged_ns, unstaged_ns) if part)

    added = 0
    deleted = 0
    for line in numstat.splitlines():
        parts = line.split("\t")
        if len(parts) >= 2 and parts[0].isdigit() and parts[1].isdigit():
            added += int(parts[0])
            deleted += int(parts[1])

    net = added - deleted
    net_str = f"+{net}" if net > 0 else (f"{net}" if net < 0 else "0")
    return f"+{added} / -{deleted} (net {net_str})"


def scan_diff_hygiene(diff_text: str, max_flags: int = 20) -> str:
    if not diff_text:
        return "CLEAN"

    current_file = ""
    skip_current_file = False
    new_line_no = 0
    pending_except = ""
    pending_catch = ""
    findings: list[str] = []

    for line in diff_text.splitlines():
        if line.startswith("diff --git ") or line.startswith("--- "):
            pending_except = ""
            pending_catch = ""
            continue
        if line.startswith("+++ "):
            pending_except = ""
            pending_catch = ""
            if line == "+++ /dev/null":
                current_file = ""
            elif line.startswith("+++ b/"):
                current_file = line[6:]
            else:
                current_file = line[4:].strip()
            ext = os.path.splitext(current_file.strip('"').lower())[1]
            skip_current_file = ext in _HYGIENE_DOC_EXTS
            continue

        m_hunk = _HUNK_HDR_RE.match(line)
        if m_hunk:
            new_line_no = int(m_hunk.group(1))
            pending_except = ""
            pending_catch = ""
            continue

        if line.startswith("+"):
            new_line_no += 1
            if skip_current_file:
                pending_except = ""
                pending_catch = ""
                continue
            content = line[1:]
            file_label = current_file or "<unknown>"
            line_no = new_line_no - 1

            if _HYGIENE_SUPPRESSION_RE.search(content):
                findings.append(f"{file_label}:{line_no} [SUPPRESSION] {content.strip()[:80]}")

            swallowed_snippet = ""
            if _HYGIENE_SWALLOW_1LINE_RE.search(content):
                swallowed_snippet = content.strip()[:80]
            elif pending_except and _HYGIENE_PASS_ONLY_RE.match(content):
                swallowed_snippet = f"{pending_except} {content.strip()}"[:80]
            elif pending_catch and _HYGIENE_CLOSE_BRACE_RE.match(content):
                swallowed_snippet = f"{pending_catch} {content.strip()}"[:80]

            if swallowed_snippet:
                findings.append(f"{file_label}:{line_no} [SWALLOWED_ERROR] {swallowed_snippet}")

            pending_except = content.strip() if _HYGIENE_EXCEPT_HEAD_RE.match(content) else ""
            pending_catch = content.strip() if _HYGIENE_CATCH_HEAD_RE.search(content) else ""
        elif line.startswith(" "):
            new_line_no += 1
            pending_except = ""
            pending_catch = ""
        else:
            pending_except = ""
            pending_catch = ""

    if not findings:
        return "CLEAN"
    if len(findings) > max_flags:
        extra = len(findings) - max_flags
        return "\n".join(findings[:max_flags] + [f"... (+{extra} more)"])
    return "\n".join(findings)


def _truncate_utf8(text: str, max_bytes: int) -> str:
    if max_bytes <= 0:
        return ""
    if len(text.encode("utf-8")) <= max_bytes:
        return text
    lo, hi = 0, len(text)
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if len(text[:mid].encode("utf-8")) <= max_bytes:
            lo = mid
        else:
            hi = mid - 1
    return text[:lo]


def build_review_packet(workspace: str) -> str:
    import subprocess
    ws = os.path.realpath(workspace or os.getcwd())
    witness = load_witness(ws) or {"status": "UNRUN"}

    def _git(args: list[str]) -> str:
        try:
            p = subprocess.run(["git", "-C", ws, *args], text=True, capture_output=True, timeout=10)
            return p.stdout.strip() if p.returncode == 0 else ""
        except Exception:
            return ""

    has_head = bool(_git(["rev-parse", "--verify", "HEAD"]))
    status_out = _git(["status", "--short"]) or "(clean / non-git)"
    net_delta = compute_net_diff_delta(_git)

    if has_head:
        diff_raw = _git(["diff", "HEAD"])
        diff_stat = _git(["diff", "HEAD", "--stat"]) or "(no diff vs HEAD)"
        staged_stat = ""
    else:
        staged_stat = _git(["diff", "--cached", "--stat"])
        diff_stat = _git(["diff", "--stat"]) or "(no unstaged diff)"
        staged_raw = _git(["diff", "--cached"])
        unstaged_raw = _git(["diff"])
        diff_raw = "\n".join(part for part in (staged_raw, unstaged_raw) if part)

    hygiene_flags = scan_diff_hygiene(diff_raw)

    max_status_bytes = 3072
    if len(status_out.encode("utf-8")) > max_status_bytes:
        status_out = _truncate_utf8(status_out, max_status_bytes - 24) + "\n... (truncated)"

    staged_section = f"## Staged Diff (--cached --stat)\n```text\n{staged_stat}\n```\n\n" if staged_stat else ""
    header_part = (
        f"# Context-Stripped Reviewer Packet\n"
        f"Workspace: `{ws}`\n\n"
        f"## Runtime Witness\n```json\n{json.dumps(witness, indent=2)}\n```\n\n"
        f"## Diff Hygiene & Net Delta\n"
        f"Net Diff Delta: {net_delta}\n"
        f"[DIFF HYGIENE FLAGS]\n```text\n{hygiene_flags}\n```\n\n"
        f"## git status --short\n```text\n{status_out}\n```\n\n"
        f"{staged_section}"
        f"## git diff --stat\n```text\n{diff_stat}\n```\n\n"
    )

    max_packet_bytes = 12288
    diff_prefix = "## git diff (digest / bounded)\n```diff\n"
    diff_suffix = "\n```\n"
    overhead = len((header_part + diff_prefix + diff_suffix).encode("utf-8"))
    diff_budget = max_packet_bytes - overhead

    if diff_budget <= 32:
        packet = header_part + diff_prefix + "(omitted due to packet budget)" + diff_suffix
        return _truncate_utf8(packet, max_packet_bytes)

    diff_lines = diff_raw.splitlines() if diff_raw else []
    raw_cap = min(8192, diff_budget)
    if len(diff_lines) > 300 or len(diff_raw.encode("utf-8")) > raw_cap:
        diff_body = digest_text(diff_raw, max_bytes=raw_cap)
    else:
        diff_body = "\n".join(diff_lines) or "(empty)"

    if len(diff_body.encode("utf-8")) > diff_budget:
        diff_body = _truncate_utf8(diff_body, diff_budget)

    packet = header_part + diff_prefix + diff_body + diff_suffix
    if len(packet.encode("utf-8")) > max_packet_bytes:
        packet = _truncate_utf8(packet, max_packet_bytes)
    return packet


def run_self_test() -> int:
    import tempfile
    import subprocess
    import threading
    import time
    plugin_root = Path(__file__).resolve().parent.parent
    hook_path = plugin_root / "hooks" / "lumi_hook.py"
    shim_path = plugin_root / "scripts" / "codemem_shim.py"

    with tempfile.TemporaryDirectory(prefix="lumi_test_") as tmpdir:
        tmp = Path(tmpdir)
        ws = tmp / "sample_ws"
        ws.mkdir()
        (ws / "package.json").write_text(json.dumps({"scripts": {"test": "echo ok"}}), encoding="utf-8")
        (ws / "src").mkdir()
        (ws / "src" / "app.js").write_text("console.log(1);\n", encoding="utf-8")

        env = dict(os.environ)
        env["PLUGIN_DATA"] = str(tmp / "plugin_data")

        def call_hook(payload: dict) -> dict:
            proc = subprocess.run(
                [sys.executable, str(hook_path)],
                input=json.dumps(payload),
                text=True,
                capture_output=True,
                env=env,
                check=True,
            )
            return json.loads(proc.stdout.strip() or "{}")

        orch_transcript = tmp / "orch.jsonl"
        orch_transcript.write_text(
            json.dumps({"step_index": 0, "source": "USER_EXPLICIT", "type": "USER_INPUT", "content": "fix bug"}) + "\n",
            encoding="utf-8",
        )
        # Regression test: subagent whose line 0 is SYSTEM_SDK and line 1 is sender=
        sub_transcript = tmp / "sub.jsonl"
        sub_transcript.write_text(
            "\n".join([
                json.dumps({"step_index": 0, "source": "SYSTEM_SDK", "type": "SYSTEM_MESSAGE", "content": "injected"}),
                json.dumps({
                    "step_index": 1,
                    "source": "SYSTEM",
                    "type": "SYSTEM_MESSAGE",
                    "content": "<SYSTEM_MESSAGE>\n[Message] timestamp=2026-12-07T12:00:00Z sender=parent-uuid content=do work",
                }),
            ]) + "\n",
            encoding="utf-8",
        )

        # 1. SessionStart L3 Structural Map
        res_ss = call_hook({
            "hookEventName": "SessionStart",
            "conversationId": "conv-ss",
            "transcriptPath": str(orch_transcript),
            "workspacePaths": [str(ws)],
        })
        assert "injectSteps" in res_ss and "[Lumitome L3 Map]" in res_ss["injectSteps"][0]["systemMessage"]["systemMessage"], (
            f"SessionStart L3 map failed: {res_ss}"
        )

        # 2. Subagent step-0 PreInvocation (empty lastUserInput, no transcript yet) -> must return {}
        res_sub_pre = call_hook({
            "hookEventName": "PreInvocation",
            "conversationId": "sub-new",
            "transcriptPath": str(tmp / "nonexistent.jsonl"),
            "lastUserInput": "",
        })
        assert res_sub_pre == {}, f"Expected empty PreInvocation for subagent: {res_sub_pre}"

        # 3. Verify all 5 modes via PreInvocation switch + role model mappings
        expected = {
            "low": ("flash", "flash_lite", "flash_lite", "flash"),
            "normal": ("flash", "flash_lite", "flash", "flash"),
            "medium": ("flash", "flash_lite", "flash", "pro"),
            "high": ("pro", "flash_lite", "flash", "pro"),
            "ultra": ("pro", "flash_lite", "inherit", "pro"),
        }
        for m, (t_m, s_m, b_m, r_m) in expected.items():
            res = call_hook({
                "hookEventName": "PreInvocation",
                "conversationId": "conv-1",
                "transcriptPath": str(orch_transcript),
                "modelName": "Gemini 4 Neon (ExtraHigh)" if m == "ultra" else "Gemini 4 Carbon (Medium)",
                "lastUserInput": f"/lumitome-{m}",
            })
            assert "injectSteps" in res and len(res["injectSteps"]) == 1, f"PreInvocation failed for {m}: {res}"
            assert resolve_role_model(m, "lumi-thinking") == t_m
            assert resolve_role_model(m, "lumi-search") == s_m
            parent_m = "Gemini 4 Neon (ExtraHigh)" if m == "ultra" else "Gemini 4 Carbon (Medium)"
            assert resolve_role_model(m, "lumi-builder", parent_m) == b_m
            assert resolve_role_model(m, "lumi-reviewer") == r_m

        assert resolve_role_model("ultra", "lumi-builder", "Gemini 4 Carbon (Medium)") == "flash"

        # 4. PreToolUse orchestrator edit_file -> deny; subagent (line 0 SYSTEM_SDK + line 1 sender=) -> allow
        call_hook({
            "hookEventName": "PreInvocation",
            "conversationId": "conv-2",
            "transcriptPath": str(orch_transcript),
            "modelName": "Gemini 4 Carbon (Medium)",
            "lastUserInput": "/lumitome-high",
        })
        res_edit_orch = call_hook({
            "hookEventName": "PreToolUse",
            "conversationId": "conv-2",
            "transcriptPath": str(orch_transcript),
            "artifactDirectoryPath": str(tmp / "artifacts"),
            "toolCall": {"id": "1", "name": "edit_file", "args": {"Path": str(ws / "src" / "app.js")}},
        })
        assert res_edit_orch.get("decision") == "deny", f"Expected deny on orch edit_file: {res_edit_orch}"

        res_edit_sub = call_hook({
            "hookEventName": "PreToolUse",
            "conversationId": "sub-1",
            "transcriptPath": str(sub_transcript),
            "artifactDirectoryPath": str(tmp / "artifacts"),
            "toolCall": {"id": "2", "name": "edit_file", "args": {"Path": str(ws / "src" / "app.js")}},
        })
        assert res_edit_sub.get("decision") == "allow", f"Expected allow on subagent edit_file: {res_edit_sub}"

        # 5. PreToolUse invoke_subagent Model auto-overwrite
        res_sub_ow = call_hook({
            "hookEventName": "PreToolUse",
            "conversationId": "conv-2",
            "transcriptPath": str(orch_transcript),
            "modelName": "Gemini 4 Carbon (Medium)",
            "toolCall": {
                "id": "3",
                "name": "invoke_subagent",
                "args": {"TypeName": "lumi-thinking", "Role": "Architect", "Prompt": "Plan", "Model": "flash"},
            },
        })
        assert res_sub_ow.get("decision") == "allow" and res_sub_ow.get("overwrite") == {"Model": "pro"}

        # 6. Global Safety Guard
        for tr in (orch_transcript, sub_transcript):
            res_safe = call_hook({
                "hookEventName": "PreToolUse",
                "conversationId": "conv-safe",
                "transcriptPath": str(tr),
                "toolCall": {"id": "4", "name": "run_command", "args": {"CommandLine": "sudo rm -rf /"}},
            })
            assert res_safe.get("decision") == "deny"

        # Subagent can run git push (including --force-with-lease and --delete) now that force/delete push restriction is removed
        for push_id, push_cmd in (
            ("4b", "git push origin main"),
            ("4c", "git push --force-with-lease origin main"),
            ("4d", "git push origin --delete feat/test"),
        ):
            res_push_ok = call_hook({
                "hookEventName": "PreToolUse",
                "conversationId": "sub-1",
                "transcriptPath": str(sub_transcript),
                "toolCall": {"id": push_id, "name": "run_command", "args": {"CommandLine": push_cmd}},
            })
            assert res_push_ok.get("decision") == "allow"

        # 7. PostToolUse Witness transitions: test pass -> ATTESTED -> edit_file -> STALE -> Stop blocks
        call_hook({
            "hookEventName": "PostToolUse",
            "conversationId": "sub-1",
            "transcriptPath": str(sub_transcript),
            "workspacePaths": [str(ws)],
            "toolCall": {"id": "5", "name": "run_command", "args": {"CommandLine": "npm test"}},
        })
        w_file = tmp / "plugin_data" / "witness" / f"{workspace_hash(str(ws))}.json"
        assert json.loads(w_file.read_text(encoding="utf-8"))["status"] == "ATTESTED"

        call_hook({
            "hookEventName": "PostToolUse",
            "conversationId": "sub-1",
            "transcriptPath": str(sub_transcript),
            "workspacePaths": [str(ws)],
            "artifactDirectoryPath": str(tmp / "artifacts"),
            "toolCall": {"id": "6", "name": "edit_file", "args": {"Path": str(ws / "src" / "app.js")}},
        })
        assert json.loads(w_file.read_text(encoding="utf-8"))["status"] == "STALE"

        stop_transcript = tmp / "stop.jsonl"
        stop_transcript.write_text(
            "\n".join([
                json.dumps({"step_index": 0, "source": "USER_EXPLICIT", "type": "USER_INPUT", "content": "implement feature"}),
                json.dumps({"step_index": 1, "type": "GENERIC", "tool": "invoke_subagent", "args": {"TypeName": "lumi-builder"}}),
                json.dumps({"step_index": 2, "type": "GENERIC", "tool": "invoke_subagent", "args": {"TypeName": "lumi-reviewer"}}),
                json.dumps({"step_index": 3, "source": "SYSTEM", "type": "SYSTEM_MESSAGE", "content": "VERDICT: PASS"}),
            ]) + "\n",
            encoding="utf-8",
        )
        res_stop_stale = call_hook({
            "hookEventName": "Stop",
            "conversationId": "conv-2",
            "transcriptPath": str(stop_transcript),
            "workspacePaths": [str(ws)],
            "fullyIdle": True,
            "continuationActive": False,
            "terminationReason": "NO_TOOL_CALL",
        })
        assert res_stop_stale.get("decision") == "continue" and "STALE" in res_stop_stale.get("reason", ""), (
            f"Expected Stop continue on STALE witness: {res_stop_stale}"
        )

        # Test FAILED transition
        call_hook({
            "hookEventName": "PostToolUse",
            "conversationId": "sub-1",
            "transcriptPath": str(sub_transcript),
            "workspacePaths": [str(ws)],
            "error": "exit status 1",
            "toolCall": {"id": "7", "name": "run_command", "args": {"CommandLine": "pytest"}},
        })
        assert json.loads(w_file.read_text(encoding="utf-8"))["status"] == "FAILED"

        # 8. codemem_shim.py non-git fallback responds to initialize & tools/list
        shim_in = (
            json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}})
            + "\n"
            + json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
            + "\n"
        )
        shim_proc = subprocess.run(
            [sys.executable, str(shim_path), "/nonexistent/codebase-memory-mcp"],
            input=shim_in,
            text=True,
            capture_output=True,
            cwd=str(ws),
            check=True,
        )
        shim_lines = [json.loads(l) for l in shim_proc.stdout.strip().splitlines() if l.strip()]
        assert len(shim_lines) == 2 and shim_lines[1]["result"]["tools"] == []

        # 8b. fastsh_shim.py with LUMI_FASTSH=0 fallback responds to initialize & tools/list (`tools == []`)
        fastsh_path = hook_path.parent.parent / "scripts" / "fastsh_shim.py"
        env_fastsh = os.environ.copy()
        env_fastsh["LUMI_FASTSH"] = "0"
        fastsh_proc = subprocess.run(
            [sys.executable, str(fastsh_path), "/nonexistent/fastsh.exe"],
            input=shim_in,
            text=True,
            capture_output=True,
            cwd=str(ws),
            env=env_fastsh,
            check=True,
        )
        fastsh_lines = [json.loads(l) for l in fastsh_proc.stdout.strip().splitlines() if l.strip()]
        assert len(fastsh_lines) == 2 and fastsh_lines[1]["result"]["tools"] == []

        # 9. review-packet works
        old_pd = os.environ.get("PLUGIN_DATA")
        old_stdin = sys.stdin
        os.environ["PLUGIN_DATA"] = env["PLUGIN_DATA"]
        try:
            pkt = build_review_packet(str(ws))
            assert "# Context-Stripped Reviewer Packet" in pkt
        finally:
            sys.stdin = old_stdin
            if old_pd is not None:
                os.environ["PLUGIN_DATA"] = old_pd
            else:
                os.environ.pop("PLUGIN_DATA", None)

        # Test #10: bypass + allowlist is_readonly_shell_command
        sys.path.insert(0, str(hook_path.parent))
        from lumi_hook import is_readonly_shell_command, handle_stop
        evil_cmds = [
            "echo pwn > /tmp/evil",
            "python3 -c \"import os\" lumi_ctl.py status",
            "awk 'BEGIN{system (\"id\")}'",
            "git diff --output=/tmp/evil",
            'git diff "--output=/tmp/evil"',
            'find . "-delete"',
            'find . "-exec" whoami +',
        ]
        for ec in evil_cmds:
            assert not is_readonly_shell_command(ec), f"Expected evil command blocked: {ec}"

        good_cmds = [
            "Get-ChildItem",
            f"{sys.executable} plugins/lumitome/scripts/lumi_ctl.py status",
        ]
        for gc in good_cmds:
            assert is_readonly_shell_command(gc), f"Expected good command allowed: {gc}"

        # Test #11: digest_text 50 KB & UTF-8 multi-byte
        big_log = "INFO ok\n" + ("ERROR: crash 🚀\n" * 2500)
        dig50 = digest_text(big_log, max_bytes=8192)
        assert len(dig50.encode("utf-8")) <= 8192
        assert "[DIGEST SUMMARY]" in dig50

        # Test #12: concurrency test _atomic_write_json in tmp
        target_json = tmp / "concurrency.json"
        con_errs = []
        def c_worker(tid):
            try:
                for i in range(10):
                    _atomic_write_json(target_json, {"tid": tid, "i": i})
            except Exception as ex:
                con_errs.append(ex)
        threads = [threading.Thread(target=c_worker, args=(t,)) for t in range(4)]
        for th in threads: th.start()
        for th in threads: th.join()
        assert not con_errs, f"Concurrency errors: {con_errs}"

        # Test #13: handle_stop 2000 lines + 20 KB UTF-8
        stop_big = tmp / "stop_big.jsonl"
        s_lines = [json.dumps({"step_index": i, "type": "GENERIC", "content": "x" * 15000}) for i in range(2000)]
        s_lines.append(json.dumps({"step_index": 2000, "source": "USER_EXPLICIT", "type": "USER_INPUT", "content": "go"}))
        s_lines.append(json.dumps({"step_index": 2001, "source": "SYSTEM", "type": "SYSTEM_MESSAGE", "content": "VERDICT: PASS"}))
        stop_big.write_text("\n".join(s_lines) + "\n", encoding="utf-8")
        s_res = handle_stop(
            {
                "hookEventName": "Stop",
                "conversationId": "conv-big",
                "transcriptPath": str(stop_big),
                "workspacePaths": [str(ws)],
                "fullyIdle": True,
                "continuationActive": False,
                "terminationReason": "NO_TOOL_CALL",
            },
            load_state(),
            "orchestrator",
        )
        assert isinstance(s_res, dict)

        # Test #14: PreInvocation invocationNum parsing & fast-exit / mode switch
        from io import StringIO
        from lumi_hook import main as hook_main, _parse_invocation_num

        assert _parse_invocation_num(True) == 0
        assert _parse_invocation_num(1) == 1
        assert _parse_invocation_num("1") == 1
        assert _parse_invocation_num("abc") == 0

        sub_pd1 = tmp / "pd1"
        sub_pd1.mkdir(parents=True, exist_ok=True)
        old_pd = os.environ.get("PLUGIN_DATA")
        old_stdin = sys.stdin
        os.environ["PLUGIN_DATA"] = str(sub_pd1)
        try:
            payload1 = {
                "hookEventName": "PreInvocation",
                "invocationNum": 1,
                "lastUserInput": "cek status",
                "conversationId": "conv1",
                "modelName": "neon",
                "workspacePaths": [str(ws)]
            }
            sys.stdin = StringIO(json.dumps(payload1))
            old_stdout = sys.stdout
            sys.stdout = StringIO()
            ret = hook_main()
            out1 = sys.stdout.getvalue()
            sys.stdout = old_stdout
            assert ret == 0
            assert json.loads(out1.strip() or "{}") == {}
            assert not (sub_pd1 / "state.json").exists()

            payload1_str = dict(payload1, invocationNum="1")
            sys.stdin = StringIO(json.dumps(payload1_str))
            sys.stdout = StringIO()
            hook_main()
            out1_str = sys.stdout.getvalue()
            sys.stdout = old_stdout
            assert json.loads(out1_str.strip() or "{}") == {}
            assert not (sub_pd1 / "state.json").exists()

            payload_high = dict(payload1, lastUserInput="/lumitome-high")
            sys.stdin = StringIO(json.dumps(payload_high))
            sys.stdout = StringIO()
            hook_main()
            sys.stdout = old_stdout
            assert (sub_pd1 / "state.json").is_file()
            st_data = json.loads((sub_pd1 / "state.json").read_text(encoding="utf-8"))
            assert st_data.get("mode") == "high"

            sub_pd2 = tmp / "pd2"
            sub_pd2.mkdir(parents=True, exist_ok=True)
            os.environ["PLUGIN_DATA"] = str(sub_pd2)
            payload_bool = dict(payload1, invocationNum=True, lastUserInput="halo")
            sys.stdin = StringIO(json.dumps(payload_bool))
            sys.stdout = StringIO()
            hook_main()
            out_bool = sys.stdout.getvalue()
            sys.stdout = old_stdout
            res_bool = json.loads(out_bool.strip() or "{}")
            assert "injectSteps" in res_bool
        finally:
            sys.stdin = old_stdin
            if old_pd is not None:
                os.environ["PLUGIN_DATA"] = old_pd
            else:
                os.environ.pop("PLUGIN_DATA", None)

        # Test #15: TCB Guard on .git/hooks and .git/config
        from lumi_hook import handle_pre_tool_use
        tcb_paths = [
            ".git/hooks/pre-commit",
            ".git/config",
            "src/../.git/hooks/post-checkout",
        ]
        for tp in tcb_paths:
            t_res = handle_pre_tool_use(
                {
                    "toolCall": {
                        "name": "edit_file",
                        "args": {"Path": tp}
                    }
                },
                {"enabled": True},
                "orchestrator"
            )
            assert t_res.get("decision") == "deny"
            assert "TCB Guard" in t_res.get("reason", "")

        # Test #16: generate_structural_map with max_bytes and skip_if_agy_fast
        from l3_map import generate_structural_map
        map_ws = tmp / "map_ws"
        map_ws.mkdir(parents=True, exist_ok=True)
        for i in range(40):
            (map_ws / f"file_{i}.txt").write_text(f"content {i}", encoding="utf-8")
        if shutil.which("git"):
            subprocess.run(["git", "-C", str(map_ws), "init", "-b", "main"], capture_output=True)
            subprocess.run(["git", "-C", str(map_ws), "config", "user.name", "Test"], capture_output=True)
            subprocess.run(["git", "-C", str(map_ws), "config", "user.email", "test@test.com"], capture_output=True)
            subprocess.run(["git", "-C", str(map_ws), "add", "."], capture_output=True)
            subprocess.run(["git", "-C", str(map_ws), "commit", "-m", "init"], capture_output=True)

        map_pd = tmp / "map_pd"
        map_pd.mkdir(parents=True, exist_ok=True)
        out_map = generate_structural_map(str(map_ws), map_pd, max_bytes=2400, skip_if_agy_fast=False)
        assert len(out_map.encode("utf-8")) <= 2400
        assert "## Boundaries" in out_map
        if shutil.which("git"):
            assert "Git: branch=" in out_map

        agy_plugin_json = map_ws / ".agents" / "plugins" / "agy-fast" / "plugin.json"
        agy_plugin_json.parent.mkdir(parents=True, exist_ok=True)
        agy_plugin_json.write_text("{}", encoding="utf-8")
        out_fast = generate_structural_map(str(map_ws), map_pd, skip_if_agy_fast=True)
        assert "## Layout" not in out_fast
        assert "## Boundaries" in out_fast

        # Helper to load witness with correct PLUGIN_DATA override in self-test
        def load_ws_witness(ws_path):
            old_pd = os.environ.get("PLUGIN_DATA")
            os.environ["PLUGIN_DATA"] = str(tmp / "plugin_data")
            try:
                return load_witness(ws_path)
            finally:
                if old_pd is not None:
                    os.environ["PLUGIN_DATA"] = old_pd
                else:
                    os.environ.pop("PLUGIN_DATA", None)

        # Test #17: ATTESTED forgery blocked
        ws2 = tmp / "ws2"
        ws2.mkdir(parents=True, exist_ok=True)
        from lumi_hook import handle_post_tool_use, handle_stop
        for forgery_cmd in ("rg pytest", "grep unittest", "echo pytest", "pytest || true", "pytest || :", "pytest; true", "pytest; :"):
            call_hook({
                "hookEventName": "PostToolUse",
                "workspacePaths": [str(ws2)],
                "toolCall": {"name": "run_command", "args": {"CommandLine": forgery_cmd}},
            })
            assert load_ws_witness(str(ws2)) is None, f"Forgery allowed for {forgery_cmd}"

        # Test #18: Unconditional STALE on code vs non-code exemption & Witness Laundering
        md_file = ws2 / "README.md"
        py_file = ws2 / "app.py"
        md_file.write_text("# doc", encoding="utf-8")
        py_file.write_text("print(1)", encoding="utf-8")

        # Edit README.md -> witness remains None
        call_hook({
            "hookEventName": "PostToolUse",
            "workspacePaths": [str(ws2)],
            "toolCall": {"name": "edit_file", "args": {"Path": str(md_file)}},
        })
        assert load_ws_witness(str(ws2)) is None

        # Edit app.py -> witness becomes STALE
        call_hook({
            "hookEventName": "PostToolUse",
            "workspacePaths": [str(ws2)],
            "toolCall": {"name": "edit_file", "args": {"Path": str(py_file)}},
        })
        w1 = load_ws_witness(str(ws2))
        assert w1 and w1.get("status") == "STALE", f"Expected STALE, got: {w1}"

        # Run pytest with error="exit 1" -> witness becomes FAILED
        call_hook({
            "hookEventName": "PostToolUse",
            "workspacePaths": [str(ws2)],
            "toolCall": {"name": "run_command", "args": {"CommandLine": "pytest"}},
            "error": "exit 1",
        })
        w2 = load_ws_witness(str(ws2))
        assert w2 and w2.get("status") == "FAILED"

        # Run python3 -m py_compile app.py (exit 0, syntax tier) -> witness REMAINS FAILED
        call_hook({
            "hookEventName": "PostToolUse",
            "workspacePaths": [str(ws2)],
            "toolCall": {"name": "run_command", "args": {"CommandLine": f"python3 -m py_compile {py_file}"}},
        })
        w3 = load_ws_witness(str(ws2))
        assert w3 and w3.get("status") == "FAILED", f"Witness laundering allowed: {w3}"

        # Run pytest (exit 0) -> witness becomes ATTESTED
        call_hook({
            "hookEventName": "PostToolUse",
            "workspacePaths": [str(ws2)],
            "toolCall": {"name": "run_command", "args": {"CommandLine": "pytest"}},
        })
        w4 = load_ws_witness(str(ws2))
        assert w4 and w4.get("status") == "ATTESTED"

        # Edit app.py with error="target not found" in payload (edit error) -> witness remains ATTESTED
        call_hook({
            "hookEventName": "PostToolUse",
            "workspacePaths": [str(ws2)],
            "toolCall": {"name": "edit_file", "args": {"Path": str(py_file)}},
            "error": "target not found",
        })
        w5 = load_ws_witness(str(ws2))
        assert w5 and w5.get("status") == "ATTESTED"

        # Test #19: VERDICT: FAIL Verdict Gate & 2-axis parallel fail-closed
        verdict_transcript = tmp / "verdict.jsonl"
        verdict_transcript.write_text(
            "\n".join([
                json.dumps({"step_index": 0, "source": "USER_EXPLICIT", "type": "USER_INPUT", "content": "fix"}),
                json.dumps({"step_index": 1, "tool": "invoke_subagent", "args": {"TypeName": "lumi-builder"}}),
                json.dumps({"step_index": 2, "tool": "invoke_subagent", "args": {"TypeName": "lumi-reviewer"}}),
                json.dumps({"step_index": 3, "source": "lumi-reviewer-1", "type": "SYSTEM_MESSAGE", "content": "VERDICT: FAIL"}),
                json.dumps({"step_index": 4, "source": "lumi-reviewer-2", "type": "SYSTEM_MESSAGE", "content": "VERDICT: PASS"}),
            ]) + "\n",
            encoding="utf-8",
        )
        stop_res_fail = call_hook({
            "hookEventName": "Stop",
            "fullyIdle": True,
            "terminationReason": "NO_TOOL_CALL",
            "conversationId": "conv-v",
            "transcriptPath": str(verdict_transcript),
            "workspacePaths": [str(ws2)],
        })
        assert stop_res_fail.get("decision") == "continue" and "Verdict Gate" in stop_res_fail.get("reason", "")

        # Test #20: Anti-Spin Cap MAX_GATE_RETRIES = 3
        retry_base = [
            json.dumps({"step_index": 0, "source": "USER_EXPLICIT", "type": "USER_INPUT", "content": "fix"}),
            json.dumps({"step_index": 1, "tool": "invoke_subagent", "args": {"TypeName": "lumi-builder"}}),
            json.dumps({"step_index": 2, "tool": "invoke_subagent", "args": {"TypeName": "lumi-reviewer"}}),
            json.dumps({"step_index": 3, "source": "lumi-reviewer", "type": "SYSTEM_MESSAGE", "content": "VERDICT: FAIL"}),
            json.dumps({"step_index": 4, "type": "SYSTEM_MESSAGE", "content": "[Lumitome Verdict Gate (Lumitome Normal)] retry 1"}),
            json.dumps({"step_index": 5, "type": "SYSTEM_MESSAGE", "content": "[Lumitome Verdict Gate (Lumitome Normal)] retry 2"}),
        ]
        retry_transcript = tmp / "retry.jsonl"
        # (a) 2 retries -> still blocked (decision == "continue")
        retry_transcript.write_text("\n".join(retry_base) + "\n", encoding="utf-8")
        stop_res_2 = call_hook({
            "hookEventName": "Stop",
            "fullyIdle": True,
            "terminationReason": "NO_TOOL_CALL",
            "conversationId": "conv-cap-2",
            "transcriptPath": str(retry_transcript),
            "workspacePaths": [str(ws2)],
        })
        assert stop_res_2.get("decision") == "continue", f"Expected continue at 2 retries, got: {stop_res_2}"

        # (b) 3 retries -> cap reached (decision == "allow")
        retry_transcript.write_text(
            "\n".join(retry_base + [
                json.dumps({"step_index": 6, "type": "SYSTEM_MESSAGE", "content": "[Lumitome Verdict Gate (Lumitome Normal)] retry 3"}),
            ]) + "\n",
            encoding="utf-8",
        )
        stop_res_cap = call_hook({
            "hookEventName": "Stop",
            "fullyIdle": True,
            "terminationReason": "NO_TOOL_CALL",
            "conversationId": "conv-cap-3",
            "transcriptPath": str(retry_transcript),
            "workspacePaths": [str(ws2)],
        })
        assert stop_res_cap.get("decision") == "allow", f"Expected allow at 3 retries, got: {stop_res_cap}"

        # Test #21: review-packet Hygiene Scanner + Net Delta + Edge Cases
        old_pd = os.environ.get("PLUGIN_DATA")
        os.environ["PLUGIN_DATA"] = env["PLUGIN_DATA"]
        try:
            if shutil.which("git"):
                ws_hyg = tmp / "ws_hyg"
                ws_hyg.mkdir(parents=True, exist_ok=True)
                subprocess.run(["git", "-C", str(ws_hyg), "init", "-b", "main"], capture_output=True, check=True)
                subprocess.run(["git", "-C", str(ws_hyg), "config", "user.name", "Test"], capture_output=True, check=True)
                subprocess.run(["git", "-C", str(ws_hyg), "config", "user.email", "t@t.com"], capture_output=True, check=True)

                # Unborn repo (no commit yet) must not crash
                unborn_f = ws_hyg / "unborn.py"
                unborn_f.write_text("a = 1\n", encoding="utf-8")
                subprocess.run(["git", "-C", str(ws_hyg), "add", "unborn.py"], capture_output=True, check=True)
                unborn_f.write_text("a = 1\nb = 2\n", encoding="utf-8")
                pkt_unborn = build_review_packet(str(ws_hyg))
                assert "## Diff Hygiene & Net Delta" in pkt_unborn and "Net Diff Delta:" in pkt_unborn

                # Initial commit -> clean repo produces CLEAN
                subprocess.run(["git", "-C", str(ws_hyg), "add", "."], capture_output=True, check=True)
                subprocess.run(["git", "-C", str(ws_hyg), "commit", "-m", "init"], capture_output=True, check=True)
                pkt_clean = build_review_packet(str(ws_hyg))
                assert "CLEAN" in pkt_clean and "+0 / -0 (net 0)" in pkt_clean

                # Staged + unstaged edit on same file (anti-double-count: 2 lines -> 5 lines = +3 net)
                unborn_f.write_text("a = 1\nb = 2\nc = 3\nd = 4\n", encoding="utf-8")
                subprocess.run(["git", "-C", str(ws_hyg), "add", "unborn.py"], capture_output=True, check=True)
                unborn_f.write_text("a = 1\nb = 2\nc = 3\nd = 4\ne = 5\n", encoding="utf-8")
                pkt_nodup = build_review_packet(str(ws_hyg))
                assert "+3 / -0 (net +3)" in pkt_nodup, f"Double-count detected: {pkt_nodup}"

                # Binary file + suppressions + 1-line & 2-line swallowed errors
                (ws_hyg / "bin.dat").write_bytes(b"\x00\x01\x02\xff")
                subprocess.run(["git", "-C", str(ws_hyg), "add", "bin.dat"], capture_output=True, check=True)
                (ws_hyg / "hyg.py").write_text(
                    "x: int = 'a'  # type: ignore\n"
                    "try:\n    pass_ok = 1\nexcept Exception: pass\n"
                    "try:\n    pass_ok = 2\nexcept:\n    pass\n",
                    encoding="utf-8",
                )
                (ws_hyg / "hyg.ts").write_text(
                    "// @ts-ignore\n// eslint-disable-next-line\ntry { f(); } catch (e) {}\n"
                    "try { g(); } catch (e) { // ignore\n}\n",
                    encoding="utf-8",
                )
                (ws_hyg / "doc.md").write_text(
                    "# Docs\n```python\nx = 1  # type: ignore\ntry:\n    pass\nexcept: pass\n```\n",
                    encoding="utf-8",
                )
                subprocess.run(["git", "-C", str(ws_hyg), "add", "hyg.py", "hyg.ts", "doc.md"], capture_output=True, check=True)
                pkt_dirty = build_review_packet(str(ws_hyg))
                assert len(pkt_dirty.encode("utf-8")) <= 12288
                assert "Net Diff Delta:" in pkt_dirty
                assert "[SUPPRESSION]" in pkt_dirty
                assert "[SWALLOWED_ERROR]" in pkt_dirty
                assert "# type: ignore" in pkt_dirty
                assert "@ts-ignore" in pkt_dirty
                assert "eslint-disable" in pkt_dirty
                assert "catch (e) { // ignore" in pkt_dirty
                assert pkt_dirty.count("[SWALLOWED_ERROR]") == 4, f"Expected 4 swallowed errors: {pkt_dirty}"
                flags_block = pkt_dirty.split("[DIFF HYGIENE FLAGS]\n```text\n", 1)[1].split("\n```", 1)[0]
                assert "doc.md" not in flags_block, f"Doc .md file should be skipped by hygiene scanner: {flags_block}"
                assert pkt_dirty.index("## Diff Hygiene & Net Delta") < pkt_dirty.index("## git status --short")

                # Huge diff + huge git status stays <= 12288 bytes UTF-8 while keeping header & hygiene intact
                (ws_hyg / "huge.py").write_text("val = 'x'\n" * 600, encoding="utf-8")
                for idx_u in range(250):
                    (ws_hyg / f"untracked_status_padding_file_name_{idx_u:04d}.tmp").write_text("u\n", encoding="utf-8")
                subprocess.run(["git", "-C", str(ws_hyg), "add", "huge.py"], capture_output=True, check=True)
                pkt_huge = build_review_packet(str(ws_hyg))
                assert len(pkt_huge.encode("utf-8")) <= 12288
                assert "## Runtime Witness" in pkt_huge and "## Diff Hygiene & Net Delta" in pkt_huge
                assert "[DIFF HYGIENE FLAGS]" in pkt_huge and "hyg.py" in pkt_huge
                assert pkt_huge.index("## Diff Hygiene & Net Delta") < pkt_huge.index("## git status --short")
        finally:
            if old_pd is not None:
                os.environ["PLUGIN_DATA"] = old_pd
            else:
                os.environ.pop("PLUGIN_DATA", None)

        # Test #22: Verdict Gate Rule Promotion
        assert stop_res_fail.get("decision") == "continue"
        assert "Verdict Gate" in stop_res_fail.get("reason", "")
        assert "regression test" in stop_res_fail.get("reason", "").lower(), (
            f"Expected 'regression test' in Verdict Gate reason: {stop_res_fail}"
        )

        # Test #23: Domain Verification Floor + Anti-Forgery
        ws3 = tmp / "ws3"
        ws3.mkdir(parents=True, exist_ok=True)
        w3_path = tmp / "plugin_data" / "witness" / f"{workspace_hash(str(ws3))}.json"

        domain_pos = (
            "godot --headless --quit",
            "godot4 --headless -s addons/gut/gut_cmdln.gd",
            "typst compile main.typ",
            "node ./scripts/design-loop.mjs",
            "blender --background scene.blend --python test.py",
            "blender --background scene.blend --python=test.py",
            "blender -b scene.blend -P test.py",
            'blender -b --python-expr "import bpy"',
            "python3 scripts/install.py --verify",
            'python3 "scripts/install.py" --verify',
            "python3 'scripts/install.py' --verify",
            "python3 -B scripts/install.py --target antigravity --verify",
        )
        for p_cmd in domain_pos:
            if w3_path.exists():
                w3_path.unlink()
            call_hook({
                "hookEventName": "PostToolUse",
                "workspacePaths": [str(ws3)],
                "toolCall": {"name": "run_command", "args": {"CommandLine": p_cmd}},
            })
            w_dom = load_ws_witness(str(ws3))
            assert w_dom and w_dom.get("status") == "ATTESTED" and w_dom.get("tier") == "test", (
                f"Expected ATTESTED test witness for {p_cmd}, got {w_dom}"
            )

        domain_neg = (
            "rg godot --headless",
            "echo typst compile main.typ",
            "typst compile main.typ || true",
            "typst compile --help",
            "typst compile --version",
            "godot --headless --version",
            "blender --background scene.blend",
            "blender -b my-file-P",
            "blender --background scene.blend --python",
            "blender --background scene.blend -P",
            "blender --background scene.blend --python-exit-code 1",
            "blender --background scene.blend --python-use-system-env",
            "python3 -c \"print('godot --headless')\"",
            "python3 -c \"print('install.py --verify')\"",
            'python3 "scripts/install.py --verify "',
            "python3 scripts/install.py --verify --help",
            "python3 scripts/install.py --verify --version",
        )
        for n_cmd in domain_neg:
            if w3_path.exists():
                w3_path.unlink()
            call_hook({
                "hookEventName": "PostToolUse",
                "workspacePaths": [str(ws3)],
                "toolCall": {"name": "run_command", "args": {"CommandLine": n_cmd}},
            })
            assert load_ws_witness(str(ws3)) is None, f"Forgery allowed for {n_cmd}"

        # Anti-ReDoS benchmark across domain & python patterns
        from lumi_hook import classify_verification_command
        redos_probes = (
            ("godot" + " " * 5000 + " foo", None),
            ("blender" + " " * 5000 + " foo", None),
            ("python3 -B" + " " * 5000 + " foo", None),
            ("python3" + " " * 5000 + " install.py", None),
            ("typst compile" + " " * 5000 + " --help", None),
            ("node" + " " * 5000 + " design-loop.mjs --help", None),
            ("node" + " " * 5000 + " design-loop.mjs", "test"),
        )
        for redos_cmd, expected_res in redos_probes:
            t0 = time.perf_counter()
            res_redos = classify_verification_command(redos_cmd)
            dt = time.perf_counter() - t0
            assert res_redos == expected_res, (
                f"Expected {expected_res!r} for ReDoS probe {redos_cmd[:20]!r}, got {res_redos!r}"
            )
            assert dt < 0.1, f"ReDoS regression detected ({dt:.4f}s) for {redos_cmd[:20]!r}"

        # Test #24: Rules Budget & Eggbot Validator
        plugins_parent = plugin_root.parent
        real_rules_total = sum(len(rf.read_bytes()) for rf in plugins_parent.glob("*/rules/*.md"))
        assert real_rules_total <= 24576, f"Total rules size {real_rules_total} exceeds 24576"
        real_agents_md = plugin_root / "rules" / "AGENTS.md"
        if real_agents_md.is_file():
            assert len(real_agents_md.read_bytes()) <= 3584, (
                f"AGENTS.md size {len(real_agents_md.read_bytes())} exceeds 3584"
            )

        install_py = plugins_parent.parent / "scripts" / "install.py"
        if install_py.is_file():
            import importlib.util
            spec = importlib.util.spec_from_file_location("agikit_install_mod", install_py)
            assert spec and spec.loader
            inst_mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(inst_mod)

            # Budget fixtures
            rb_dir = tmp / "rb_plugins"
            (rb_dir / "lumitome" / "rules").mkdir(parents=True)
            (rb_dir / "lumitome" / "rules" / "AGENTS.md").write_bytes(b"a" * 500)
            ok_v, tot_v, _ = inst_mod.verify_rules_budget(rb_dir)
            assert ok_v and tot_v == 500

            (rb_dir / "other" / "rules").mkdir(parents=True)
            (rb_dir / "other" / "rules" / "EXTRA.md").write_bytes(b"b" * 17000)
            ok_w, _, msgs_w = inst_mod.verify_rules_budget(rb_dir)
            assert ok_w and any("WARNING" in m for m in msgs_w)

            (rb_dir / "other" / "rules" / "EXTRA.md").write_bytes(b"b" * 25000)
            ok_f, _, _ = inst_mod.verify_rules_budget(rb_dir)
            assert not ok_f

            (rb_dir / "other" / "rules" / "EXTRA.md").write_bytes(b"b" * 100)
            (rb_dir / "lumitome" / "rules" / "AGENTS.md").write_bytes(b"a" * 3600)
            ok_a, _, _ = inst_mod.verify_rules_budget(rb_dir)
            assert not ok_a

            # Eggbot fixtures
            eg_dir = tmp / "eg_plugins"
            (eg_dir / "p1" / "agents").mkdir(parents=True)
            (eg_dir / "p1" / "skills" / "s1").mkdir(parents=True)
            (eg_dir / "p2" / "skills" / "s2").mkdir(parents=True)
            (eg_dir / "p1" / "plugin.json").write_text('{"name": "p1"}', encoding="utf-8")
            (eg_dir / "p2" / "plugin.json").write_text('{"name": "p2"}', encoding="utf-8")
            (eg_dir / "p1" / "mcp_config.json").write_text('{"mcpServers": {}}', encoding="utf-8")
            (eg_dir / "p1" / "agents" / "a1.md").write_text(
                "---\nname: a1\ndescription: agent one\n---\nbody\n", encoding="utf-8"
            )
            (eg_dir / "p1" / "skills" / "s1" / "SKILL.md").write_text(
                "---\nname: s1\ndescription: >-\n  multiline desc\n---\nbody\n", encoding="utf-8"
            )
            (eg_dir / "p2" / "skills" / "s2" / "SKILL.md").write_text(
                "---\nname: s2\ndescription: |\n  pipe desc\n---\nbody\n", encoding="utf-8"
            )
            eg_ok, eg_msgs = inst_mod.validate_plugins_eggbot(eg_dir)
            assert eg_ok, f"Expected valid eggbot fixture, got: {eg_msgs}"

            # Fail missing frontmatter
            (eg_dir / "p2" / "skills" / "s2" / "SKILL.md").write_text("# no fm\n", encoding="utf-8")
            assert not inst_mod.validate_plugins_eggbot(eg_dir)[0]
            (eg_dir / "p2" / "skills" / "s2" / "SKILL.md").write_text(
                "---\nname: s2\ndescription: ok\n---\n", encoding="utf-8"
            )

            # Fail {{PLUGIN_DIR}} leftover
            (eg_dir / "p1" / "mcp_config.json").write_text(
                '{"mcpServers": {"x": {"args": ["{{PLUGIN_DIR}}/x.py"]}}}', encoding="utf-8"
            )
            assert not inst_mod.validate_plugins_eggbot(eg_dir)[0]
            (eg_dir / "p1" / "mcp_config.json").write_text('{"mcpServers": {}}', encoding="utf-8")

            # Fail duplicate skill
            (eg_dir / "p2" / "skills" / "s1").mkdir(parents=True)
            (eg_dir / "p2" / "skills" / "s1" / "SKILL.md").write_text(
                "---\nname: s1\ndescription: dup\n---\n", encoding="utf-8"
            )
            assert not inst_mod.validate_plugins_eggbot(eg_dir)[0]

            # Scoped validation ignores external/legacy directories without plugin.json
            tmp_plugins = tmp / "eg_scoped_plugins"
            (tmp_plugins / "demo" / "skills" / "demo-skill").mkdir(parents=True)
            (tmp_plugins / "demo" / "plugin.json").write_text('{"name": "demo"}', encoding="utf-8")
            (tmp_plugins / "demo" / "skills" / "demo-skill" / "SKILL.md").write_text(
                "---\nname: demo-skill\ndescription: demo skill\n---\nbody\n", encoding="utf-8"
            )
            (tmp_plugins / "thirdparty-legacy" / "skills" / "ext-skill").mkdir(parents=True)
            (tmp_plugins / "thirdparty-legacy" / "skills" / "ext-skill" / "SKILL.md").write_text(
                "---\nname: ext-skill\ndescription: legacy external\n---\nbody\n", encoding="utf-8"
            )
            assert not inst_mod.validate_plugins_eggbot(tmp_plugins)[0]
            sc_ok, sc_msgs = inst_mod.validate_plugins_eggbot(tmp_plugins, plugin_names={"demo"})
            assert sc_ok, f"Expected scoped eggbot PASS, got: {sc_msgs}"
            ms_ok, ms_msgs = inst_mod.validate_plugins_eggbot(
                tmp_plugins, plugin_names={"demo", "missing-plugin"}
            )
            assert not ms_ok and any(
                "Missing installed plugin directory missing-plugin" in m for m in ms_msgs
            ), f"Expected missing-plugin failure, got: {ms_msgs}"

            # Scoped rules budget warns on oversized 3rd-party plugin without failing repo install
            rb_scoped = tmp / "rb_scoped"
            (rb_scoped / "lumitome" / "rules").mkdir(parents=True)
            (rb_scoped / "lumitome" / "rules" / "AGENTS.md").write_bytes(b"a" * 500)
            (rb_scoped / "thirdparty" / "rules").mkdir(parents=True)
            (rb_scoped / "thirdparty" / "rules" / "HUGE.md").write_bytes(b"z" * 26000)
            ok_sc_b, tot_sc_b, msgs_sc_b = inst_mod.verify_rules_budget(rb_scoped, plugin_names=["lumitome"])
            assert ok_sc_b and tot_sc_b == 500, f"3rd-party rules should not fail scoped budget: {msgs_sc_b}"
            assert any("WARNING" in m and "3rd-party" in m for m in msgs_sc_b), (
                f"Expected 3rd-party WARNING in scoped budget: {msgs_sc_b}"
            )

        # Test #25: CLI Subcommands End-to-End (isolated HOME/USERPROFILE, never touch real user state)
        cli_home = tmp / "cli_home"
        cli_home.mkdir(parents=True, exist_ok=True)
        cli_env = dict(os.environ)
        cli_env["HOME"] = str(cli_home)
        cli_env["USERPROFILE"] = str(cli_home)
        cli_env.pop("PLUGIN_DATA", None)
        cli_state_file = cli_home / ".gemini" / "antigravity" / "plugin_data" / "lumitome" / "state.json"

        def run_cli(*cli_args: str) -> tuple[str, dict]:
            proc = subprocess.run(
                [sys.executable, "-B", __file__, *cli_args],
                text=True,
                capture_output=True,
                env=cli_env,
                check=True,
            )
            assert proc.stdout.strip(), f"Empty output for lumi_ctl.py {' '.join(cli_args)}"
            st = json.loads(cli_state_file.read_text(encoding="utf-8"))
            return proc.stdout, st

        out_noarg, st_noarg = run_cli()
        assert st_noarg["mode"] == "normal" and st_noarg["enabled"] is True and "Lumitome Normal" in out_noarg
        out_st, st_st = run_cli("status")
        assert st_st["mode"] == "normal" and "status=ON" in out_st
        _, st_high = run_cli("high")
        assert st_high["mode"] == "high" and st_high["enabled"] is True
        _, st_par = run_cli("paralel")
        assert st_par["flow"] == "paralel"
        out_off, st_off = run_cli("off")
        assert st_off["enabled"] is False and "status=OFF" in out_off
        _, st_on = run_cli("on")
        assert st_on["enabled"] is True
        _, st_norm = run_cli("normal")
        assert st_norm["mode"] == "normal"
        _, st_ser = run_cli("serial")
        assert st_ser["flow"] == "serial"
        _, st_par2 = run_cli("parallel")
        assert st_par2["flow"] == "paralel"

        # Test #26: Pipe/Echo/--help/Quote Witness Anti-Forgery & ReDoS O(N)
        for bad_cmd in (
            "pytest | cat",
            "pytest | tail -n 5",
            "pytest; echo ok",
            "pytest\necho ok",
            "pytest --help",
            "cargo test --version",
            "go test --help",
            'node "design-loop.mjs',
            'node design-loop.mjs"',
            "pytest & echo ok",
        ):
            assert classify_verification_command(bad_cmd) is None, f"Witness forgery allowed for: {bad_cmd!r}"

        for ok_cmd in (
            "pytest -q",
            "cargo test",
            "cd /repo && pytest -q",
            'node "scripts/design-loop.mjs"',
            "node 'scripts/design-loop.mjs'",
        ):
            assert classify_verification_command(ok_cmd) == "test", f"Valid test command rejected: {ok_cmd!r}"

        for probe_20k, expected_20k in (
            ("node" + " " * 20000 + " design-loop.mjs --help", None),
            ("pytest" + " " * 20000 + " --help", None),
            ("blender" + " " * 20000 + " foo", None),
            ("pytest" + " " * 20000 + " foo", "test"),
        ):
            t0 = time.perf_counter()
            assert classify_verification_command(probe_20k) == expected_20k
            dt = time.perf_counter() - t0
            assert dt < 0.05, f"ReDoS O(N) violation ({dt:.4f}s)"

        # Test #27: Fail-Closed Verdict Gate + 2-Axis High/Ultra + ^BLOCKED: Anchor + Artifact Path Traversal
        ws4 = tmp / "ws4"
        ws4.mkdir(parents=True, exist_ok=True)
        call_hook({
            "hookEventName": "PostToolUse",
            "workspacePaths": [str(ws4)],
            "toolCall": {"name": "run_command", "args": {"CommandLine": "pytest -q"}},
        })
        old_pd27 = os.environ.get("PLUGIN_DATA")
        os.environ["PLUGIN_DATA"] = env["PLUGIN_DATA"]
        try:
            def write_stop_tr(name: str, rows: list[dict]) -> Path:
                p_tr = tmp / name
                p_tr.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
                return p_tr

            def run_stop(tr_path: Path, st_dict: dict) -> dict:
                return handle_stop(
                    {
                        "hookEventName": "Stop",
                        "conversationId": f"conv-{tr_path.stem}",
                        "transcriptPath": str(tr_path),
                        "workspacePaths": [str(ws4)],
                        "fullyIdle": True,
                        "continuationActive": False,
                        "terminationReason": "NO_TOOL_CALL",
                    },
                    st_dict,
                    "orchestrator",
                )

            st_norm_d = {"enabled": True, "mode": "normal", "flow": "serial", "conv_injected": {}}
            st_high_d = {"enabled": True, "mode": "high", "flow": "paralel", "conv_injected": {}}
            st_ultra_d = {"enabled": True, "mode": "ultra", "flow": "paralel", "conv_injected": {}}

            # (a) Missing verdict (reviewer crashed/omitted verdict) -> fail-closed continue
            tr_missing = write_stop_tr("tr_missing.jsonl", [
                {"step_index": 0, "source": "USER_EXPLICIT", "type": "USER_INPUT", "content": "fix"},
                {"step_index": 1, "tool": "invoke_subagent", "args": {"TypeName": "lumi-builder"}},
                {"step_index": 2, "tool": "invoke_subagent", "args": {"TypeName": "lumi-reviewer"}},
                {"step_index": 3, "source": "lumi-reviewer", "type": "SYSTEM_MESSAGE", "content": "Review selesai tanpa verdict."},
            ])
            res_missing = run_stop(tr_missing, st_norm_d)
            assert res_missing.get("decision") == "continue" and "Verdict Gate" in res_missing.get("reason", ""), (
                f"Expected fail-closed continue on missing verdict: {res_missing}"
            )

            # (b) High/Ultra mode with 1 PASS -> continue; with 2 separate PASS -> allow
            tr_1pass = write_stop_tr("tr_1pass.jsonl", [
                {"step_index": 0, "source": "USER_EXPLICIT", "type": "USER_INPUT", "content": "fix"},
                {"step_index": 1, "tool": "invoke_subagent", "args": {"TypeName": "lumi-builder"}},
                {"step_index": 2, "tool": "invoke_subagent", "args": {"TypeName": "lumi-reviewer"}},
                {"step_index": 3, "source": "lumi-reviewer-1", "type": "SYSTEM_MESSAGE", "content": "VERDICT: PASS"},
            ])
            res_h1 = run_stop(tr_1pass, st_high_d)
            assert res_h1.get("decision") == "continue" and "1/2" in res_h1.get("reason", ""), (
                f"Expected continue for 1/2 PASS in high mode: {res_h1}"
            )
            res_u1 = run_stop(tr_1pass, st_ultra_d)
            assert res_u1.get("decision") == "continue" and "1/2" in res_u1.get("reason", ""), (
                f"Expected continue for 1/2 PASS in ultra mode: {res_u1}"
            )

            tr_2pass = write_stop_tr("tr_2pass.jsonl", [
                {"step_index": 0, "source": "USER_EXPLICIT", "type": "USER_INPUT", "content": "fix"},
                {"step_index": 1, "tool": "invoke_subagent", "args": {"TypeName": "lumi-builder"}},
                {"step_index": 2, "tool": "invoke_subagent", "args": {"TypeName": "lumi-reviewer"}},
                {"step_index": 3, "source": "lumi-reviewer-1", "type": "SYSTEM_MESSAGE", "content": "VERDICT: PASS"},
                {"step_index": 4, "source": "lumi-reviewer-2", "type": "SYSTEM_MESSAGE", "content": "VERDICT: PASS"},
            ])
            assert run_stop(tr_2pass, st_high_d).get("decision") == "allow"
            assert run_stop(tr_2pass, st_ultra_d).get("decision") == "allow"

            # (c) ^BLOCKED: anchor & negative phrasing rejection
            for fake_blk in (
                "Tidak ada kondisi BLOCKED: ditemukan",
                "BLOCKED:\n- tidak ada",
                "BLOCKED: tidak ada",
            ):
                tr_fake_blk = write_stop_tr("tr_fake_blk.jsonl", [
                    {"step_index": 0, "source": "USER_EXPLICIT", "type": "USER_INPUT", "content": "fix"},
                    {"step_index": 1, "tool": "invoke_subagent", "args": {"TypeName": "lumi-builder"}},
                    {"step_index": 2, "source": "lumi-builder", "type": "SYSTEM_MESSAGE", "content": fake_blk},
                ])
                res_fb = run_stop(tr_fake_blk, st_norm_d)
                assert res_fb.get("decision") == "continue", f"Fake BLOCKED bypassed gate ({fake_blk!r}): {res_fb}"

            tr_real_blk = write_stop_tr("tr_real_blk.jsonl", [
                {"step_index": 0, "source": "USER_EXPLICIT", "type": "USER_INPUT", "content": "fix"},
                {"step_index": 1, "tool": "invoke_subagent", "args": {"TypeName": "lumi-builder"}},
                {"step_index": 2, "source": "lumi-builder", "type": "SYSTEM_MESSAGE", "content": "HASIL:\n- gagal\nBLOCKED: butuh izin"},
            ])
            assert run_stop(tr_real_blk, st_norm_d).get("decision") == "allow"

            # (d) Artifact path traversal blocked for orchestrator
            art_dir = tmp / "artifacts"
            art_dir.mkdir(parents=True, exist_ok=True)
            for tname_tool in ("write_file", "edit_file"):
                for trav_p in (
                    "/tmp/fake/.gemini/antigravity/brain/../../../etc/passwd",
                    f"{art_dir}/../../../src/app.py",
                ):
                    res_trav = handle_pre_tool_use(
                        {
                            "artifactDirectoryPath": str(art_dir),
                            "toolCall": {"name": tname_tool, "args": {"Path": trav_p}},
                        },
                        st_norm_d,
                        "orchestrator",
                    )
                    assert res_trav.get("decision") == "deny", f"Traversal allowed on {trav_p}: {res_trav}"

            res_art_ok = handle_pre_tool_use(
                {
                    "artifactDirectoryPath": str(art_dir),
                    "toolCall": {"name": "write_file", "args": {"Path": str(art_dir / "plan.md")}},
                },
                st_norm_d,
                "orchestrator",
            )
            assert res_art_ok.get("decision") == "allow"

            # (e) Orchestrator allowed to run lumi_ctl.py control subcommands
            for ctl_sub in ("medium", "status", "off"):
                res_ctl = handle_pre_tool_use(
                    {
                        "toolCall": {
                            "name": "run_command",
                            "args": {"CommandLine": f"python3 ~/.gemini/config/plugins/lumitome/scripts/lumi_ctl.py {ctl_sub}"},
                        }
                    },
                    st_norm_d,
                    "orchestrator",
                )
                assert res_ctl.get("decision") == "allow", f"lumi_ctl.py {ctl_sub} denied: {res_ctl}"
        finally:
            if old_pd27 is not None:
                os.environ["PLUGIN_DATA"] = old_pd27
            else:
                os.environ.pop("PLUGIN_DATA", None)

        # Test #28: skill_router.py YAML Multiline & Path Glob
        repo_root_p = plugins_parent.parent
        router_py = repo_root_p / "router" / "skill_router.py"
        catalog_md = repo_root_p / "router" / "CATALOG.md"
        if router_py.is_file():
            import importlib.util
            r_spec = importlib.util.spec_from_file_location("agikit_skill_router_mod", router_py)
            assert r_spec and r_spec.loader
            r_mod = importlib.util.module_from_spec(r_spec)
            r_spec.loader.exec_module(r_mod)

            meta_fold, _ = r_mod.parse_frontmatter(
                "\ufeff---\nname: d1\ndescription: >-\n  line one\n  line two\n---\nbody\n"
            )
            assert meta_fold.get("description") == "line one line two", f"Bad folded YAML: {meta_fold}"

            meta_pipe, _ = r_mod.parse_frontmatter(
                "---\nname: d2\ndescription: |\n  pipe one\n  pipe two\n---\nbody\n"
            )
            assert meta_pipe.get("description") == "pipe one pipe two", f"Bad pipe YAML: {meta_pipe}"

            sr_plugins_dir = tmp / "my-plugins"
            (sr_plugins_dir / "demo_plug" / "skills" / "demo").mkdir(parents=True)
            (sr_plugins_dir / "demo_plug" / "skills" / "demo" / "SKILL.md").write_text(
                "---\nname: demo\ndescription: >-\n  demo folded description\n---\nbody\n",
                encoding="utf-8",
            )
            sr_obj = r_mod.SkillRouter(sr_plugins_dir)
            assert len(sr_obj.skills) == 1 and sr_obj.skills[0]["name"] == "demo", (
                f"SkillRouter failed on my-plugins: {sr_obj.skills}"
            )
            assert sr_obj.skills[0]["description"] == "demo folded description"

            sr_flat_dir = tmp / "flat-plugins"
            (sr_flat_dir / "flat_demo").mkdir(parents=True)
            (sr_flat_dir / "flat_demo" / "SKILL.md").write_text(
                "---\nname: flat_demo\ndescription: flat description\n---\nbody\n",
                encoding="utf-8",
            )
            sr_flat = r_mod.SkillRouter(sr_flat_dir)
            assert len(sr_flat.skills) == 1 and sr_flat.skills[0]["name"] == "flat_demo", (
                f"SkillRouter failed on flat-plugins: {sr_flat.skills}"
            )

        if catalog_md.is_file():
            for line in catalog_md.read_text(encoding="utf-8").splitlines():
                if line.startswith("| `"):
                    cols = [c.strip() for c in line.split("|")[1:-1]]
                    assert len(cols) >= 3, f"Malformed CATALOG.md row: {line}"
                    assert cols[2] not in ("", ">-", ">", "|-", "|"), f"Empty/unparsed CATALOG.md desc: {line}"

        # Test #29: Layer A Daemon Guard (Anti-LogProgress #208954) & Proteksi #2 Dual-Reviewer Contract
        from lumi_hook import detect_unbounded_daemon_command

        daemon_positives = (
            "tail -f app.log",
            "tail -F app.log",
            "tail --follow app.log",
            "tail --follow=name app.log",
            "tail -n 100 -f app.log",
            "npm run dev",
            "pnpm dev",
            "pnpm run dev",
            "yarn dev",
            "bun run dev",
            "bun dev",
            "vite",
            "vite --port 5173",
            "npx vite",
            "next dev",
            "nuxt dev",
            "astro dev",
            "remix dev",
            "nodemon server.js",
            "watchexec -e py pytest",
            "cargo watch -x test",
            "ptw",
            "pytest-watch",
            "pytest --watch",
            "pytest -f",
            "pytest --looponfail",
            "vitest --watch",
            "jest --watch",
            "jest --watchAll",
            "docker compose up",
            "docker-compose up",
            "cd web && vite",
            "PORT=3000 npm run dev",
            "timeout 0 npm run dev",
            'bash -c "tail -f x.log"',
            "tail -f x.log # --help",
            "exec tail -f x.log",
            "exec -a mytail -c -l tail -f x.log",
            "bash -c 'tail -f x.log' --help",
        )
        for d_cmd in daemon_positives:
            d_reason = detect_unbounded_daemon_command(d_cmd)
            assert d_reason is not None and d_reason.strip(), f"Daemon command NOT blocked: {d_cmd!r}"

        daemon_negatives = (
            "timeout 10 npm run dev",
            "timeout -k 5 30s vite",
            "timeout --signal=TERM 5s tail -f app.log",
            'rg "npm run dev"',
            'grep "tail -f"',
            'echo "vite"',
            'git commit -m "fix npm run dev"',
            'git commit -m "fix; tail -f && vite"',
            "npm run dev --help",
            "vite --version",
            "vitest --once",
            "vitest --run",
            "vitest --watch=false",
            "jest --watchAll=false",
            "vitest run",
            "vite build",
            "npx vite build",
            "vite preview --help",
            "next build",
            "docker compose up -d",
            "docker compose up --detach",
            "tail -n 20 app.log",
            "pytest -rf",
            "pytest --ff",
            "cargo test",
            "bash --help -c 'tail -f x.log'",
        )
        for ok_cmd in daemon_negatives:
            d_reason = detect_unbounded_daemon_command(ok_cmd)
            assert d_reason is None, f"False positive daemon block on {ok_cmd!r}: {d_reason}"

        # Session & IsDaemon Matrix across orchestrator, subagent, swarm, and enabled=False
        st_on_m = {"enabled": True, "mode": "normal", "flow": "serial", "conv_injected": {}}
        st_off_m = {"enabled": False, "mode": "normal", "flow": "serial", "conv_injected": {}}
        for sess_name, st_cfg in (
            ("orchestrator", st_on_m),
            ("subagent", st_on_m),
            ("swarm", st_on_m),
            ("orchestrator", st_off_m),
        ):
            for bad_daemon_cmd in ("tail -f app.log", "npm run dev"):
                res_blk = handle_pre_tool_use(
                    {"toolCall": {"name": "run_command", "args": {"CommandLine": bad_daemon_cmd}}},
                    st_cfg,
                    sess_name,
                )
                assert res_blk.get("decision") == "deny" and "Daemon Guard" in res_blk.get("reason", ""), (
                    f"Daemon Guard bypassed for session={sess_name} enabled={st_cfg['enabled']} cmd={bad_daemon_cmd!r}: {res_blk}"
                )

        for is_d_val in (True, "true", "TRUE"):
            for d_args in (
                {"CommandLine": "python3 -m http.server 8000", "IsDaemon": is_d_val},
                {"CommandLine": "timeout 10 npm run dev", "IsDaemon": is_d_val},
            ):
                res_id = handle_pre_tool_use(
                    {"toolCall": {"name": "run_command", "args": d_args}},
                    st_on_m,
                    "subagent",
                )
                assert res_id.get("decision") == "deny" and "LogProgress (#208954)" in res_id.get("reason", ""), (
                    f"IsDaemon={is_d_val!r} allowed on {d_args}: {res_id}"
                )

        res_tail_ok = handle_pre_tool_use(
            {"toolCall": {"name": "run_command", "args": {"CommandLine": "tail -n 20 app.log"}}},
            st_on_m,
            "orchestrator",
        )
        assert res_tail_ok.get("decision") == "allow", f"tail -n 20 denied for orchestrator: {res_tail_ok}"

        # Anti-ReDoS O(N) benchmark at N=20000 spaces (>= 7 probes < 0.05s each)
        sp20k = " " * 20000
        redos_probes = (
            ("tail" + sp20k + " -f app.log", True),
            ("vite" + sp20k + " --port 5173", True),
            ("npm" + sp20k + " run dev", True),
            ("pytest" + sp20k + " --watch", True),
            ("docker" + sp20k + " compose up", True),
            ("tail" + sp20k + " -n 20 app.log", False),
            ("vite" + sp20k + " build", False),
            ("pytest" + sp20k + " -rf", False),
            ("docker" + sp20k + " compose up -d", False),
            ("tail -" + "f" * 20000 + "!", False),
            ("docker compose up -" + "d" * 20000 + "!", True),
        )
        for probe_cmd, should_block in redos_probes:
            t0 = time.perf_counter()
            got = detect_unbounded_daemon_command(probe_cmd)
            dt = time.perf_counter() - t0
            assert (got is not None) is should_block, f"Unexpected ReDoS probe result for {probe_cmd[:30]!r}: {got}"
            assert dt < 0.05, f"Daemon Guard ReDoS O(N) violation ({dt:.4f}s) on {probe_cmd[:30]!r}"

        # Proteksi #2 contracts: MODES["high"/"ultra"], lumi-reviewer.md, and AGENTS.md <= 3584 bytes
        assert "[Reviewer-Spec]" in MODES["high"]["rigor"]
        assert "[Reviewer-Standards]" in MODES["high"]["rigor"]
        assert "tanpa rerun test suite penuh" in MODES["high"]["rigor"]
        assert "[Reviewer-Spec & Adversarial]" in MODES["ultra"]["rigor"]
        assert "[Reviewer-Standards & Security]" in MODES["ultra"]["rigor"]
        assert "tanpa rerun test suite penuh" in MODES["ultra"]["rigor"]

        reviewer_md = (plugin_root / "agents" / "lumi-reviewer.md").read_text(encoding="utf-8")
        assert "[Reviewer-Spec]" in reviewer_md and "[Reviewer-Standards]" in reviewer_md
        assert "DILARANG" in reviewer_md and "double-run" in reviewer_md

        agents_bytes = (plugin_root / "rules" / "AGENTS.md").read_bytes()
        assert len(agents_bytes) <= 3584, f"AGENTS.md exceeds 3584 bytes: {len(agents_bytes)}"
        agents_text = agents_bytes.decode("utf-8")
        assert "tanpa rerun test" in agents_text and "satu-satunya runner test independen" in agents_text

    print("SELF_TEST_OK")
    return 0


def format_status(state: dict) -> str:
    enabled = bool(state.get("enabled", True))
    mode_key = state.get("mode", "normal")
    if mode_key not in MODES:
        mode_key = "normal"
    flow = state.get("flow", "serial")
    if flow not in ("serial", "paralel"):
        flow = "serial"
    cfg = MODES[mode_key]
    status_str = "ON" if enabled else "OFF"
    m_think = resolve_role_model(mode_key, "lumi-thinking")
    m_search = resolve_role_model(mode_key, "lumi-search")
    m_build = resolve_role_model(mode_key, "lumi-builder")
    m_review = resolve_role_model(mode_key, "lumi-reviewer")
    return (
        f"[{cfg['label']}] status={status_str} | mode={mode_key} | flow={flow}\n"
        f"Models: lumi-thinking={m_think}, lumi-search={m_search}, "
        f"lumi-builder={m_build}, lumi-reviewer={m_review}"
    )


def main(argv: list[str]) -> int:
    if len(argv) >= 2 and argv[1] == "--self-test":
        return run_self_test()
    if len(argv) >= 2 and argv[1] == "review-packet":
        ws = argv[2] if len(argv) >= 3 else os.getcwd()
        print(build_review_packet(ws))
        return 0
    if len(argv) >= 2 and argv[1] == "digest":
        max_b = 8192
        file_arg = None
        args_iter = iter(argv[2:])
        for arg in args_iter:
            if arg == "--max-bytes":
                try:
                    max_b = int(next(args_iter))
                except (StopIteration, ValueError):
                    pass
            elif not file_arg:
                file_arg = arg

        if file_arg and file_arg != "-":
            fp = Path(file_arg)
            if not fp.is_file():
                print(f"Error: file not found: {file_arg}", file=sys.stderr)
                return 1
            text_content = fp.read_text(encoding="utf-8", errors="replace")
        elif file_arg == "-":
            text_content = sys.stdin.read()
        else:
            text_content = sys.stdin.read()

        print(digest_text(text_content, max_bytes=max_b))
        return 0

    state = load_state()
    cmd = argv[1].lower() if len(argv) >= 2 else "status"

    if cmd in MODES:
        state["mode"] = cmd
        state["enabled"] = True
        save_state(state)
    elif cmd == "on":
        state["enabled"] = True
        save_state(state)
    elif cmd == "off":
        state["enabled"] = False
        save_state(state)
    elif cmd in ("serial", "paralel", "parallel"):
        state["flow"] = "paralel" if "paral" in cmd else "serial"
        save_state(state)
    elif cmd == "status":
        if not get_state_path().exists():
            save_state(state)
    else:
        print(
            "Usage: lumi_ctl.py [status|low|normal|medium|high|ultra|on|off|serial|paralel|review-packet [ws]|digest [--max-bytes N] [file|-]|--self-test]",
            file=sys.stderr,
        )
        return 2

    print(format_status(state))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
