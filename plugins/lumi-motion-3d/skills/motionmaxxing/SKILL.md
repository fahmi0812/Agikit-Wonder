---
name: motionmaxxing
description: 'Direct and build professional motion-graphics films (launch videos, product promos, feature reveals, brand stings, kinetic-type pieces, social ads, CTAs) that read as made by a senior motion designer, not AI slop. Uses a seek-safe GSAP runtime driven by measured curves, brand capture scripts, and scripted render gates (look.py, lint.mjs). Use for any request to make, plan, storyboard, fix or critique a motion graphic or promo video in HyperFrames or plain HTML.'
license: Apache-2.0
---
# motionmaxxing

Direct and build motion-graphics films where **every beat buys one belief**, **every shot hands off to the next**, and **every render is verified by scripted gates and your own eyes**.

`SKILL` = the folder containing this file. Work in your own project folder (e.g. `film/`).

## Core Craft Laws & Never-Ship Bans

- **Belongs to the brand:** Derived from its logo, core control, material, verb, and real UI—never a generic dark void + card template.
- **Show it, then say it:** Perform the claim on real/captured UI; every beat earns its place (`hook`, `turn`, `proof`, `cta`), with `proof` as the largest share.
- **Motion & handoff:** Cut mid-motion, never on rest; entries decelerate from oversize (`~1.5x–3.5x`, never `scale(0)`), exits accelerate; almost nothing fades between scenes; 1 focal point per frame inside a built world (ground + light + depth/texture).
- **Never ship:** Corner HUD labels, `01 / 06` counters, timecodes, deck layouts (*headline left, device right*), slogan triplets (*"Not just X. It's Y."*), letter-typed headlines outside product inputs, web-footer end cards held `> 1.4s`, or uninspected renders.
*(Full evidence & rules: [references/judgment.md](references/judgment.md), [references/slop.md](references/slop.md), [references/motion.md](references/motion.md).)*

## Scripted Gates (Computed on the Render)

| Gate | Pass Criteria | Checked By |
|---|---|---|
| `G0` render exists | Decodes, non-blank, moves, matches `--expect S`, audio non-silent if planned | `look.py` |
| `G1` proof readable | UI text `>= 0.04 H`, fragment `>= 0.55 W` or edge-cropped, lit in a world | Eye on `look/sheet.jpg` |
| `G2` no empty frame | No run of `> 3` consecutive flat frames | `look.py` |
| `G3` end card short | End hold `<= 1.4s`; final shot `<= 25%` of film | `look.py` |
| `G4` one hero/frame | Two panels only if one is `>= 2x` area or camera moves between them | Eye on `look/sheet.jpg` |
| `G5` no page chrome | No corner labels, counters, kickers, progress bars, or vibe-coded UI cards | `lint.mjs` |

---

## Choose Your Path

### Fast-Path (Brand Sting / Single Shot / Social Clip `<= 5s`)
1. Check environment (`bash "$SKILL/scripts/providers.sh"`) and capture brand assets if a URL is given (`brand.mjs`, `fetch_logo.mjs`).
2. Copy `templates/film.html` & `runtime/` to `film/`, build the beat using `Motion` (`runtime/README.md`) and `Motion.selfTest(M)`.
3. Render & verify with `render.mjs`, `look.py`, and `lint.mjs`, inspect `look/sheet.jpg`, and fix any gate fail.

### Full Film Path (Multi-Act Launch Video / Product Promo)
1. **Toolbox & Brand Capture:** Run `providers.sh`, then `brand.mjs <url> film/brand` and `fetch_logo.mjs` ([references/brand.md](references/brand.md)). Inspect `board.png` & `screens/`.
2. **One True Thing + Idea (`references/idea.md`):** Define Problem/Audience/Goal/Emotion and compare 2–3 distinct film concepts (pass cover-the-logo test).
3. **World & Storyboard (`references/director.md`, `references/world.md`, `references/layout.md`):** Write `film/STORYBOARD.md` with per-act ground, light, depth, texture, sound, hero moment, and beat table.
4. **Script & Sound (if VO/SFX planned; `references/sound-sync.md`):** `voice.py` → `sync.mjs` → `mix.py` (`-14 LUFS`). *(If no ElevenLabs key, note it in 1 line and build picture-first.)*
5. **Build Hardest Beat First:** Copy `templates/film.html` & `runtime/` to `film/`, verify stills via `render.mjs --still`, then complete remaining beats.
6. **Render, Inspect & Fix:**
   ```bash
   node "$SKILL/scripts/render.mjs" film/index.html film/draft.mp4 --scale 0.5
   python3 "$SKILL/scripts/look.py" film/draft.mp4 --out film/look --expect <planned_s>
   node "$SKILL/scripts/lint.mjs" film/index.html
   ```
   Open `look/sheet.jpg`, `mid.jpg`, and `strips.jpg`, verify `G0`–`G5`, fix issues in priority order, then render final pass (`--shutter 180 --subframes 8` if appropriate) and record numbers in `film/NOTE.md`.

## Reference Index

- Tools & flags: [references/tools.md](references/tools.md) · Runtime: [runtime/README.md](runtime/README.md)
- Mechanics: [references/type.md](references/type.md), [references/transitions.md](references/transitions.md), [references/ui-demo.md](references/ui-demo.md), [references/close.md](references/close.md)
