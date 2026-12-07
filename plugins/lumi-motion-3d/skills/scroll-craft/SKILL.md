---
name: scroll-craft
description: 'Build premium scroll-driven landing pages for service, product, food, and drink brands. Plan the visitor journey, page grammar, emotional peak, and bespoke signature move. Create dimensional heroes with independent visual planes, restrained motion, and separate mobile composition. Use supplied photos and footage or generate photoreal assets through kie.ai, write semantic HTML, and verify desktop, mobile, and reduced-motion scroll states visually. Use for "scrollcraft", "scroll craft", "layered hero", "premium hero", "cinematic hero", "scrollytelling", "scroll animation site", "a site where scrolling plays a video", "Apple-style landing page", "3D scroll world", "interactive landing page", "make my brand a scroll experience", "this looks like a template", or requests for a distinctive website that feels like an experience rather than a document.'
license: MIT
allowed-tools: Bash, Read, Write, Edit, Glob, Grep, AskUserQuestion
---

# scroll-craft

Treat scroll as a timeline: real semantic HTML on top of choreographed visual planes, where each section earns its scroll room and behaves differently enough that the visitor keeps scrolling.

## Spine Rules

1. **Variety is the product.** Full pages use 4+ distinct device families and never the same device twice in a row ([references/devices.md](references/devices.md)).
2. **Photographic by default** unless the brand is genuinely illustrated—no default clay diorama ([references/worlds.md](references/worlds.md)).
3. **Dimensional layered hero.** Plan independently moving background, subject, foreground, and atmospheric planes before generating assets ([references/hero-depth.md](references/hero-depth.md)).
4. **Deliberate structure.** Pick a grammar rather than repeating one skeleton ([references/uniqueness.md](references/uniqueness.md), [references/approved-collection.md](references/approved-collection.md)).

---

## Step 0: Quick Brief (3 Core Inputs — Or Auto-Infer)

If the user has already provided brand context, assets, or creative delegation (*"use your judgment"*), **do not block with an 8-question interview**—infer missing details, record assumptions in `BRIEF.md`, and proceed. Otherwise, ask **one compact pass** covering only what is missing:

1. **Product, audience & single goal:** What is it, who is it for, and what one action should the visitor take?
2. **Visual vibe & structure:** 3–5 mood words (or non-website references) + whether the page should feel like **distinct chapters/devices** or **one continuous journey** ([references/worldflight.md](references/worldflight.md)).
3. **Available assets:** Photos, product shots, footage, brand kit/URL (real assets always beat generated ones).

---

## Choose Your Path

### Fast-Path (Layered Hero / 2–3 Section Landing Page / Existing Site Upgrade)
1. Inspect existing brand tokens/HTML and read [references/hero-depth.md](references/hero-depth.md) + [references/taste.md](references/taste.md).
2. Copy `engine/scrollcraft.js` & `engine/scrollcraft.css` (do not modify the engine); build semantic HTML from `references/template.html` with at least 2–3 distinct scroll devices and a layered hero.
3. Verify desktop, mobile (`390x844`), and `prefers-reduced-motion` visually, then report what was verified.

### Full Experience Path (Multi-Act Scrollytelling Flagship)
1. **Bootstrap:** Run `doctor.mjs` & `workspace.mjs --ensure` (see [references/workflow-details.md](references/workflow-details.md)).
2. **Journey, Feel & Score:** Map 4–7 beats (`BRIEF.md` with feeling curve + 1 engineered peak in [references/feel.md](references/feel.md)), choose a grammar from [references/uniqueness.md](references/uniqueness.md), invent 1 bespoke signature move, and clear `<workspace>/FINGERPRINTS.md`.
3. **Assets:** Grade/encode supplied media or generate via `kie.mjs` + `encode.sh` ([references/assets.md](references/assets.md)). Inspect every generated frame before wiring.
4. **Build:** Author real semantic HTML (`<h1>`, `<p>`, `data-sc-*`) with CSS tokens from [references/taste.md](references/taste.md) and patterns from [references/devices.md](references/devices.md).
5. **Scroll Verification:** Capture desktop, mobile, and reduced-motion strips via `shoot.mjs` ([references/verify.md](references/verify.md)), inspect `sheet.png` for dead scroll, contrast, and focus order, and log the build row to `FINGERPRINTS.md`.

---

## Non-Negotiable Craft Bans

- **No scroll cues** (*"scroll to explore"*, animated mouse icons) or `01 / 06` section counters.
- **No `em` dashes** in visible copy; **no invented stats**; **no text baked into images**.
- **No full-frame dark overlays** (use targeted scrims only behind text).
- **No `transition: all`** or animating layout properties (`width`/`height`/`top`/`left`)—stick to `transform`, `opacity`, and `clip-path`.
- **Mute & strip audio** on all scrub clips (`encode.sh` handles this).
