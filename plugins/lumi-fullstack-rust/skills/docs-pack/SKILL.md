---
name: docs-pack
description: "Bootstrap a lean or full living documentation pack for a project (Lite 3-file default: PRD, ARCHITECTURE, AGENTS.md; Standard 6-file; or Full 12-file pack). Auto-infers from existing code and fills gaps with a compact batch of questions."
license: MIT
---

# Docs Pack: Adaptive Living Docs for a Project

Create a concise, self-consistent documentation set in the **user's project root** (next to `package.json`, never inside the plugin folder) so any coding agent or human can pick up the project without guessing.

Provenance: adapted from "The Claude Code Docs Pack" by Sam Butler (@SAMBUTLERAI), tailored for Antigravity (`AGENTS.md` + `.agents/rules/`, minimal always-loaded pointers to `PRD.md` and `ARCHITECTURE.md`).

## Choose the Profile

Pick the smallest profile that fits the project (default to **Lite** unless the user asks for more):

| Profile | Files Created | Best For |
|---|---|---|
| **Lite (Default)** | `PRD.md`, `ARCHITECTURE.md`, `AGENTS.md` | MVPs, solo projects, fast-moving repos |
| **Standard** | Lite + `DATA_MODEL.md`, `SECURITY.md`, `TESTING.md` | Multi-feature web apps, APIs, small teams |
| **Full (12-file)** | Standard + `DESIGN_SYSTEM.md`, `CODE_STYLE.md`, `API_SPEC.md`, `CHANGELOG.md`, `ROADMAP.md`, `DECISIONS.md` | Production systems, long-lived team codebases |

If the user asks for a single doc instead of a pack, write only that file from [references/templates.md](references/templates.md).

---

## Workflow

### 1. Infer First, Then Ask Gaps in One Compact Batch

- **If code already exists:** read `package.json` (or equivalent manifest), 5–10 representative source files, migrations, and route handlers first to pre-fill stack, entities, endpoints, and test commands.
- **Ask only what is still unknown** in **one compact batch (max 4 questions for Lite/Standard, or up to 8 for Full)**—never drip-feed 10 sequential turns. Core items to cover:
  1. Product in one sentence, target users, and v1 core features (vs explicit non-goals).
  2. Stack (language, framework, DB, auth, hosting) if not already visible in code.
  3. Critical invariants (secrets/payments/data-loss rules) & "done" criteria (tests/lint).
  4. *(Standard/Full only)* Data model shapes, design tokens/visual reference, or roadmap/version.

### 2. Verify Every Claim Before Writing

Check every metric, endpoint, command, and table against interview answers or actual code. If a detail has no verified source, write `[TODO: ask the user]`—never invent facts or copy example-app values.

### 3. Write Files in Order

Read [references/templates.md](references/templates.md) before writing. Write `PRD.md` first so every other doc aligns with it, then foundation/guardrail docs for the chosen profile, and `AGENTS.md` last (under 200 lines, pointing to the other docs).

## Living-Docs Rules (Milestone-Triggered)

Keep docs accurate without per-commit ceremony—update them **when contracts actually change**:
- **Feature or milestone ships:** update `PRD.md` / `ROADMAP.md` / `CHANGELOG.md` (if present).
- **Architecture, folder, or schema change:** update `ARCHITECTURE.md` / `DATA_MODEL.md` in the same change.
- **Tool or pattern swap:** log the decision and trade-off in `DECISIONS.md` (if present).
- **Periodic drift check:** compare `.md` docs against actual code and fix stale docs after user confirmation.

## Delegate — Do Not Re-Teach

| Topic | Delegate to |
|---|---|
| `DESIGN_SYSTEM.md` tokens & components | `agikit-stitch` (`extract-design-md`, `generate-design`) or `agikit-loopdesign:design-md` |
| `SECURITY.md` rules & pre-commit checks | [owasp-security](../owasp-security/SKILL.md) & [security-precheck](../security-precheck/SKILL.md) |
| `TESTING.md` test design & verification | Marketplace `superpowers` (`test-driven-development`, `verification-before-completion`) |
| `ARCHITECTURE.md` & `DATA_MODEL.md` diagrams | [archify](../archify/SKILL.md) or [stack-diagram](../stack-diagram/SKILL.md) |
| Deepening an existing codebase | `agikit-codebase:improve-codebase-architecture` |
| Reviewing specs for drift | Marketplace `egm` (`egm-review`, `egm-drift-report`) |

## Guardrails

- Never write secrets, API keys, tokens, or private endpoints into any doc (key names only, e.g. `[SERVICE]_API_KEY`).
- Never invent features, endpoints, tables, or metrics the user did not confirm.
