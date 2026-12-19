#!/usr/bin/env python3
"""Lumitome self-test suite (Tests #1-#38)."""

import io
import json
import os
import shutil
import stat
import subprocess
import sys
import tarfile
import tempfile
import threading
import time
import zipfile
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from lumi_ctl import (
    MODES,
    _atomic_write_json,
    _resolve_plugin_data_dir,
    build_review_packet,
    digest_text,
    format_status,
    infer_reviewer_axis,
    load_state,
    load_witness,
    resolve_role_model,
    workspace_hash,
)


def run_self_test() -> int:
    plugin_root = Path(__file__).resolve().parent.parent
    hook_path = plugin_root / "hooks" / "lumi_hook.py"
    shim_path = plugin_root / "scripts" / "codemem_shim.py"
    lumi_ctl_path = plugin_root / "scripts" / "lumi_ctl.py"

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

        # 3. Verify all 5 modes via PreInvocation switch + role model mappings (v2.7)
        expected = {
            "low": (
                "Gemini Helium (High)",
                "Gemini Helium (Low)",
                "Gemini Helium (Medium)",
                "Gemini Neon (Medium)",
                "Gemini Neon (Medium)",
            ),
            "normal": (
                "Gemini Neon (Medium)",
                "Gemini Helium (Medium)",
                "Gemini Helium (High)",
                "Gemini Neon (High)",
                "Gemini Neon (High)",
            ),
            "medium": (
                "Gemini Neon (High)",
                "Gemini Helium (Medium)",
                "Gemini Neon (High)",
                "Gemini Neon (XHigh)",
                "Gemini Neon (High)",
            ),
            "high": (
                "Gemini Carbon (Medium)",
                "Gemini Helium (Medium)",
                "Gemini Neon (High)",
                "Gemini Carbon (Medium)",
                "Gemini Carbon (Medium)",
            ),
            "ultra": (
                "Gemini Carbon (High)",
                "Gemini Helium (Medium)",
                "Gemini Neon (XHigh)",
                "Gemini Carbon (High)",
                "Gemini Carbon (High)",
            ),
        }
        for m, (t_m, s_m, b_m, r_m, c_m) in expected.items():
            parent_m = "Gemini Neon (Medium)" if m == "ultra" else "Gemini Carbon (Medium)"
            res = call_hook({
                "hookEventName": "PreInvocation",
                "conversationId": "conv-1",
                "transcriptPath": str(orch_transcript),
                "modelName": parent_m,
                "lastUserInput": f"/lumitome-{m}",
            })
            assert "injectSteps" in res and len(res["injectSteps"]) == 1, f"PreInvocation failed for {m}: {res}"
            assert resolve_role_model(m, "lumi-thinking") == t_m
            assert resolve_role_model(m, "lumi-search") == s_m
            assert resolve_role_model(m, "lumi-builder", parent_m) == b_m
            assert resolve_role_model(m, "lumi-reviewer") == r_m
            assert resolve_role_model(m, "agikit-design-critic") == c_m

        assert resolve_role_model("high", "lumi-reviewer", axis="spec") == "Gemini Neon (High)"
        assert resolve_role_model("high", "lumi-reviewer", axis="standards") == "Gemini Carbon (Medium)"
        assert resolve_role_model("high", "lumi-reviewer", axis="") == "Gemini Carbon (Medium)"
        for pm_ultra in ("Gemini Carbon (Medium)", "Gemini Neon (Medium)", "Gemini Neon (High)", "Gemini Neon (ExtraHigh)", ""):
            assert resolve_role_model("ultra", "lumi-builder", pm_ultra) == "Gemini Neon (XHigh)"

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

        # 5. PreToolUse invoke_subagent Model auto-overwrite (v2.7)
        res_sub_ow = call_hook({
            "hookEventName": "PreToolUse",
            "conversationId": "conv-2",
            "transcriptPath": str(orch_transcript),
            "modelName": "Gemini Carbon (Medium)",
            "toolCall": {
                "id": "3",
                "name": "invoke_subagent",
                "args": {"TypeName": "lumi-thinking", "Role": "Architect", "Prompt": "Plan", "Model": "Gemini Neon (High)"},
            },
        })
        assert res_sub_ow.get("decision") == "allow" and res_sub_ow.get("overwrite") == {"Model": "Gemini Carbon (Medium)"}

        for tc_id, tname, role_s, prompt_s, given_m, exp_m in (
            ("3b", "lumi-reviewer", "[Reviewer-Spec] Audit acceptance", "Check tests", "Gemini Carbon (Medium)", "Gemini Neon (High)"),
            ("3c", "lumi-reviewer", "[Reviewer-Standards] Audit diff", "Check hygiene", "Gemini Neon (High)", "Gemini Carbon (Medium)"),
            ("3d", "lumi-reviewer", "Reviewer", "Cek spec dan standards", "Gemini Neon (High)", "Gemini Carbon (Medium)"),
            ("3e", "agikit-design-critic", "[Design Critic]", "Audit UI", "Gemini Neon (High)", "Gemini Carbon (Medium)"),
        ):
            res_ow = call_hook({
                "hookEventName": "PreToolUse",
                "conversationId": "conv-2",
                "transcriptPath": str(orch_transcript),
                "modelName": "Gemini Carbon (Medium)",
                "toolCall": {
                    "id": tc_id,
                    "name": "invoke_subagent",
                    "args": {"TypeName": tname, "Role": role_s, "Prompt": prompt_s, "Model": given_m},
                },
            })
            assert res_ow.get("decision") == "allow" and res_ow.get("overwrite") == {"Model": exp_m}, (
                f"Expected overwrite to {exp_m} for {tc_id}, got: {res_ow}"
            )

        call_hook({
            "hookEventName": "PreInvocation",
            "conversationId": "conv-ultra-ow",
            "transcriptPath": str(orch_transcript),
            "modelName": "Gemini Neon (Medium)",
            "lastUserInput": "/lumitome-ultra",
        })
        res_ultra_b = call_hook({
            "hookEventName": "PreToolUse",
            "conversationId": "conv-ultra-ow",
            "transcriptPath": str(orch_transcript),
            "modelName": "Gemini Neon (Medium)",
            "toolCall": {
                "id": "3f",
                "name": "invoke_subagent",
                "args": {"TypeName": "lumi-builder", "Role": "[Builder]", "Prompt": "Implement", "Model": "inherit"},
            },
        })
        assert res_ultra_b.get("decision") == "allow" and res_ultra_b.get("overwrite") == {"Model": "Gemini Neon (XHigh)"}, (
            f"Ultra builder anti-downgrade failed: {res_ultra_b}"
        )
        call_hook({
            "hookEventName": "PreInvocation",
            "conversationId": "conv-2-restore",
            "transcriptPath": str(orch_transcript),
            "modelName": "Gemini Carbon (Medium)",
            "lastUserInput": "/lumitome-high",
        })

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

        # 8. codemem_shim.py sandboxed opt-out, missing-binary fallback, and default-ON _is_enabled
        shim_in = (
            json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}})
            + "\n"
            + json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
            + "\n"
        )
        shim8_sandbox = tmp / "shim8_sandbox"
        shim8_sandbox.mkdir(parents=True, exist_ok=True)
        shim8_sb = shim8_sandbox / "codemem_shim.py"
        shutil.copy2(shim_path, shim8_sb)
        shim8_home = tmp / "shim8_empty_home"
        shim8_home.mkdir(parents=True, exist_ok=True)
        env_codemem_base = {
            "PATH": "",
            "HOME": str(shim8_home),
            "USERPROFILE": str(shim8_home),
            "PLUGIN_DATA": str(tmp / "shim8_empty_pd"),
            "SYSTEMROOT": os.environ.get("SYSTEMROOT", ""),
        }
        # (a) Explicit opt-out LUMI_CODEMEM=0 -> tools == []
        env_cm_off = dict(env_codemem_base, LUMI_CODEMEM="0")
        shim_off_proc = subprocess.run(
            [sys.executable, str(shim8_sb), "/nonexistent/codebase-memory-mcp"],
            input=shim_in,
            text=True,
            capture_output=True,
            cwd=str(ws),
            env=env_cm_off,
            timeout=5,
            check=True,
        )
        shim_off_lines = [json.loads(l) for l in shim_off_proc.stdout.strip().splitlines() if l.strip()]
        assert len(shim_off_lines) == 2 and shim_off_lines[1]["result"]["tools"] == [], (
            f"Expected noop tools=[] for LUMI_CODEMEM=0: {shim_off_lines}"
        )
        # (b) Missing binary (default LUMI_CODEMEM unset) -> tools == []
        shim_miss_proc = subprocess.run(
            [sys.executable, str(shim8_sb), "/nonexistent/codebase-memory-mcp"],
            input=shim_in,
            text=True,
            capture_output=True,
            cwd=str(ws),
            env=env_codemem_base,
            timeout=5,
            check=True,
        )
        shim_miss_lines = [json.loads(l) for l in shim_miss_proc.stdout.strip().splitlines() if l.strip()]
        assert len(shim_miss_lines) == 2 and shim_miss_lines[1]["result"]["tools"] == [], (
            f"Expected noop tools=[] for missing binary: {shim_miss_lines}"
        )
        # (c) Default-ON: empty env flag with existing binary file -> _is_enabled is True
        import codemem_shim as _cm_mod
        dummy_cm_bin = shim8_sandbox / "dummy-codemem"
        dummy_cm_bin.write_bytes(b"#!/bin/sh\nexit 0\n")
        assert _cm_mod._is_enabled("", str(dummy_cm_bin)) is True
        assert _cm_mod._is_enabled("0", str(dummy_cm_bin)) is False
        assert _cm_mod._is_enabled("", str(shim8_sandbox / "missing-codemem")) is False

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

        # Test #14: PreInvocation invocationNum parsing & State-Delta Dedup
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

            # invocationNum=0 with /lumitome-high writes state.json & injects
            payload_inv0_high = dict(payload1, invocationNum=0, lastUserInput="/lumitome-high")
            sys.stdin = StringIO(json.dumps(payload_inv0_high))
            sys.stdout = StringIO()
            hook_main()
            out_inv0 = sys.stdout.getvalue()
            sys.stdout = old_stdout
            res_inv0 = json.loads(out_inv0.strip() or "{}")
            assert "injectSteps" in res_inv0
            assert (sub_pd1 / "state.json").is_file()
            st_data = json.loads((sub_pd1 / "state.json").read_text(encoding="utf-8"))
            assert st_data.get("mode") == "high"
            mtime_before = (sub_pd1 / "state.json").stat().st_mtime_ns

            # invocationNum=1 with same /lumitome-high deduplicates -> {} without rewriting state.json
            time.sleep(0.01)
            payload_inv1_high = dict(payload1, invocationNum=1, lastUserInput="/lumitome-high")
            sys.stdin = StringIO(json.dumps(payload_inv1_high))
            sys.stdout = StringIO()
            hook_main()
            out_inv1 = sys.stdout.getvalue()
            sys.stdout = old_stdout
            assert json.loads(out_inv1.strip() or "{}") == {}, f"Expected deduped {{}}, got {out_inv1}"
            assert (sub_pd1 / "state.json").stat().st_mtime_ns == mtime_before, "state.json rewritten on mid-turn dedup"

            # invocationNum=2 with mid-turn /lumitome-off mutates enabled=False, saves state.json, returns [Lumitome OFF]
            payload_inv2_off = dict(payload1, invocationNum=2, lastUserInput="/lumitome-off")
            sys.stdin = StringIO(json.dumps(payload_inv2_off))
            sys.stdout = StringIO()
            hook_main()
            out_inv2 = sys.stdout.getvalue()
            sys.stdout = old_stdout
            res_inv2 = json.loads(out_inv2.strip() or "{}")
            assert "injectSteps" in res_inv2
            assert "[Lumitome OFF]" in res_inv2["injectSteps"][0]["systemMessage"]["systemMessage"]
            st_off_data = json.loads((sub_pd1 / "state.json").read_text(encoding="utf-8"))
            assert st_off_data.get("enabled") is False

            # New conversation while enabled=False & lastUserInput="halo" -> {}
            payload_new_off = dict(payload1, invocationNum=0, conversationId="conv-new-off", lastUserInput="halo")
            sys.stdin = StringIO(json.dumps(payload_new_off))
            sys.stdout = StringIO()
            hook_main()
            out_new_off = sys.stdout.getvalue()
            sys.stdout = old_stdout
            assert json.loads(out_new_off.strip() or "{}") == {}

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
            ".GIT/HOOKS/pre-commit",
            ".Git/Config",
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

        # Test #24: Rules Budget & Eggbot Validator (24,000-byte limit)
        plugins_parent = plugin_root.parent
        real_rules_total = sum(len(rf.read_bytes()) for rf in plugins_parent.glob("*/rules/*.md"))
        assert real_rules_total <= 24000, f"Total rules size {real_rules_total} exceeds 24000"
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
            assert inst_mod.RULES_FAIL_BYTES == 24000, f"Expected RULES_FAIL_BYTES == 24000, got {inst_mod.RULES_FAIL_BYTES}"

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

            (rb_dir / "other" / "rules" / "EXTRA.md").write_bytes(b"b" * 23500)
            ok_24k, tot_24k, _ = inst_mod.verify_rules_budget(rb_dir)
            assert ok_24k and tot_24k == 24000, f"Expected 24000 to pass, got ok={ok_24k} tot={tot_24k}"

            (rb_dir / "other" / "rules" / "EXTRA.md").write_bytes(b"b" * 23501)
            ok_24k_over, tot_24k_over, _ = inst_mod.verify_rules_budget(rb_dir)
            assert not ok_24k_over and tot_24k_over == 24001, f"Expected 24001 to fail"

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

        # Test #25: CLI Subcommands End-to-End & Mock Profile Sandbox Isolation
        cli_home = tmp / "cli_home"
        cli_home.mkdir(parents=True, exist_ok=True)
        cli_env = dict(os.environ)
        cli_env["HOME"] = str(cli_home)
        cli_env["USERPROFILE"] = str(cli_home)
        cli_env.pop("PLUGIN_DATA", None)
        cli_state_file = cli_home / ".gemini" / "antigravity" / "plugin_data" / "lumitome" / "state.json"

        def run_cli(script_file: Path, *cli_args: str) -> tuple[str, dict]:
            proc = subprocess.run(
                [sys.executable, "-B", str(script_file), *cli_args],
                text=True,
                capture_output=True,
                env=cli_env,
                check=True,
            )
            assert proc.stdout.strip(), f"Empty output for lumi_ctl.py {' '.join(cli_args)}"
            st = json.loads(cli_state_file.read_text(encoding="utf-8"))
            return proc.stdout, st

        out_noarg, st_noarg = run_cli(lumi_ctl_path)
        assert st_noarg["mode"] == "normal" and st_noarg["enabled"] is True and "Lumitome Normal" in out_noarg
        out_st, st_st = run_cli(lumi_ctl_path, "status")
        assert st_st["mode"] == "normal" and "status=ON" in out_st
        _, st_high = run_cli(lumi_ctl_path, "high")
        assert st_high["mode"] == "high" and st_high["enabled"] is True
        _, st_par = run_cli(lumi_ctl_path, "paralel")
        assert st_par["flow"] == "paralel"
        out_off, st_off = run_cli(lumi_ctl_path, "off")
        assert st_off["enabled"] is False and "status=OFF" in out_off
        _, st_on = run_cli(lumi_ctl_path, "on")
        assert st_on["enabled"] is True
        _, st_norm = run_cli(lumi_ctl_path, "normal")
        assert st_norm["mode"] == "normal"
        _, st_ser = run_cli(lumi_ctl_path, "serial")
        assert st_ser["flow"] == "serial"
        _, st_par2 = run_cli(lumi_ctl_path, "parallel")
        assert st_par2["flow"] == "paralel"

        # Stage lumi_ctl.py into mock profile and assert sandbox HOME isolation (never recursive --self-test)
        mock_acct = tmp / "mock_acct"
        staged_p1 = mock_acct / ".antigravity-accounts" / "profiles" / "p1"
        staged_ctl = staged_p1 / ".gemini" / "config" / "plugins" / "lumitome" / "scripts" / "lumi_ctl.py"
        staged_ctl.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(lumi_ctl_path, staged_ctl)
        p1_state_file = staged_p1 / ".gemini" / "antigravity" / "plugin_data" / "lumitome" / "state.json"

        _, st_p1_status = run_cli(staged_ctl, "status")
        assert st_p1_status["mode"] == "normal"
        _, st_p1_high = run_cli(staged_ctl, "high")
        assert st_p1_high["mode"] == "high" and st_p1_high["enabled"] is True
        _, st_p1_off = run_cli(staged_ctl, "off")
        assert st_p1_off["enabled"] is False
        assert not p1_state_file.exists(), f"Sandbox isolation violated: wrote {p1_state_file}"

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

        # Test #30: Cross-OS Venv & Path-Prefixed Verification Classifier + Anti-Forgery + Anti-ReDoS
        v30_pos = (
            (".venv/bin/python -m pytest", "test"),
            ('"/tmp/my proj/.venv/bin/python3.12" -Wignore -X dev -m unittest', "test"),
            (r".venv\Scripts\python.exe -m pytest", "test"),
            ('FOO="a b" .venv/bin/pytest -q', "test"),
            (".venv/bin/python3 -m py_compile app.py", "syntax"),
            ("./node_modules/.bin/vitest run", "test"),
            ("node ./scripts/design-loop.mjs", "test"),
            (".venv/bin/pytest a.py; .venv/bin/pytest b.py", "test"),
        )
        for cmd_p, tier_p in v30_pos:
            got_t = classify_verification_command(cmd_p)
            assert got_t == tier_p, f"Expected {tier_p!r} for {cmd_p!r}, got {got_t!r}"

        v30_neg = (
            '.venv/bin/python -c "import test_foo.py"',
            'python3 -c "import test_foo.py"',
            '".venv/bin/python -m pytest',
            "rg .venv/bin/python -m pytest",
            'node -e "" --test',
            'node -p "1" --check',
            ".venv/bin/pytest --help",
            ".venv/bin/pytest | cat",
            ".venv/bin/pytest; echo ok",
        )
        for cmd_n in v30_neg:
            got_n = classify_verification_command(cmd_n)
            assert got_n is None, f"Forgery allowed in Test #30 for {cmd_n!r}: {got_n!r}"

        t0_30 = time.perf_counter()
        res_30_redos = classify_verification_command('".venv/bin/python"' + " " * 20000 + " -c pass")
        dt_30 = time.perf_counter() - t0_30
        assert res_30_redos is None, f"Expected None on ReDoS -c probe, got {res_30_redos!r}"
        assert dt_30 < 0.05, f"Test #30 ReDoS violation ({dt_30:.4f}s)"

        from lumi_hook import _STRIP_QUOTED_ENV_PREFIX_RE
        t0_30_env = time.perf_counter()
        stripped_30 = _STRIP_QUOTED_ENV_PREFIX_RE.sub("", "A=" + '"x"' * 30 + "!")
        dt_30_env = time.perf_counter() - t0_30_env
        assert stripped_30.startswith("A=") and dt_30_env < 0.05, (
            f"Test #30 env-prefix ReDoS violation ({dt_30_env:.4f}s)"
        )

        # Test #31: Multi-Root Workspace Witness Isolation, Compound `cd`, Out-of-Root Scratch Ignore, & UTC Timestamp Isolation
        ws_a = tmp / "ws_a"
        ws_b = tmp / "ws_b"
        ws_a.mkdir(parents=True, exist_ok=True)
        ws_b.mkdir(parents=True, exist_ok=True)
        (ws_a / "a.py").write_text("x = 1\n", encoding="utf-8")
        (ws_b / "mod.py").write_text("y = 2\n", encoding="utf-8")

        old_pd31 = os.environ.get("PLUGIN_DATA")
        pd31 = tmp / "pd31"
        pd31.mkdir(parents=True, exist_ok=True)
        os.environ["PLUGIN_DATA"] = str(pd31)
        try:
            # Attest ws_a
            handle_post_tool_use({
                "hookEventName": "PostToolUse",
                "workspacePaths": [str(ws_a), str(ws_b)],
                "toolCall": {"name": "run_command", "args": {"CommandLine": f"cd {ws_a} && pytest"}},
            })
            assert load_witness(str(ws_a))["status"] == "ATTESTED"
            assert load_witness(str(ws_b)) is None

            # Editing out-of-root scratch file leaves both witnesses untouched
            handle_post_tool_use({
                "hookEventName": "PostToolUse",
                "workspacePaths": [str(ws_a), str(ws_b)],
                "toolCall": {"name": "edit_file", "args": {"Path": "/tmp/scratch_outside.py"}},
            })
            assert load_witness(str(ws_a))["status"] == "ATTESTED"
            assert load_witness(str(ws_b)) is None

            # Editing ws_b/mod.py (relative path with cwd=ws_b) marks only ws_b STALE
            handle_post_tool_use({
                "hookEventName": "PostToolUse",
                "workspacePaths": [str(ws_a), str(ws_b)],
                "cwd": str(ws_b),
                "toolCall": {"name": "edit_file", "args": {"Path": "mod.py"}},
            })
            assert load_witness(str(ws_a))["status"] == "ATTESTED"
            assert load_witness(str(ws_b))["status"] == "STALE"

            tr31 = tmp / "tr31.jsonl"
            tr31.write_text(
                "\n".join([
                    json.dumps({"step_index": 0, "source": "USER_EXPLICIT", "type": "USER_INPUT", "content": "work", "created_at": "2026-12-16T12:00:00.000Z"}),
                    json.dumps({"step_index": 1, "tool": "invoke_subagent", "args": {"TypeName": "lumi-builder"}}),
                    json.dumps({"step_index": 2, "tool": "invoke_subagent", "args": {"TypeName": "lumi-reviewer"}}),
                    json.dumps({"step_index": 3, "source": "lumi-reviewer", "type": "SYSTEM_MESSAGE", "content": "VERDICT: PASS"}),
                ]) + "\n",
                encoding="utf-8",
            )
            st31 = {"enabled": True, "mode": "normal", "flow": "serial", "conv_injected": {}}
            res_stop31 = handle_stop(
                {
                    "hookEventName": "Stop",
                    "conversationId": "conv-31",
                    "transcriptPath": str(tr31),
                    "workspacePaths": [str(ws_a), str(ws_b)],
                    "fullyIdle": True,
                    "continuationActive": False,
                    "terminationReason": "NO_TOOL_CALL",
                },
                st31,
                "orchestrator",
            )
            assert res_stop31.get("decision") == "continue" and res_stop31.get("reason", "").startswith("[Lumitome Witness Gate] [workspace: "), (
                f"Expected multi-root Witness Gate prefix, got: {res_stop31}"
            )

            # Same-second updatedAt ("...300000+00:00") after RFC3339 "Z" created_at ("...000Z") is enforced
            wb_data = load_witness(str(ws_b))
            wb_data["updatedAt"] = "2026-12-16T12:00:00.300000+00:00"
            _atomic_write_json(pd31 / "witness" / f"{workspace_hash(str(ws_b))}.json", wb_data)
            res_same_sec = handle_stop(
                {
                    "hookEventName": "Stop",
                    "conversationId": "conv-31b",
                    "transcriptPath": str(tr31),
                    "workspacePaths": [str(ws_a), str(ws_b)],
                    "fullyIdle": True,
                    "continuationActive": False,
                    "terminationReason": "NO_TOOL_CALL",
                },
                st31,
                "orchestrator",
            )
            assert res_same_sec.get("decision") == "continue", f"Same-second STALE witness not enforced: {res_same_sec}"

            # Older untouched-root STALE witness (updatedAt < created_at) is ignored
            wb_data["updatedAt"] = "2026-12-16T11:59:59.000000+00:00"
            _atomic_write_json(pd31 / "witness" / f"{workspace_hash(str(ws_b))}.json", wb_data)
            res_older = handle_stop(
                {
                    "hookEventName": "Stop",
                    "conversationId": "conv-31c",
                    "transcriptPath": str(tr31),
                    "workspacePaths": [str(ws_a), str(ws_b)],
                    "fullyIdle": True,
                    "continuationActive": False,
                    "terminationReason": "NO_TOOL_CALL",
                },
                st31,
                "orchestrator",
            )
            assert res_older.get("decision") == "allow", f"Older untouched-root STALE witness should be ignored: {res_older}"

            # Compound cd command attests both roots -> Stop allows
            handle_post_tool_use({
                "hookEventName": "PostToolUse",
                "workspacePaths": [str(ws_a), str(ws_b)],
                "toolCall": {"name": "run_command", "args": {"CommandLine": f"cd {ws_a} && pytest && cd {ws_b} && pytest"}},
            })
            assert load_witness(str(ws_a))["status"] == "ATTESTED"
            assert load_witness(str(ws_b))["status"] == "ATTESTED"
            res_both_ok = handle_stop(
                {
                    "hookEventName": "Stop",
                    "conversationId": "conv-31d",
                    "transcriptPath": str(tr31),
                    "workspacePaths": [str(ws_a), str(ws_b)],
                    "fullyIdle": True,
                    "continuationActive": False,
                    "terminationReason": "NO_TOOL_CALL",
                },
                st31,
                "orchestrator",
            )
            assert res_both_ok.get("decision") == "allow", f"Expected allow after compound cd attest: {res_both_ok}"
        finally:
            if old_pd31 is not None:
                os.environ["PLUGIN_DATA"] = old_pd31
            else:
                os.environ.pop("PLUGIN_DATA", None)

        # Test #32: Reverse Tail-Chunk Stop Reader & Multi-Byte UTF-8 Boundary Safety
        from lumi_hook import _read_last_turn_rows
        ws32 = tmp / "ws32"
        ws32.mkdir(parents=True, exist_ok=True)
        old_pd32 = os.environ.get("PLUGIN_DATA")
        os.environ["PLUGIN_DATA"] = env["PLUGIN_DATA"]
        try:
            handle_post_tool_use({
                "hookEventName": "PostToolUse",
                "workspacePaths": [str(ws32)],
                "toolCall": {"name": "run_command", "args": {"CommandLine": "pytest -q"}},
            })
            # Build > 260 KB transcript with 4-byte UTF-8 emojis straddling 65,536-byte boundaries from EOF
            tail_turn = [
                json.dumps({"step_index": 9001, "source": "USER_EXPLICIT", "type": "USER_INPUT", "content": "fix 🚀🔥"}, ensure_ascii=False),
                json.dumps({"step_index": 9002, "tool": "invoke_subagent", "args": {"TypeName": "lumi-builder"}}),
                json.dumps({"step_index": 9003, "tool": "invoke_subagent", "args": {"TypeName": "lumi-reviewer"}}),
                json.dumps({"step_index": 9004, "source": "lumi-reviewer-1", "type": "SYSTEM_MESSAGE", "content": "VERDICT: PASS"}),
                json.dumps({"step_index": 9005, "source": "lumi-reviewer-2", "type": "SYSTEM_MESSAGE", "content": "VERDICT: PASS"}),
            ]
            # Pad final USER_INPUT line or add a huge assistant note inside last turn so 65,536-byte boundary from EOF cuts inside a 4-byte emoji
            filler_unit = "🚀🔥" * 300  # 2400 bytes UTF-8 per line
            filler_rows = [json.dumps({"step_index": idx_f, "type": "GENERIC", "content": filler_unit}, ensure_ascii=False) for idx_f in range(120)]
            # Also put an emoji-dense line inside the last turn spanning > 70 KB so 65,536-byte chunk boundary splits a 4-byte UTF-8 char
            turn_boundary_line = json.dumps({"step_index": 9001.5, "type": "GENERIC", "content": "🚀🔥" * 9000}, ensure_ascii=False)
            all_32_rows = filler_rows + [tail_turn[0], turn_boundary_line] + tail_turn[1:]
            tr32 = tmp / "tr32_utf8.jsonl"
            tr32.write_text("\n".join(all_32_rows) + "\n", encoding="utf-8")
            assert tr32.stat().st_size > 260 * 1024

            t0_32 = time.perf_counter()
            rows_32, user_32 = _read_last_turn_rows(str(tr32))
            res_32 = handle_stop(
                {
                    "hookEventName": "Stop",
                    "conversationId": "conv-32",
                    "transcriptPath": str(tr32),
                    "workspacePaths": [str(ws32)],
                    "fullyIdle": True,
                    "continuationActive": False,
                    "terminationReason": "NO_TOOL_CALL",
                },
                {"enabled": True, "mode": "high", "flow": "paralel", "conv_injected": {}},
                "orchestrator",
            )
            dt_32 = time.perf_counter() - t0_32
            assert user_32 and "🚀🔥" in user_32.get("content", "")
            assert not any("\ufffd" in json.dumps(r, ensure_ascii=False) for r in rows_32), "UTF-8 replacement char corruption detected"
            assert res_32.get("decision") == "allow", f"Expected allow in Test #32, got: {res_32}"
            assert dt_32 < 0.05, f"Tail-chunk Stop reader too slow ({dt_32:.4f}s)"
            for ic_align in (65535, 65536, 65537, 65538):
                r_al, u_al = _read_last_turn_rows(str(tr32), initial_chunk=ic_align)
                assert u_al and "🚀🔥" in u_al.get("content", "")
                assert not any("\ufffd" in json.dumps(r, ensure_ascii=False) for r in r_al), (
                    f"UTF-8 corruption at initial_chunk={ic_align}"
                )

            # Regression test: Lumitome High multi-round continuation via send_message & read_file anti-pollution
            import collections
            from lumi_hook import _update_subagent_map_from_row
            b_uuid = "11111111-1111-1111-1111-111111111111"
            r1_uuid = "22222222-2222-2222-2222-222222222222"
            r2_uuid = "33333333-3333-3333-3333-333333333333"
            fake_read_uuid = "99999999-9999-9999-9999-999999999999"

            sm_rows = [
                {"step_index": 0, "source": "USER_EXPLICIT", "type": "USER_INPUT", "content": "implement and fix"},
                {"step_index": 1, "type": "PLANNER_RESPONSE", "tool_calls": [
                    {"name": "read_file", "args": {"Path": "notes.txt"}},
                    {"name": "invoke_subagent", "args": {"TypeName": "lumi-builder"}},
                ]},
                {"step_index": 2, "type": "GENERIC", "content": f'Created the following subagent:\n{{"conversationId": "{fake_read_uuid}"}}'},
                {"step_index": 3, "type": "GENERIC", "content": f'Created the following subagent:\n{{"conversationId": "{b_uuid}"}}'},
                {"step_index": 4, "type": "PLANNER_RESPONSE", "tool_calls": [
                    {"name": "invoke_subagent", "args": {"TypeName": "lumi-reviewer"}},
                    {"name": "invoke_subagent", "args": {"TypeName": "lumi-reviewer"}},
                ]},
                {"step_index": 5, "type": "GENERIC", "content": f'Created the following subagent:\n{{"conversationId": "{r1_uuid}"}}'},
                {"step_index": 6, "type": "GENERIC", "content": f'Created the following subagent:\n{{"conversationId": "{r2_uuid}"}}'},
                {"step_index": 7, "source": "SYSTEM", "type": "SYSTEM_MESSAGE", "content": f"sender={r1_uuid}\nVERDICT: PASS"},
                {"step_index": 8, "source": "SYSTEM", "type": "SYSTEM_MESSAGE", "content": f"sender={r2_uuid}\nVERDICT: FAIL"},
            ]
            # Verify read_file GENERIC output does NOT pollute conv_id_to_type
            q_chk = collections.deque()
            map_chk: dict[str, str] = {}
            for rw in sm_rows:
                _update_subagent_map_from_row(rw, q_chk, map_chk)
            assert fake_read_uuid not in map_chk, f"read_file polluted conv_id_to_type: {map_chk}"
            assert map_chk.get(b_uuid) == "lumi-builder"
            assert map_chk.get(r1_uuid) == "lumi-reviewer" and map_chk.get(r2_uuid) == "lumi-reviewer"

            tr_sm = tmp / "tr32_send_message.jsonl"
            tr_sm.write_text("\n".join(json.dumps(r) for r in sm_rows) + "\n", encoding="utf-8")
            st_high_32 = {"enabled": True, "mode": "high", "flow": "paralel", "conv_injected": {}}
            res_sm_fail = handle_stop(
                {
                    "hookEventName": "Stop",
                    "conversationId": "conv-sm",
                    "transcriptPath": str(tr_sm),
                    "workspacePaths": [str(ws32)],
                    "fullyIdle": True,
                    "continuationActive": False,
                    "terminationReason": "NO_TOOL_CALL",
                },
                st_high_32,
                "orchestrator",
            )
            assert res_sm_fail.get("decision") == "continue" and "[Lumitome Verdict Gate" in res_sm_fail.get("reason", ""), (
                f"Expected Verdict Gate on initial FAIL: {res_sm_fail}"
            )

            # Step 4: send_message to builder -> Done-Gate fires (proves last_builder_idx moved past old reviewers)
            sm_rows.append({"step_index": 9, "type": "PLANNER_RESPONSE", "tool_calls": [
                {"name": "send_message", "args": {"Recipient": b_uuid, "Message": "fix bug"}},
            ]})
            sm_rows.append({"step_index": 10, "source": "SYSTEM", "type": "SYSTEM_MESSAGE", "content": f"sender={b_uuid}\nHASIL: fixed"})
            tr_sm.write_text("\n".join(json.dumps(r) for r in sm_rows) + "\n", encoding="utf-8")
            res_sm_done = handle_stop(
                {
                    "hookEventName": "Stop",
                    "conversationId": "conv-sm",
                    "transcriptPath": str(tr_sm),
                    "workspacePaths": [str(ws32)],
                    "fullyIdle": True,
                    "continuationActive": False,
                    "terminationReason": "NO_TOOL_CALL",
                },
                st_high_32,
                "orchestrator",
            )
            assert res_sm_done.get("decision") == "continue" and "[Lumitome Done-Gate" in res_sm_done.get("reason", ""), (
                f"Expected Done-Gate after send_message to builder: {res_sm_done}"
            )

            # Step 5: send_message to both reviewers -> 2x VERDICT: PASS -> Stop allows
            sm_rows.extend([
                {"step_index": 11, "type": "PLANNER_RESPONSE", "tool_calls": [
                    {"name": "send_message", "args": {"Recipient": r1_uuid, "Message": "re-review"}},
                    {"name": "send_message", "args": {"Recipient": r2_uuid, "Message": "re-review"}},
                ]},
                {"step_index": 12, "source": "SYSTEM", "type": "SYSTEM_MESSAGE", "content": f"sender={r1_uuid}\nVERDICT: PASS"},
                {"step_index": 13, "source": "SYSTEM", "type": "SYSTEM_MESSAGE", "content": f"sender={r2_uuid}\nVERDICT: PASS"},
            ])
            tr_sm.write_text("\n".join(json.dumps(r) for r in sm_rows) + "\n", encoding="utf-8")
            res_sm_pass = handle_stop(
                {
                    "hookEventName": "Stop",
                    "conversationId": "conv-sm",
                    "transcriptPath": str(tr_sm),
                    "workspacePaths": [str(ws32)],
                    "fullyIdle": True,
                    "continuationActive": False,
                    "terminationReason": "NO_TOOL_CALL",
                },
                st_high_32,
                "orchestrator",
            )
            assert res_sm_pass.get("decision") == "allow", f"Expected allow after send_message 2x PASS: {res_sm_pass}"

            # Prior-turn CHECKPOINT fallback + continuationActive send_message after gate
            prior_uuid_b = "44444444-4444-4444-4444-444444444444"
            prior_uuid_r = "55555555-5555-5555-5555-555555555555"
            tr_prior = tmp / "tr32_prior.jsonl"
            tr_prior.write_text(
                "\n".join([
                    json.dumps({"step_index": 0, "type": "CHECKPOINT", "content": f'{{"typeName": "lumi-builder", "conversationId": "{prior_uuid_b}"}} {{"typeName": "lumi-reviewer", "conversationId": "{prior_uuid_r}"}}'}),
                    json.dumps({"step_index": 1, "source": "USER_EXPLICIT", "type": "USER_INPUT", "content": "continue"}),
                    json.dumps({"step_index": 2, "type": "SYSTEM_MESSAGE", "content": "[Lumitome Done-Gate (Lumitome Normal)] retry"}),
                    json.dumps({"step_index": 3, "type": "PLANNER_RESPONSE", "tool_calls": [
                        {"name": "send_message", "args": {"Recipient": prior_uuid_b, "Message": "fix"}},
                    ]}),
                ]) + "\n",
                encoding="utf-8",
            )
            res_prior = handle_stop(
                {
                    "hookEventName": "Stop",
                    "conversationId": "conv-sm-prior",
                    "transcriptPath": str(tr_prior),
                    "workspacePaths": [str(ws32)],
                    "fullyIdle": True,
                    "continuationActive": True,
                    "terminationReason": "NO_TOOL_CALL",
                },
                {"enabled": True, "mode": "normal", "flow": "serial", "conv_injected": {}},
                "orchestrator",
            )
            assert res_prior.get("decision") == "continue" and "[Lumitome Done-Gate" in res_prior.get("reason", ""), (
                f"Expected Done-Gate via prior CHECKPOINT + continuationActive send_message: {res_prior}"
            )
        finally:
            if old_pd32 is not None:
                os.environ["PLUGIN_DATA"] = old_pd32
            else:
                os.environ.pop("PLUGIN_DATA", None)

        # Test #33: install.py Sandbox Isolation, Multi-Profile Hardlink Sync, Anti-ZipSlip/TarSlip, & Non-Windows Pruning
        if install_py.is_file():
            plain_home = tmp / "plain_home"
            plain_home.mkdir(parents=True, exist_ok=True)
            assert inst_mod.discover_antigravity_homes(plain_home) == [plain_home]

            acct33 = tmp / "acct33"
            p1_33 = acct33 / ".antigravity-accounts" / "profiles" / "p1"
            p2_33 = acct33 / ".antigravity-accounts" / "profiles" / "p2"
            trash_33 = acct33 / ".antigravity-accounts" / "profiles" / ".trash"
            (p1_33 / ".gemini").mkdir(parents=True, exist_ok=True)
            (p2_33 / ".gemini").mkdir(parents=True, exist_ok=True)
            (trash_33 / ".gemini").mkdir(parents=True, exist_ok=True)
            disc_from_acct = inst_mod.discover_antigravity_homes(acct33)
            assert [p.resolve() for p in disc_from_acct] == [p1_33.resolve(), p2_33.resolve()], (
                f"Expected [p1, p2] (excluding .trash), got {disc_from_acct}"
            )
            assert inst_mod.discover_antigravity_homes(p1_33, sync_profiles=False) == [p1_33]

            # Archive extraction security & valid tar.gz/zip with directory headers
            arc_dir = tmp / "arc33"
            arc_dir.mkdir(parents=True, exist_ok=True)
            ext_out = arc_dir / "out"
            ext_out.mkdir(parents=True, exist_ok=True)

            def _make_tar(path: Path, entries: list[tuple[str, bytes, int, str]]) -> Path:
                with tarfile.open(path, "w:gz") as tf:
                    for name, payload, mode_type, linkname in entries:
                        ti = tarfile.TarInfo(name=name)
                        ti.type = mode_type
                        if mode_type == tarfile.DIRTYPE:
                            ti.mode = 0o755
                            tf.addfile(ti)
                        elif mode_type == tarfile.SYMTYPE:
                            ti.linkname = linkname
                            tf.addfile(ti)
                        else:
                            ti.size = len(payload)
                            ti.mode = 0o755
                            tf.addfile(ti, io.BytesIO(payload))
                return path

            tar_good = _make_tar(
                arc_dir / "good.tar.gz",
                [
                    ("./", b"", tarfile.DIRTYPE, ""),
                    ("sub/", b"", tarfile.DIRTYPE, ""),
                    ("sub/mybin", b"ELF_TAR_OK", tarfile.REGTYPE, ""),
                ],
            )
            assert inst_mod._safe_extract_binary(tar_good, ext_out / "tar_bin", {"mybin"})
            assert (ext_out / "tar_bin").read_bytes() == b"ELF_TAR_OK"

            tar_trav = _make_tar(arc_dir / "trav.tar.gz", [("../evil", b"BAD", tarfile.REGTYPE, "")])
            assert not inst_mod._safe_extract_binary(tar_trav, ext_out / "bad1", {"evil"})

            tar_abs = _make_tar(arc_dir / "abs.tar.gz", [("/etc/passwd", b"BAD", tarfile.REGTYPE, "")])
            assert not inst_mod._safe_extract_binary(tar_abs, ext_out / "bad2", {"passwd"})

            tar_sym = _make_tar(arc_dir / "sym.tar.gz", [("sub/mybin", b"", tarfile.SYMTYPE, "/etc/passwd")])
            assert not inst_mod._safe_extract_binary(tar_sym, ext_out / "bad3", {"mybin"})

            tar_big = _make_tar(arc_dir / "big.tar.gz", [("mybin", b"A" * 2048, tarfile.REGTYPE, "")])
            assert not inst_mod._safe_extract_binary(tar_big, ext_out / "bad4", {"mybin"}, max_extract_bytes=1024)

            zip_good = arc_dir / "good.zip"
            with zipfile.ZipFile(zip_good, "w") as zf:
                zf.writestr("sub/", b"")
                zf.writestr("sub/mybin.exe", b"MZ_ZIP_OK")
            assert inst_mod._safe_extract_binary(zip_good, ext_out / "zip_bin", {"mybin.exe"})
            assert (ext_out / "zip_bin").read_bytes() == b"MZ_ZIP_OK"

            zip_sym = arc_dir / "sym.zip"
            with zipfile.ZipFile(zip_sym, "w") as zf:
                zi = zipfile.ZipInfo("mybin.exe")
                zi.external_attr = (stat.S_IFLNK | 0o777) << 16
                zf.writestr(zi, b"/etc/passwd")
            assert not inst_mod._safe_extract_binary(zip_sym, ext_out / "bad5", {"mybin.exe"})

            zip_trav = arc_dir / "trav.zip"
            with zipfile.ZipFile(zip_trav, "w") as zf:
                zf.writestr("../evil.exe", b"BAD")
            assert not inst_mod._safe_extract_binary(zip_trav, ext_out / "bad6", {"evil.exe"})

            # _atomic_install_binary replaces open fd & leaves zero .tmp leaks on samefile re-run
            bin_dir33 = tmp / "atomic33"
            bin_dir33.mkdir(parents=True, exist_ok=True)
            src_v1 = bin_dir33 / "src_v1"
            src_v2 = bin_dir33 / "src_v2"
            dest_b = bin_dir33 / "dest_bin"
            src_v1.write_bytes(b"V1_DATA")
            src_v2.write_bytes(b"V2_DATA")
            inst_mod._atomic_install_binary(src_v1, dest_b)
            with open(dest_b, "rb") as open_fh:
                inst_mod._atomic_install_binary(src_v2, dest_b)
                assert open_fh.read() == b"V1_DATA"
            assert dest_b.read_bytes() == b"V2_DATA"
            # Re-run on samefile (hardlinked) leaves zero .tmp files
            inst_mod._atomic_install_binary(src_v2, dest_b)
            leaked_tmps = [f for f in bin_dir33.iterdir() if f.name.endswith(".tmp")]
            assert not leaked_tmps, f"Leaked .tmp files on samefile re-run: {leaked_tmps}"

            # Multi-profile install_antigravity (skip_downloads=True): hardlink sync, no /usr/bin/bin, non-Win fastsh pruning, ./hooks/lumi_hook.py
            p1_bl_stub = p1_33 / ".gemini" / "antigravity" / "plugin_data" / "lumi-motion-3d" / "bin" / (
                "rust-blender-mcp.exe" if inst_mod.get_platform_info()[0] == "windows" else "rust-blender-mcp"
            )
            p1_bl_stub.parent.mkdir(parents=True, exist_ok=True)
            p1_bl_stub.write_bytes(b"BLENDER_STUB")
            inst_mod.install_antigravity(
                plugins_parent.parent,
                p1_33,
                skip_downloads=True,
                verify=False,
                selected_plugins=["lumitome"],
                sync_profiles=True,
            )
            p2_bl_stub = p2_33 / ".gemini" / "antigravity" / "plugin_data" / "lumi-motion-3d" / "bin" / p1_bl_stub.name
            assert p2_bl_stub.is_file() and os.path.samefile(p1_bl_stub, p2_bl_stub), "Multi-profile hardlink sync failed"
            for prof_p in (p1_33, p2_33):
                inst_mcp = json.loads(
                    (prof_p / ".gemini" / "config" / "plugins" / "lumitome" / "mcp_config.json").read_text(encoding="utf-8")
                )
                servers = inst_mcp.get("mcpServers", {})
                if inst_mod.get_platform_info()[0] != "windows":
                    assert "lumitome-fastsh" not in servers, f"lumitome-fastsh not pruned on non-Windows: {servers}"
                codemem_args = servers["lumitome-codemem"]["args"]
                assert all("/usr/bin/bin/" not in str(a) for a in codemem_args), f"Invalid /usr/bin/bin path: {codemem_args}"
                inst_hooks = (prof_p / ".gemini" / "config" / "plugins" / "lumitome" / "hooks.json").read_text(encoding="utf-8")
                assert "./hooks/lumi_hook.py" in inst_hooks and "{{PYTHON}}" not in inst_hooks

            # Symlinked shared config/plugins: neutral canonical paths (owner acct_sym, never p1 UUID) & hardlinked binaries across acct_sym, p1, p2
            acct_sym = tmp / "acct_sym"
            p1_sym = acct_sym / ".antigravity-accounts" / "profiles" / "p1_uuid"
            p2_sym = acct_sym / ".antigravity-accounts" / "profiles" / "p2_uuid"
            shared_plugins = acct_sym / ".gemini" / "config" / "plugins"
            shared_plugins.mkdir(parents=True, exist_ok=True)
            (p1_sym / ".gemini" / "config").mkdir(parents=True, exist_ok=True)
            (p2_sym / ".gemini" / "config").mkdir(parents=True, exist_ok=True)
            try:
                os.symlink(shared_plugins, p1_sym / ".gemini" / "config" / "plugins")
                os.symlink(shared_plugins, p2_sym / ".gemini" / "config" / "plugins")
                sym_ok = True
            except OSError:
                sym_ok = False
            if sym_ok:
                cb_name_33 = "codebase-memory-mcp.exe" if inst_mod.get_platform_info()[0] == "windows" else "codebase-memory-mcp"
                p1_cb_stub = p1_sym / ".gemini" / "antigravity" / "plugin_data" / "lumitome" / "bin" / cb_name_33
                p1_cb_stub.parent.mkdir(parents=True, exist_ok=True)
                p1_cb_stub.write_bytes(b"CB_SYMLINK_STUB")
                inst_mod.install_antigravity(
                    plugins_parent.parent,
                    p1_sym,
                    skip_downloads=True,
                    verify=False,
                    selected_plugins=["lumitome", "lumi-motion-3d", "lumi-stealth-browser"],
                    sync_profiles=True,
                )
                acct_cb = acct_sym / ".gemini" / "antigravity" / "plugin_data" / "lumitome" / "bin" / cb_name_33
                p2_cb = p2_sym / ".gemini" / "antigravity" / "plugin_data" / "lumitome" / "bin" / cb_name_33
                assert acct_cb.is_file() and p2_cb.is_file()
                assert os.path.samefile(p1_cb_stub, acct_cb) and os.path.samefile(p1_cb_stub, p2_cb)
                for p_mcp in ("lumitome", "lumi-motion-3d", "lumi-stealth-browser"):
                    cfg_txt = (shared_plugins / p_mcp / "mcp_config.json").read_text(encoding="utf-8")
                    assert acct_sym.as_posix() in cfg_txt, f"Expected canonical {acct_sym} in {p_mcp}/mcp_config.json: {cfg_txt}"
                    assert "p1_uuid" not in cfg_txt and p1_sym.as_posix() not in cfg_txt, (
                        f"Profile UUID leaked into shared {p_mcp}/mcp_config.json: {cfg_txt}"
                    )

        # Test #34: MCP Shims Clean Fallback & _resolve_plugin_data_dir Matrix
        cloak_shim = plugin_root.parent / "lumi-stealth-browser" / "scripts" / "cloak_mcp_shim.py"
        blender_shim = plugin_root.parent / "lumi-motion-3d" / "scripts" / "blender_mcp_shim.py"
        shim34_sandbox = tmp / "shim34_sandbox"
        shim34_sandbox.mkdir(parents=True, exist_ok=True)
        cloak_shim_sb = shim34_sandbox / "cloak_mcp_shim.py"
        blender_shim_sb = shim34_sandbox / "blender_mcp_shim.py"
        shutil.copy2(cloak_shim, cloak_shim_sb)
        shutil.copy2(blender_shim, blender_shim_sb)
        shim34_in = (
            json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-03-26"}}) + "\n"
            + json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}) + "\n"
            + json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/list"}) + "\n"
            + json.dumps({"jsonrpc": "2.0", "id": 3, "method": "resources/list"}) + "\n"
            + json.dumps({"jsonrpc": "2.0", "id": 4, "method": "prompts/list"}) + "\n"
            + json.dumps({"jsonrpc": "2.0", "id": 5, "method": "unknown/method"}) + "\n"
        )
        shim34_env = {
            "PATH": "",
            "HOME": str(tmp / "shim_empty_home"),
            "USERPROFILE": str(tmp / "shim_empty_home"),
            "PLUGIN_DATA": str(tmp / "shim_empty_pd"),
            "SYSTEMROOT": os.environ.get("SYSTEMROOT", ""),
        }
        (tmp / "shim_empty_home").mkdir(parents=True, exist_ok=True)
        for shim_p in (cloak_shim_sb, blender_shim_sb):
            p_shim = subprocess.run(
                [sys.executable, str(shim_p)],
                input=shim34_in,
                text=True,
                capture_output=True,
                env=shim34_env,
                timeout=5,
                check=True,
            )
            out_msgs = [json.loads(l) for l in p_shim.stdout.splitlines() if l.strip()]
            assert len(out_msgs) == 5, f"Expected 5 JSON-RPC responses from {shim_p.name}, got {len(out_msgs)}: {out_msgs}"
            assert out_msgs[0]["result"]["protocolVersion"] == "2025-03-26"
            assert out_msgs[1]["result"]["tools"] == []
            assert out_msgs[2]["result"]["resources"] == []
            assert out_msgs[3]["result"]["prompts"] == []
            assert out_msgs[4]["error"]["code"] == -32601

        acct_34 = tmp / "acct34"
        p1_home = acct_34 / ".antigravity-accounts" / "profiles" / "p1"
        p2_home = acct_34 / ".antigravity-accounts" / "profiles" / "p2"
        p1_script = p1_home / ".gemini" / "config" / "plugins" / "lumitome" / "scripts" / "lumi_ctl.py"
        p1_script.parent.mkdir(parents=True, exist_ok=True)
        p1_script.write_text("# stub\n", encoding="utf-8")
        p1_expected = (p1_home / ".gemini" / "antigravity" / "plugin_data" / "lumitome").resolve()
        for h_cand in (acct_34, p1_home, p2_home):
            h_cand.mkdir(parents=True, exist_ok=True)
            resolved = _resolve_plugin_data_dir(_script_file=p1_script, _home_dir=h_cand).resolve()
            assert resolved == p1_expected, f"Expected {p1_expected} for home={h_cand}, got {resolved}"
        sandbox_home = tmp / "sandbox_home"
        sandbox_home.mkdir(parents=True, exist_ok=True)
        resolved_sb = _resolve_plugin_data_dir(_script_file=p1_script, _home_dir=sandbox_home).resolve()
        expected_sb = (sandbox_home / ".gemini" / "antigravity" / "plugin_data" / "lumitome").resolve()
        assert resolved_sb == expected_sb, f"Sandbox escaped: expected {expected_sb}, got {resolved_sb}"

        # Test #35: v2.7 Axis Inference, Protocol/Badge/Status Formatting & Zero Legacy Models
        from lumi_hook import build_protocol_message, build_user_badge

        assert infer_reviewer_axis("[Reviewer-Spec] Verify", "") == "spec"
        assert infer_reviewer_axis("[Reviewer-Standards] Audit", "") == "standards"
        assert infer_reviewer_axis("[Reviewer-Spec & Adversarial]", "") == "spec"
        assert infer_reviewer_axis("[Reviewer-Standards & Security]", "") == "standards"
        assert infer_reviewer_axis("Spec checker", "") == "spec"
        assert infer_reviewer_axis("Standards audit", "") == "standards"
        assert infer_reviewer_axis("Reviewer", "[Spec] Check acceptance") == "spec"
        assert infer_reviewer_axis("Reviewer", "[Reviewer-Standards] Check diff") == "standards"
        assert infer_reviewer_axis("Reviewer", "Check spec and standards") == ""
        assert infer_reviewer_axis("Reviewer", "[Spec] and [Standards]") == ""
        assert infer_reviewer_axis("[Spec] & [Standards]", "no bracket") == ""
        assert infer_reviewer_axis("[Spec] & [Standards]", "Delegasi ke [Reviewer-Spec]") == ""
        assert infer_reviewer_axis("[Reviewer-Spec & Standards]", "Focus on [Spec]") == ""
        assert infer_reviewer_axis("[specific] module audit", "") == ""
        assert infer_reviewer_axis("[Reviewer-Specification]", "") == ""
        assert infer_reviewer_axis("Inspect code", "") == ""
        assert infer_reviewer_axis("Standardize style", "") == ""
        assert infer_reviewer_axis("Reviewer", "[Spec & Adversarial] Check tests") == "spec"
        assert infer_reviewer_axis("Reviewer", "[Standards & Security] Check diff") == "standards"

        msg_high = build_protocol_message({"mode": "high", "flow": "paralel"}, "Gemini Carbon (Medium)")
        assert "Role=`[Reviewer-Spec] ...` Model=`Gemini Neon (High)` || Role=`[Reviewer-Standards] ...` Model=`Gemini Carbon (Medium)`" in msg_high
        assert "TypeName=`agikit-design-critic`, Model=`Gemini Carbon (Medium)`" in msg_high
        assert "Helium->flash_lite" in msg_high and "Neon->flash" in msg_high and "Carbon->pro" in msg_high

        msg_ultra = build_protocol_message({"mode": "ultra", "flow": "serial"}, "Gemini Neon (Medium)")
        assert "Gemini Neon (XHigh)" in msg_ultra
        assert "TypeName=`agikit-design-critic`, Model=`Gemini Carbon (High)`" in msg_ultra
        assert "Helium->flash_lite" in msg_ultra

        badge_high = build_user_badge({"mode": "high", "flow": "paralel"}, "Gemini Carbon (Medium)")
        assert "Gemini Neon (High) [Spec] || Gemini Carbon (Medium) [Standards]" in badge_high
        assert "Design Critic: `Gemini Carbon (Medium)`" in badge_high

        status_high = format_status({"enabled": True, "mode": "high", "flow": "paralel"})
        assert "lumi-reviewer=Gemini Neon (High) (Spec) || Gemini Carbon (Medium) (Standards)" in status_high
        assert "agikit-design-critic=Gemini Carbon (Medium)" in status_high

        status_med = format_status({"enabled": True, "mode": "medium", "flow": "serial"})
        assert "lumi-reviewer=Gemini Neon (XHigh)" in status_med
        assert "agikit-design-critic=Gemini Neon (High)" in status_med

        legacy_models = {"flash", "flash_lite", "pro", "inherit"}
        for m_key, m_cfg in MODES.items():
            for r_key, r_model in m_cfg["models"].items():
                assert r_model not in legacy_models, f"Legacy model {r_model!r} left in MODES[{m_key}]['models'][{r_key}]"
            for ax_key, ax_model in (m_cfg.get("reviewer_axes") or {}).items():
                assert ax_model not in legacy_models, f"Legacy model {ax_model!r} left in MODES[{m_key}]['reviewer_axes'][{ax_key}]"

        # Test #36: Lazy lumi_ctl Fast-Paths (PreInvocation & Stop) + --verify-only Classification
        from lumi_hook import _classify_single_segment

        assert _classify_single_segment("python3 scripts/install.py --verify-only") == "test"

        lazy_harness = (
            "import io, json, sys\n"
            f"sys.path.insert(0, {str(hook_path.parent)!r})\n"
            "import lumi_hook\n"
            "payload = json.loads(sys.argv[1])\n"
            "sys.stdin = io.StringIO(json.dumps(payload))\n"
            "buf = io.StringIO()\n"
            "sys.stdout = buf\n"
            "rc = lumi_hook.main()\n"
            "sys.stdout = sys.__stdout__\n"
            "print(json.dumps({'rc': rc, 'out': buf.getvalue().strip(), 'ctl_loaded': 'lumi_ctl' in sys.modules}))\n"
        )
        p_lazy_pre = subprocess.run(
            [
                sys.executable,
                "-B",
                "-c",
                lazy_harness,
                json.dumps({"hookEventName": "PreInvocation", "invocationNum": 1, "lastUserInput": "cek status"}),
            ],
            text=True,
            capture_output=True,
            env=env,
            check=True,
        )
        res_lazy_pre = json.loads(p_lazy_pre.stdout.strip())
        assert res_lazy_pre["rc"] == 0 and res_lazy_pre["out"] == "{}" and res_lazy_pre["ctl_loaded"] is False, (
            f"PreInvocation fast-path loaded lumi_ctl or unexpected output: {res_lazy_pre}"
        )

        p_lazy_stop = subprocess.run(
            [
                sys.executable,
                "-B",
                "-c",
                lazy_harness,
                json.dumps({"hookEventName": "Stop", "fullyIdle": False, "terminationReason": "TOOL_CALL"}),
            ],
            text=True,
            capture_output=True,
            env=env,
            check=True,
        )
        res_lazy_stop = json.loads(p_lazy_stop.stdout.strip())
        assert (
            res_lazy_stop["rc"] == 0
            and json.loads(res_lazy_stop["out"]) == {"decision": "allow"}
            and res_lazy_stop["ctl_loaded"] is False
        ), f"Stop fast-path loaded lumi_ctl or unexpected output: {res_lazy_stop}"

        # Test #37: Eggbot v2.8 Limits, Dangling Reference Check, & taste-skill Claude Stop Hook
        if install_py.is_file():
            egg37_base = tmp / "egg37"
            egg37_base.mkdir(parents=True, exist_ok=True)

            def _make_egg_fixture(case_name: str, skill_text: str) -> Path:
                p_root = egg37_base / case_name
                s_dir = p_root / "demo" / "skills" / "demo-skill"
                s_dir.mkdir(parents=True, exist_ok=True)
                (p_root / "demo" / "plugin.json").write_text(json.dumps({"name": "demo"}), encoding="utf-8")
                (s_dir / "SKILL.md").write_text(skill_text, encoding="utf-8")
                return p_root

            # (a) SKILL.md > 24000 B -> FAIL
            p_big = _make_egg_fixture(
                "big_skill",
                "---\nname: demo-skill\ndescription: valid desc\n---\n" + ("x" * 24100) + "\n",
            )
            ok_big, msgs_big = inst_mod.validate_plugins_eggbot(p_big)
            assert not ok_big and any("24000" in m for m in msgs_big), f"Expected >24000B fail: {msgs_big}"

            # (b) name > 64 chars -> FAIL
            p_name = _make_egg_fixture(
                "long_name",
                f"---\nname: {'a' * 65}\ndescription: valid desc\n---\nbody\n",
            )
            ok_name, msgs_name = inst_mod.validate_plugins_eggbot(p_name)
            assert not ok_name and any("64" in m for m in msgs_name), f"Expected name >64 fail: {msgs_name}"

            # (c) description > 1024 chars -> FAIL
            p_desc = _make_egg_fixture(
                "long_desc",
                f"---\nname: demo-skill\ndescription: {'d' * 1025}\n---\nbody\n",
            )
            ok_desc, msgs_desc = inst_mod.validate_plugins_eggbot(p_desc)
            assert not ok_desc and any("1024" in m for m in msgs_desc), f"Expected desc >1024 fail: {msgs_desc}"

            # (d) Dangling references/missing.md -> FAIL
            p_dangling = _make_egg_fixture(
                "dangling_ref",
                "---\nname: demo-skill\ndescription: valid desc\n---\nSee `references/missing.md`.\n",
            )
            ok_dang, msgs_dang = inst_mod.validate_plugins_eggbot(p_dangling)
            assert not ok_dang and any("references/missing.md" in m for m in msgs_dang), (
                f"Expected dangling reference fail: {msgs_dang}"
            )

            # (e) Real repo plugins/ passes Eggbot v2.8 with allow_placeholders=True (8 plugins, 78 skills)
            repo_egg_ok, repo_egg_msgs = inst_mod.validate_plugins_eggbot(
                plugins_parent, allow_placeholders=True
            )
            assert repo_egg_ok and any("PASS (8 plugins, 78 skills)" in m for m in repo_egg_msgs), (
                f"Real repo Eggbot validation failed: {repo_egg_msgs}"
            )

            # (f) taste-skill/SKILL.md frontmatter preserves hooks:, Stop:, and gate.mjs
            ts_skill_md = plugins_parent / "agikit-loopdesign" / "skills" / "taste-skill" / "SKILL.md"
            ts_raw = ts_skill_md.read_text(encoding="utf-8")
            ts_parts = ts_raw.split("---", 2)
            assert len(ts_parts) >= 3, "taste-skill/SKILL.md missing YAML frontmatter"
            ts_fm_raw = ts_parts[1]
            assert "hooks:" in ts_fm_raw and "Stop:" in ts_fm_raw and "gate.mjs" in ts_fm_raw, (
                f"taste-skill frontmatter missing Claude Stop hook: {ts_fm_raw}"
            )

        # Test #38: --verify-only Zero-Mutation, Non-Antigravity Rejection, Pre-Wipe Backup, & 0o700 Hardening
        if install_py.is_file():
            empty_ag = tmp / "empty_verify_ag"
            empty_ag.mkdir(parents=True, exist_ok=True)
            p_vo_ag = subprocess.run(
                [
                    sys.executable,
                    "-B",
                    str(install_py),
                    "--target",
                    "antigravity",
                    "--verify-only",
                    "--home",
                    str(empty_ag),
                    "--no-sync-profiles",
                ],
                text=True,
                capture_output=True,
                check=False,
            )
            assert p_vo_ag.returncode != 0 and os.listdir(empty_ag) == [], (
                f"Expected non-zero & zero writes for antigravity --verify-only on empty home: rc={p_vo_ag.returncode}, files={os.listdir(empty_ag)}"
            )

            empty_cl = tmp / "empty_verify_cl"
            empty_cl.mkdir(parents=True, exist_ok=True)
            p_vo_cl = subprocess.run(
                [
                    sys.executable,
                    "-B",
                    str(install_py),
                    "--target",
                    "claude",
                    "--verify-only",
                    "--home",
                    str(empty_cl),
                ],
                text=True,
                capture_output=True,
                check=False,
            )
            assert p_vo_cl.returncode != 0 and os.listdir(empty_cl) == [], (
                f"Expected non-zero & zero writes for claude --verify-only: rc={p_vo_cl.returncode}, files={os.listdir(empty_cl)}"
            )

            bk_dir38 = tmp / "backups38"
            corrupt_plug = tmp / "plug_corrupt"
            corrupt_plug.mkdir(parents=True, exist_ok=True)
            corrupt_cfg = corrupt_plug / "mcp_config.json"
            corrupt_cfg.write_text("{invalid json", encoding="utf-8")
            bk_path = inst_mod._backup_unreadable_json(corrupt_cfg, bk_dir38)
            assert bk_path is not None and bk_path.is_file(), f"Expected backup file for corrupt JSON, got {bk_path}"
            assert bk_path.name.startswith("plug_corrupt.mcp_config.corrupt.") and bk_path.name.endswith(".json")
            assert bk_path.read_text(encoding="utf-8") == "{invalid json"

            valid_cfg = corrupt_plug / "valid_mcp_config.json"
            valid_cfg.write_text('{"mcpServers": {}}\n', encoding="utf-8")
            assert inst_mod._backup_unreadable_json(valid_cfg, bk_dir38) is None

            if os.name != "nt":
                priv_dir38 = tmp / "priv38"
                inst_mod._harden_private_dir(priv_dir38)
                mode38 = stat.S_IMODE(priv_dir38.stat().st_mode)
                assert mode38 == 0o700, f"Expected 0o700 on hardened private dir, got {oct(mode38)}"

    print("SELF_TEST_OK")
    return 0
