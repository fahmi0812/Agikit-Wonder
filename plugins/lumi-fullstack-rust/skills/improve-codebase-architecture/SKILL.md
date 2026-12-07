---
name: improve-codebase-architecture
description: "Scan a codebase for deepening opportunities (turning shallow modules into deep ones), present them as a visual HTML report, then refine the chosen candidate through a focused decision interview and optional parallel interface exploration."
license: MIT
---

# Improve Codebase Architecture

Surface architectural friction and propose **deepening opportunities**: refactors that turn shallow modules into deep ones. The aim is testability and AI-navigability.

This workflow is informed by the project's domain model and built on a shared design vocabulary:

- Read [references/codebase-design.md](references/codebase-design.md) for the architecture vocabulary (**module**, **interface**, **depth**, **seam**, **adapter**, **leverage**, **locality**) and its principles (the deletion test, "the interface is the test surface", "one adapter = hypothetical seam, two = real"). Use these terms exactly in every suggestion, and don't drift into "component," "service," "API," or "boundary."
- The domain language in `GLOSSARY.md` gives names to good seams; ADRs in `docs/adr/` record decisions this workflow should not re-litigate.

## Fast-Path (Named Module or Subsystem)

When the user already named a specific module, file cluster, or subsystem to deepen:
1. Inspect the named files, callers, and tests directly in the current context (skip spawning a `research` subagent and skip generating a `$TMPDIR` HTML file).
2. Present the deepening diagnosis concisely in chat: **Files**, **Shallow-seam problem**, **Deepened interface proposal** (before/after), and **Tests/locality gained**, then confirm next steps.

*(For a **Broad Repo Scan**, follow the full process below.)*

## Process

### 1. Explore

**Scope before you scan: YAGNI.** Deepening a module pays off by making future changes to it easier, so put extra weight on the parts of the codebase that have recently changed. Decide *where* to look before you look:

- If the user named a direction (a module, a subsystem, a pain point), take it, and skip the inference below.
- Otherwise, walk back a good stretch of the commit history (`git log --oneline`) to find the codebase's hot spots, the files and areas that keep coming up, and let those paths pull your attention first. If the changes are scattered with no clear hot spot, widen the net.

Read the project's domain glossary (`GLOSSARY.md`) and any ADRs in the area you're touching first.

Then spawn a read-only exploration sub-agent with a fresh context window (`invoke_subagent`, `TypeName: "research"`) to walk the codebase. Don't follow rigid heuristics; explore organically and note where you experience friction:

- Where does understanding one concept require bouncing between many small modules?
- Where are modules **shallow**, with an interface nearly as complex as the implementation?
- Where have pure functions been extracted just for testability, but the real bugs hide in how they're called (no **locality**)?
- Where do tightly-coupled modules leak across their seams?
- Which parts of the codebase are untested, or hard to test through their current interface?

Apply the **deletion test** to anything you suspect is shallow: would deleting it concentrate complexity, or just move it? A "yes, concentrates" is the signal you want. For dependency categorization and seam discipline, consult [references/deepening.md](references/deepening.md).

### 2. Present candidates as an HTML report

Write a self-contained HTML file to the OS temp directory so nothing lands in the repo. Resolve the temp dir from `$TMPDIR` or `%TEMP%`, and write to `<tmpdir>/architecture-review-<timestamp>.html` so each run gets a fresh file. Open it for the user (`start <path>` on Windows, `open <path>` on macOS, `xdg-open <path>` on Linux) and tell them the absolute path.

The report uses **Tailwind via CDN** for layout and styling, and **Mermaid via CDN** for diagrams where a graph/flow/sequence reliably communicates the structure. Mix Mermaid with hand-crafted CSS/SVG visuals: use Mermaid when relationships are graph-shaped (call graphs, dependencies, sequences), and hand-built divs/SVG when you want something more editorial (mass diagrams, cross-sections, collapse animations). Each candidate gets a **before/after visualisation**.

For each candidate, render a card with:

- **Files**: which files/modules are involved
- **Problem**: why the current architecture is causing friction
- **Solution**: plain language description of what would change
- **Benefits**: explained in terms of locality and leverage, and how tests would improve
- **Before / After diagram**: side-by-side, custom-drawn, illustrating the shallowness and the deepening
- **Recommendation strength**: one of `Strong`, `Worth exploring`, `Speculative`, rendered as a badge

End the report with a **Top recommendation** section: which candidate you'd tackle first and why.

**Use `GLOSSARY.md` vocabulary for the domain, and [references/codebase-design.md](references/codebase-design.md) vocabulary for the architecture.**

**ADR conflicts**: if a candidate contradicts an existing ADR, only surface it when the friction is real enough to warrant revisiting the ADR. Mark it clearly in the card (e.g. a warning callout: *"contradicts ADR-0007, but worth reopening because…"*). Don't list every theoretical refactor an ADR forbids.

See [HTML-REPORT.md](HTML-REPORT.md) for the full HTML scaffold, diagram patterns, and styling guidance.

Do NOT propose concrete interfaces yet. After the file is written, ask the user: "Which of these would you like to explore?"

### 3. Decision interview & domain alignment

Once the user picks a candidate, run a focused decision interview directly (using `ask_question` or structured Q&A, or Antigravity `/grill-me` / `superpowers:brainstorming`) to walk the decision tree: constraints, dependencies, the shape of the deepened module, what sits behind the seam, and what tests survive.

Update domain artifacts inline as decisions crystallize:

- **Naming a deepened module after a concept not in `GLOSSARY.md`?** Add the term to `GLOSSARY.md` (create it lazily if needed).
- **Sharpening a fuzzy term during the conversation?** Update `GLOSSARY.md` right there.
- **User rejects the candidate with a load-bearing reason?** Offer an ADR in `docs/adr/` so future architecture reviews don't re-suggest it (skip ephemeral reasons like "not worth it right now").
- **Want to explore alternative interfaces for the deepened module?** Follow [references/design-it-twice.md](references/design-it-twice.md) using parallel `invoke_subagent` calls to compare 3+ distinct interface designs before implementing.
