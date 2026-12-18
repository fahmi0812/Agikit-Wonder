#!/usr/bin/env python3
"""Lumitome Agentic Modes controller, review-packet generator, & self-test suite."""

import json
import os
import re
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
            "lumi-thinking": "Gemini Helium (High)",
            "lumi-search": "Gemini Helium (Low)",
            "lumi-builder": "Gemini Helium (Medium)",
            "lumi-reviewer": "Gemini Neon (Medium)",
            "agikit-design-critic": "Gemini Neon (Medium)",
        },
        "display_models": {
            "Thinking": "Gemini Helium (High)",
            "Search": "Gemini Helium (Low)",
            "Builder": "Gemini Helium (Medium)",
            "Reviewer": "Gemini Neon (Medium)",
            "Design Critic": "Gemini Neon (Medium)",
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
            "lumi-thinking": "Gemini Neon (Medium)",
            "lumi-search": "Gemini Helium (Medium)",
            "lumi-builder": "Gemini Helium (High)",
            "lumi-reviewer": "Gemini Neon (High)",
            "agikit-design-critic": "Gemini Neon (High)",
        },
        "display_models": {
            "Thinking": "Gemini Neon (Medium)",
            "Search": "Gemini Helium (Medium)",
            "Builder": "Gemini Helium (High)",
            "Reviewer": "Gemini Neon (High)",
            "Design Critic": "Gemini Neon (High)",
        },
        "rigor": (
            "Fast-path hanya untuk edit trivial 1-file. Thinking buat spec + acceptance criteria jelas. "
            "Builder kelas `Gemini Helium (High)` WAJIB jalankan test/verifikasi nyata dan lampirkan bukti FACT. "
            "Reviewer WAJIB cek review-packet (Standards + Spec + git diff + Witness) & jalankan verifikasi sendiri bila Witness UNRUN/STALE/FAILED."
        ),
        "review_axes": "1-axis-full",
    },
    "medium": {
        "label": "Lumitome Medium",
        "models": {
            "lumi-thinking": "Gemini Neon (High)",
            "lumi-search": "Gemini Helium (Medium)",
            "lumi-builder": "Gemini Neon (High)",
            "lumi-reviewer": "Gemini Neon (XHigh)",
            "agikit-design-critic": "Gemini Neon (High)",
        },
        "display_models": {
            "Thinking": "Gemini Neon (High)",
            "Search": "Gemini Helium (Medium)",
            "Builder": "Gemini Neon (High)",
            "Reviewer": "Gemini Neon (XHigh)",
            "Design Critic": "Gemini Neon (High)",
        },
        "rigor": (
            "Thinking susun rencana bertahap + identifikasi edge cases & dampak lintas file. "
            "Builder tulis implementasi rapi + unit/integration test terkait + bukti FACT. "
            "Reviewer kelas `Gemini Neon (XHigh)` lakukan 1x audit menyeluruh terhadap spec, kualitas kode, & test."
        ),
        "review_axes": "1-axis-xhigh",
    },
    "high": {
        "label": "Lumitome High",
        "models": {
            "lumi-thinking": "Gemini Carbon (Medium)",
            "lumi-search": "Gemini Helium (Medium)",
            "lumi-builder": "Gemini Neon (High)",
            "lumi-reviewer": "Gemini Carbon (Medium)",
            "agikit-design-critic": "Gemini Carbon (Medium)",
        },
        "reviewer_axes": {
            "spec": "Gemini Neon (High)",
            "standards": "Gemini Carbon (Medium)",
        },
        "display_models": {
            "Thinking": "Gemini Carbon (Medium)",
            "Search": "Gemini Helium (Medium)",
            "Builder": "Gemini Neon (High)",
            "Reviewer": "Gemini Neon (High) [Spec] || Gemini Carbon (Medium) [Standards]",
            "Design Critic": "Gemini Carbon (Medium)",
        },
        "rigor": (
            "Thinking kelas `Gemini Carbon (Medium)` buat analisis arsitektur, kontrak I/O, & strategi test. "
            "Builder wajib Repro-Before-Edit untuk bugfix + jalankan seluruh test/lint terkait + bukti FACT. "
            "Reviewer WAJIB 2 sumbu paralel: `[Reviewer-Spec]` (Gemini Neon (High), kesetiaan terhadap acceptance criteria & "
            "satu-satunya sumbu runner test independen penuh) || `[Reviewer-Standards]` (Gemini Carbon (Medium), audit review-packet/diff/lint/safety/konvensi "
            "tanpa rerun test suite penuh)."
        ),
        "review_axes": "2-axis-parallel",
    },
    "ultra": {
        "label": "Lumitome Ultra",
        "models": {
            "lumi-thinking": "Gemini Carbon (High)",
            "lumi-search": "Gemini Helium (Medium)",
            "lumi-builder": "Gemini Neon (XHigh)",
            "lumi-reviewer": "Gemini Carbon (High)",
            "agikit-design-critic": "Gemini Carbon (High)",
        },
        "reviewer_axes": {
            "spec": "Gemini Carbon (High)",
            "standards": "Gemini Carbon (High)",
        },
        "display_models": {
            "Thinking": "Gemini Carbon (High)",
            "Search": "Gemini Helium (Medium)",
            "Builder": "Gemini Neon (XHigh)",
            "Reviewer": "Gemini Carbon (High) (2 sumbu + adversarial)",
            "Design Critic": "Gemini Carbon (High)",
        },
        "rigor": (
            "Thinking kelas `Gemini Carbon (High)` lakukan deep architecture + Pre-Mortem 3 risiko/edge-cases. "
            "Search boleh paralel <=3 untuk peta dependensi lengkap. "
            "Builder wajib Repro-Before-Edit + implementasi standar produksi + full test suite & lint + FACT lengkap. "
            "Reviewer kelas `Gemini Carbon (High)` WAJIB 2 sumbu paralel + Adversarial Audit: "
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


def _resolve_plugin_data_dir(
    _script_file: Path | None = None, _home_dir: Path | None = None
) -> Path:
    if _script_file is None and _home_dir is None:
        env_pd = os.environ.get("PLUGIN_DATA", "").strip()
        if env_pd:
            return Path(env_pd)
    raw_home = _home_dir if _home_dir is not None else Path.home()
    env_home = raw_home.resolve()
    here = (_script_file if _script_file is not None else Path(__file__)).resolve()
    parents = here.parents
    # Installed layout: <profile_home>/.gemini/config/plugins/lumitome/scripts/lumi_ctl.py
    if (
        len(parents) >= 5
        and parents[0].name == "scripts"
        and parents[1].name == "lumitome"
        and parents[2].name == "plugins"
        and parents[3].name == "config"
        and parents[4].name == ".gemini"
    ):
        profile_home = parents[4].parent
        if profile_home == env_home:
            return parents[4] / "antigravity" / "plugin_data" / "lumitome"
        if (
            len(profile_home.parents) >= 3
            and profile_home.parent.name == "profiles"
            and profile_home.parents[1].name == ".antigravity-accounts"
        ):
            acct_root = profile_home.parents[2]
            if env_home == acct_root or env_home.parent == profile_home.parent:
                return parents[4] / "antigravity" / "plugin_data" / "lumitome"
    return raw_home / ".gemini" / "antigravity" / "plugin_data" / "lumitome"


def get_state_path() -> Path:
    return _resolve_plugin_data_dir() / "state.json"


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


_SPEC_WORD_RE = re.compile(r"\bspec\b")
_STANDARDS_WORD_RE = re.compile(r"\bstandards\b")
_PROMPT_SPEC_BRACKET_RE = re.compile(r"\[(?:reviewer-)?spec\b")
_PROMPT_STD_BRACKET_RE = re.compile(r"\[(?:reviewer-)?standards\b")


def infer_reviewer_axis(role_text: str = "", prompt_text: str = "") -> str:
    """Infer 'spec' or 'standards' reviewer axis from Role first, then bracketed Prompt markers."""
    r = (role_text or "").lower()
    role_spec = bool(_SPEC_WORD_RE.search(r))
    role_std = bool(_STANDARDS_WORD_RE.search(r))
    if role_spec and role_std:
        return ""
    if role_spec:
        return "spec"
    if role_std:
        return "standards"

    p = (prompt_text or "").lower()
    prompt_spec = bool(_PROMPT_SPEC_BRACKET_RE.search(p))
    prompt_std = bool(_PROMPT_STD_BRACKET_RE.search(p))
    if prompt_spec and not prompt_std:
        return "spec"
    if prompt_std and not prompt_spec:
        return "standards"
    return ""


def resolve_role_model(mode: str, role: str, parent_model_name: str = "", axis: str = "") -> str:
    cfg = MODES.get(mode, MODES["normal"])
    if role == "lumi-reviewer" and axis:
        axes = cfg.get("reviewer_axes") or {}
        if axis in axes:
            return axes[axis]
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


def _format_numstat_delta(numstat: str) -> str:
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


def compute_net_diff_delta(git_fn) -> str:
    has_head = bool(git_fn(["rev-parse", "--verify", "HEAD"]))
    if has_head:
        numstat = git_fn(["diff", "HEAD", "--numstat"])
    else:
        staged_ns = git_fn(["diff", "--cached", "--numstat"])
        unstaged_ns = git_fn(["diff", "--numstat"])
        numstat = "\n".join(part for part in (staged_ns, unstaged_ns) if part)
    return _format_numstat_delta(numstat)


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

    def _git_rc(args: list[str]) -> tuple[int, str]:
        try:
            run_kw = {
                "text": True,
                "encoding": "utf-8",
                "errors": "replace",
                "capture_output": True,
                "timeout": 10,
                "env": {**os.environ, "GIT_OPTIONAL_LOCKS": "0"},
            }
            if os.name == "nt":
                run_kw["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0)
            p = subprocess.run(["git", "-C", ws, "--no-optional-locks", *args], **run_kw)
            return (p.returncode, p.stdout.rstrip("\r\n"))
        except Exception:
            return (-1, "")

    staged_stat = ""
    status_rc, status_raw = _git_rc(["status", "--short"])
    if status_rc != 0:
        status_out = "(clean / non-git)"
        net_delta = "+0 / -0 (net 0)"
        diff_stat = "(no unstaged diff)"
        diff_raw = ""
    else:
        status_out = status_raw.strip("\r\n") or "(clean / non-git)"
        diff_rc, diff_raw = _git_rc(["diff", "HEAD"])
        if diff_rc == 0:
            diff_stat = _git_rc(["diff", "HEAD", "--stat"])[1].strip() or "(no diff vs HEAD)"
            net_delta = _format_numstat_delta(_git_rc(["diff", "HEAD", "--numstat"])[1])
        else:
            staged_stat = _git_rc(["diff", "--cached", "--stat"])[1].strip()
            diff_stat = _git_rc(["diff", "--stat"])[1].strip() or "(no unstaged diff)"
            staged_raw = _git_rc(["diff", "--cached"])[1]
            unstaged_raw = _git_rc(["diff"])[1]
            diff_raw = "\n".join(part for part in (staged_raw, unstaged_raw) if part)
            staged_ns = _git_rc(["diff", "--cached", "--numstat"])[1]
            unstaged_ns = _git_rc(["diff", "--numstat"])[1]
            numstat = "\n".join(part for part in (staged_ns, unstaged_ns) if part)
            net_delta = _format_numstat_delta(numstat)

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
    from self_test import run_self_test as _run_self_test
    return _run_self_test()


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
    m_critic = resolve_role_model(mode_key, "agikit-design-critic")
    axes = cfg.get("reviewer_axes") or {}
    if axes.get("spec") and axes.get("standards") and axes["spec"] != axes["standards"]:
        review_str = f"{axes['spec']} (Spec) || {axes['standards']} (Standards)"
    else:
        review_str = m_review
    return (
        f"[{cfg['label']}] status={status_str} | mode={mode_key} | flow={flow}\n"
        f"Models: lumi-thinking={m_think}, lumi-search={m_search}, "
        f"lumi-builder={m_build}, lumi-reviewer={review_str}, agikit-design-critic={m_critic}"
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
