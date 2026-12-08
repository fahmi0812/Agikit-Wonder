#!/usr/bin/env python3
"""Lumitome Agentic Modes controller, review-packet generator, & self-test suite."""

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from l3_map import workspace_hash  # noqa: E402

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
            "Fast-path diizinkan untuk tugas kecil 1-2 file berisiko rendah (boleh langsung ke `lumi-builder`). "
            "Spec Thinking ringkas 3-5 poin; Builder jalankan cek jalan dasar; Reviewer 1x audit cepat."
        ),
        "review_axes": "1-axis-quick",
    },
    "normal": {
        "label": "Lumitome Normal",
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
            "Builder": "Gemini 4 Hydrogen (effort High -> tier `flash_lite`, rigor tinggi)",
            "Reviewer": "Gemini 4 Neon (effort High -> tier `flash`, rigor tinggi)",
        },
        "rigor": (
            "Fast-path hanya untuk edit trivial 1-file. Thinking buat spec + acceptance criteria jelas. "
            "Builder WAJIB jalankan test/verifikasi nyata dan lampirkan bukti FACT. "
            "Reviewer 1x audit menyeluruh (Standards + Spec + cek `git diff` & hasil test)."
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
    path.parent.mkdir(parents=True, exist_ok=True)
    conv = state.get("conv_injected")
    if isinstance(conv, dict) and len(conv) > 50:
        keys = list(conv.keys())[-50:]
        state["conv_injected"] = {k: conv[k] for k in keys}
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def resolve_role_model(mode: str, role: str, parent_model_name: str = "") -> str:
    cfg = MODES.get(mode, MODES["normal"])
    if mode == "ultra" and role == "lumi-builder":
        pm = (parent_model_name or "").lower()
        if "neon" in pm or "flash" in pm:
            return "inherit"
        return "flash"
    return cfg["models"].get(role, "inherit")


def format_status(state: dict, parent_model_name: str = "") -> str:
    mode_key = state.get("mode", "normal")
    cfg = MODES.get(mode_key, MODES["normal"])
    status_str = "ON" if state.get("enabled", True) else "OFF"
    flow = state.get("flow", "serial")
    lines = [
        f"Status   : {status_str}",
        f"Mode     : {cfg['label']} ({mode_key})",
        f"Alur     : {flow}",
        f"State    : {get_state_path()}",
        "",
        "Pembagian 4 Peran:",
        f"  - Thinking (`lumi-thinking`) : {cfg['display_models']['Thinking']} [tier={resolve_role_model(mode_key, 'lumi-thinking', parent_model_name)}]",
        f"  - Search   (`lumi-search`)   : {cfg['display_models']['Search']} [tier={resolve_role_model(mode_key, 'lumi-search', parent_model_name)}]",
        f"  - Builder  (`lumi-builder`)  : {cfg['display_models']['Builder']} [tier={resolve_role_model(mode_key, 'lumi-builder', parent_model_name)}]",
        f"  - Reviewer (`lumi-reviewer`) : {cfg['display_models']['Reviewer']} [tier={resolve_role_model(mode_key, 'lumi-reviewer', parent_model_name)}]",
        "",
        f"Rigor: {cfg['rigor']}",
    ]
    return "\n".join(lines)


def build_review_packet(workspace: str) -> str:
    ws = os.path.realpath(workspace or os.getcwd())
    w_path = get_state_path().parent / "witness" / f"{workspace_hash(ws)}.json"
    witness = {"status": "UNRUN"}
    if w_path.is_file():
        try:
            witness = json.loads(w_path.read_text(encoding="utf-8"))
        except Exception:
            pass

    def _git(args: list[str]) -> str:
        try:
            p = subprocess.run(["git", "-C", ws, *args], text=True, capture_output=True, timeout=10)
            return p.stdout.strip() if p.returncode == 0 else ""
        except Exception:
            return ""

    status_out = _git(["status", "--short"]) or "(clean / non-git)"
    diff_stat = _git(["diff", "--stat"]) or "(no unstaged diff)"
    diff_lines = _git(["diff"]).splitlines()
    if len(diff_lines) > 300:
        diff_body = "\n".join(diff_lines[:300]) + f"\n... (truncated {len(diff_lines) - 300} lines)"
    else:
        diff_body = "\n".join(diff_lines) or "(empty)"

    return (
        f"# Context-Stripped Reviewer Packet\n"
        f"Workspace: `{ws}`\n\n"
        f"## Runtime Witness\n```json\n{json.dumps(witness, indent=2)}\n```\n\n"
        f"## git status --short\n```text\n{status_out}\n```\n\n"
        f"## git diff --stat\n```text\n{diff_stat}\n```\n\n"
        f"## git diff (bounded <=300 lines)\n```diff\n{diff_body}\n```\n"
    )


def run_self_test() -> int:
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
            "normal": ("flash", "flash_lite", "flash_lite", "flash"),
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
                "toolCall": {"id": "4", "name": "run_command", "args": {"CommandLine": "git push --force origin main"}},
            })
            assert res_safe.get("decision") == "deny"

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

        # 9. review-packet works
        pkt = build_review_packet(str(ws))
        assert "# Context-Stripped Reviewer Packet" in pkt

    prod_state = load_state()
    prod_state["enabled"] = True
    prod_state["mode"] = "normal"
    prod_state["flow"] = "serial"
    save_state(prod_state)
    print("SELF_TEST_OK")
    return 0


def main(argv: list[str]) -> int:
    if len(argv) >= 2 and argv[1] == "--self-test":
        return run_self_test()
    if len(argv) >= 2 and argv[1] == "review-packet":
        ws = argv[2] if len(argv) >= 3 else os.getcwd()
        print(build_review_packet(ws))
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
