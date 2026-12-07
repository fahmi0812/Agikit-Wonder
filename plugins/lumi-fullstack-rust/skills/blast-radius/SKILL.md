---
name: blast-radius
description: "Find what a change could break somewhere else before it ships, beyond the diff, and prove the one fact it's safe because of by running real code instead of writing a speculative summary. Use for 'blast radius of X', 'what could this break', or reviewing a risky diff."
license: MIT
---

# Blast Radius

Find what a change breaks somewhere else, before it ships. Use for "blast radius of X", "what could this break", or reviewing a diff you don't fully trust yet.

Listing callers is not the job — grep finds those in a second. The job is finding the breakage grep won't show you.

## Don't trust your own writeup

A blast-radius writeup that sounds plausible is worthless unless backed by execution. Find the one or two facts the change's safety depends on and prove them by running real code.

### Evidence Ladder

For each fact the change's safety depends on, push it as far down this list as is cheap, and state explicitly where it stopped:

1. Claimed from memory — worthless on its own.
2. Pointed at the exact `file:line` or dependency source.
3. Walked the failure path step by step and showed it cannot reach.
4. **Ran it** — a script or test that calls the real code and fails loudly if wrong.
5. Reproduced/verified inside the running app.

Step 4 is usually one small script that imports the same library or module the app ships and invokes the exact behavior at risk.

## Steps

1. **Read the change thoroughly:** inspect `git diff`, recent commits (`git log`), changed/added/deleted symbols, and what now behaves differently — including implicit side effects the diff doesn't spell out.
2. **Find the one fact it's safe because of:** most risky changes are safe because of a single invariant (e.g., *"this call only drops expired cache entries and never touches active sessions"*). Identify that invariant first; if it holds, most risk paths clear at once.
3. **Look where grep stops:** read the actual source of called libraries (check pinned versions and local patches), trace execution order (microtasks, unmount/teardown, framework lifecycle), and trace non-symbol contracts: JSON API payloads, DB columns, wire formats, another language reading the same bytes, feature flags, and callers three hops downstream.
4. **Be honest about each risk:** assign a realistic likelihood and impact. Cite a real `file:line` for every claim (a search returning zero matches is still evidence), and never invent a caller or an API. Separate confirmed risks from cleared paths.
5. **Prove the one fact:** write and run a minimal script or test against the real code, and paste the observed command and output.
6. **Parallel check for wide changes:** when a diff spans multiple subsystems or wire boundaries, launch 2–3 read-only/verification subagents in parallel via `invoke_subagent` (`TypeName: "research"` or `"self"`, each assigned a distinct subsystem or failure surface) and merge only verified findings.

## Output Format

Write concisely without fluff, cite real code (`file:line`), and strip any secrets or private data before sharing:

- **What it does:** what changed, including non-obvious behavior.
- **The one fact it's safe because of:** state the invariant, the Evidence Ladder level reached (`1–5`), and the proof output (or mark **unproven**).
- **Risks:** how each breaks, `file:line`, likelihood, impact, and how to check/reproduce.
- **Cleared:** what you checked and why it is safe.
- **Before you merge:** the cheapest test or repro script that catches the real bug.
