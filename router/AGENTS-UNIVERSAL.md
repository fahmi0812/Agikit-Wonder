# AGENTS-UNIVERSAL.md: Universal AI Coding Protocol

This protocol provides a lightweight, highly rigorous execution framework for non-Antigravity coding harnesses (Claude Code, Cursor, Codex, OpenCode, Gemini CLI, Windsurf, etc.).

## 1. Context-Saving Skill Routing
Before starting any new task, always find the most relevant domain skills first to save context window:
```bash
python3 skill_router.py "<task summary>" --top 5
```
Read **only** the top 5 matching `SKILL.md` files returned by the router before writing code.

## 2. Four-Role Disciplinary Pipeline (`Thinking → Search → Builder → Reviewer`)
- **Thinking**: Plan architecture, review edge cases, and define clear acceptance criteria.
- **Search**: Map codebase symbols, references, and dependencies.
- **Builder**: Implement code changes and execute required test/build commands.
- **Reviewer**: Independently audit the diff, test results, and adherence to acceptance criteria.

## 3. Evidence & Verification (`FACT`)
- Every code change must be backed by execution proof (`FACT`).
- Do not claim completion without running relevant tests, builds, or lint checks and showing exit codes and stdout/stderr snippets.

## 4. Single-Door `BLOCKED` Protocol
- If stuck due to ambiguous specifications, missing dependencies, or environment failures, immediately stop and report:
  `BLOCKED: needed <X>, tried <Y>, evidence <Z>`
- Do not guess or bypass security controls.
