---
name: video-shotcraft
description: 'Create cinematic product videos from frontend projects or webpages with Remotion, real page captures, shot cards, the Ink Press template, beat sync and sound design. Use for full product promos, reproducing Ink Press, single shot-card effects, or finding, adding, replacing and aligning sound effects in an existing product video or shot, including candidate-only SFX searches. 用真实页面、镜头卡与 Ink Press 模板制作产品宣传片；用户要求用 video-shotcraft 做视频、复刻模板、制作单镜头，或给已完成的产品片/镜头找音效候选、加音效、换音效、对齐声音时使用。'
license: Apache-2.0
---
# video-shotcraft：电影感产品视频制作

一个自包含的 Remotion 产品视频能力库：124 张镜头配方卡（附 demo 实现源码与画廊）、Ink Press 完整宣传片模板、可复用 `assets/lib/` 组件、Freesound 音效选材工具与 BGM 备选、六阶段工作流。

## 快速分流与 Smart Defaults

1. **仅处理已有视频/镜头的音效（SFX Fast-Path）：** 直接读 `references/sound-design.md` 与 `references/sfx-sourcing.md`。只要候选时执行 `sfx-source.py search` 并给出试听页，不下载、不改画面、不渲染。
2. **单镜头 / 指定镜头卡：** 例如点名 `deck-deal-flyin`、`row-embed`、`spotlight-hero-card` 等，先用 `gallery/api/library.json` 解析卡名与 `style-key`，完整阅读对应卡与“参考实现” demo TSX 后直接适配制作。
3. **完整宣传片（三种模式）：**
   - **模板路线（Ink Press）：** 用户点名 Ink Press 或需要同款结构时，读 `template/TEMPLATE.md` 按“换产品复现指南”替换文案、品牌色与截图。
   - **自主自由创作（默认推荐当用户已给出明确目标/URL且未要求逐步确认时）：** 读 `references/pipeline.md`，Agent 自主完成产品理解、视觉 spec、分镜、素材采集与渲染。
   - **共同创作：** 读 `references/guided-free-creation.md`，在产品简报、视觉方向、镜头映射与最终分镜处由用户确认后再批量采集渲染。
   - **Smart Default：** 若用户已提供项目路径/网址但未指定模式，做一次最小只读产品检查后，给出 **3 行精简方案 + 推荐模式** 直接推进或做轻量 1 次确认，不必用冗长模板话术阻塞流程。

---

## 核心制作原则

1. **真实页面优先真实截图：** 表现产品真实 UI 时起本地 dev server，用无头浏览器截全页 2x 纹理 + 元素级抠图 + `layout.json` 坐标表；敏感/密钥数据在采集前脱敏。
2. **视觉语言从产品自身生长：** 从产品设计系统/源码提取字体、层级、间距、圆角与配色写入设计 spec；套用模板或镜头卡时只继承运动语法与节奏，字体/配色/材质必须按目标产品重新蒙皮。
3. **电影感来自运镜、光影与留白：** 单主角完整动作弧、侧斜机位 orbit、riser→impact→sparkle 声音句式；一种动效手法全片只当一次主角；关键字标落定留 `>= 1s` 呼吸。
4. **强节奏 BGM 卡拍：** 若有强节奏 BGM，先读 `references/music-beat-sync.md` 做 BPM/瞬态网格分析再分镜，成片按需输出带 BGM 与纯 SFX 两版。
5. **用镜头卡必读对应 demo TSX：** 配方卡只给语义与参数表，准确的 demo 源码才是缓动、遮罩与避坑的真相。
6. **确定性渲染与独立终检：** 禁 `Date.now()` / `Math.random()`（使用固定种子 `mulberry32`）。交付前用 `npx remotion still` / ffmpeg 抽帧自检，并派干净上下文的 subagent 按 `references/final-review.md` 与 `references/aesthetic-rules.md` 做终检。

---

## 按需阅读索引

| 时机 | 读取文件 |
|---|---|
| 自主自由创作 | [references/pipeline.md](references/pipeline.md) |
| 共同创作（分阶段确认） | [references/guided-free-creation.md](references/guided-free-creation.md) |
| Ink Press 模板路线 | [template/TEMPLATE.md](template/TEMPLATE.md) |
| 强节奏 BGM 卡拍 | [references/music-beat-sync.md](references/music-beat-sync.md) |
| 声音设计与 Freesound 选材 | [references/sound-design.md](references/sound-design.md), [references/sfx-sourcing.md](references/sfx-sourcing.md) |
| 交付终检与审美规则 | [references/final-review.md](references/final-review.md), [references/aesthetic-rules.md](references/aesthetic-rules.md) |
| 动效工作台（`src/workbench.ts`） | [references/workbench.md](references/workbench.md) |
| 导出剪映工程 / 社交发布 | [references/jianying-export.md](references/jianying-export.md), [references/publish-upload-post.md](references/publish-upload-post.md) |

## 资产与工程速查

- **可复用组件 (`assets/lib/`)：** copy 进目标 Remotion 工程后自由修改（`PageCam`, `ClipCard`, `DigitRoll`, `FlashCut`, `Caption`, `FlatPanel`, `VerticalTicker`, `helpers`）。
- **页面采集 & 音效脚本：** `assets/scripts/capture-template.mjs`、`assets/scripts/sfx-source.py`（Freesound CC0/CC BY 选材与清单记录）。
- **模板工程 (`template/`) & 画廊 (`gallery/`)：** 完整工程 `template/`（`npm install && npx remotion render src/index.ts AiflPromo out/promo.mp4`）；画廊索引 `gallery/api/library.json`（在线样片：https://vincentwei1021.github.io/video-shotcraft/library.html ）。
- **交付收尾：** 可选打开动效工作台（`node workbench/scripts/open.mjs <工程目录>` → `http://localhost:5198`）或按用户需要导出剪映工程。
