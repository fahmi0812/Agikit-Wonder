# Scroll Craft — Bootstrap, Asset Commands & Verification Details

## 1. Environment & Workspace Bootstrap

Run preflight once before building (catches stripped `ffmpeg`, missing Playwright/Chrome, or workspace config):

```bash
node <skill>/scripts/doctor.mjs
node <skill>/scripts/workspace.mjs --ensure
```

Workspace resolution order (first hit wins):
1. `SCROLLCRAFT_HOME`
2. Nearest `.scrollcraft.json` (`{ "workspace": "..." }`)
3. `<project root>/scrollcraft`

Copy `engine/scrollcraft.js` and `engine/scrollcraft.css` into the build folder. **Never edit the engine per-project**—theme via CSS tokens (`--sc-canvas`, `--sc-surface`, `--sc-ink`, `--sc-ink-soft`, `--sc-accent`, `--sc-accent-ink`, `--sc-font-display`, `--sc-font-text`) and write bespoke markup/JS driven off `--sc-p` and `data-sc-*`.

---

## 2. Asset Generation & Scrub Encoding (`KIE_AI_API_KEY` Optional)

If using supplied photos/footage, skip `kie.mjs` and encode directly. If generating via `kie.ai`:

```bash
node <skill>/scripts/kie.mjs probe
node <skill>/scripts/kie.mjs still "<style preamble>\n\n<scene>" out/01-hero.png --ar 16:9 [--ref brand-can.png]
node <skill>/scripts/kie.mjs shot  "<camera move>" out/01-hero.png out/01.mp4 --dur 5
bash  <skill>/scripts/encode.sh out/01.mp4 assets/01.mp4
bash  <skill>/scripts/encode.sh out/01.mp4 assets/01-m.mp4 mobile
```

- Reuse **one style preamble verbatim** across every generated prompt for shoot cohesion.
- Encode with `encode.sh` (dense GOP, audio stripped) so scrubbing does not stall between keyframes.

---

## 3. Uniqueness & Fingerprint Gate (Full Experience Path)

Read `<workspace>/FINGERPRINTS.md` before planning acts. A full multi-act build should differ from prior rows on **at least 4 of 6 dimensions**: grammar, nav treatment, hero device, act-sequence shape, close pattern, and signature move.

---

## 4. Visual & Reduced-Motion Verification

```bash
cd <build project> && npm i playwright-core     # once
node <skill>/scripts/serve.mjs --root . --port 4500 &
node <skill>/scripts/shoot.mjs --url http://localhost:4500 --out lab/shots
node <skill>/scripts/shoot.mjs --url http://localhost:4500 --out lab/mobile --width 390 --height 844
node <skill>/scripts/shoot.mjs --url http://localhost:4500 --out lab/reduced --reduced-motion
```

- Inspect `sheet.png` across all acts for **dead scroll**, **text contrast over brightest video frame**, **focus/tab order**, and **engineered peak prominence**.
- If a mobile video bug is reported, deploy `references/device-diag.html` and test on a physical phone (`--lan`, stop server afterward).
