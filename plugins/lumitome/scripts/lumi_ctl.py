#!/usr/bin/env python3
"""Lumitome Agentic Modes controller, review-packet generator, & self-test suite."""

import json
import os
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
            "Reviewer kelas Carbon (`pro`) WAJIB 2 sumbu paralel: `[Reviewer-Standards]` (lint/safety/konvensi) "
            "|| `[Reviewer-Spec]` (kesetiaan terhadap acceptance criteria)."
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
            "`[Reviewer-Standards & Security]` || `[Reviewer-Spec & Adversarial]`, wajib verifikasi independen."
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

    status_out = _git(["status", "--short"]) or "(clean / non-git)"
    staged_stat = _git(["diff", "--cached", "--stat"])
    diff_stat = _git(["diff", "--stat"]) or "(no unstaged diff)"
    diff_raw = _git(["diff"])
    diff_lines = diff_raw.splitlines() if diff_raw else []
    if len(diff_lines) > 300 or len(diff_raw.encode("utf-8")) > 8192:
        diff_body = digest_text(diff_raw, max_bytes=8192)
    else:
        diff_body = "\n".join(diff_lines) or "(empty)"

    staged_section = f"## Staged Diff (--cached --stat)\n```text\n{staged_stat}\n```\n\n" if staged_stat else ""

    return (
        f"# Context-Stripped Reviewer Packet\n"
        f"Workspace: `{ws}`\n\n"
        f"## Runtime Witness\n```json\n{json.dumps(witness, indent=2)}\n```\n\n"
        f"## git status --short\n```text\n{status_out}\n```\n\n"
        f"{staged_section}"
        f"## git diff --stat\n```text\n{diff_stat}\n```\n\n"
        f"## git diff (digest / bounded)\n```diff\n{diff_body}\n```\n"
    )


def run_self_test() -> int:
    import tempfile
    import subprocess
    import threading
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

    print("SELF_TEST_OK")
    return 0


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
            "Usage: lumi_ctl.py [status|low|normal|medium|high|ultra|on|off|serial|paralel|review-packet [ws]|--self-test]",
            file=sys.stderr,
        )
        return 2

    print(format_status(state))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
