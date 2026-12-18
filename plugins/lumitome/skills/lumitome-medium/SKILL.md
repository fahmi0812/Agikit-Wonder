---
name: lumitome-medium
description: >-
  Aktifkan mode Lumitome Medium (Thinking: Gemini Neon (High), Search: Gemini Helium (Medium),
  Builder: Gemini Neon (High), Reviewer: Gemini Neon (XHigh), Design Critic: Gemini Neon (High)).
---

# Aktifkan Lumitome Medium

Jalankan perintah berikut untuk mengaktifkan dan memverifikasi mode **Lumitome Medium**:

```bash
python3 ~/.gemini/config/plugins/lumitome/scripts/lumi_ctl.py medium
```

## Ketentuan Mode Lumitome Medium
- **Thinking (`lumi-thinking`)**: `Model: "Gemini Neon (High)"` — rencana bertahap + identifikasi edge cases & dampak lintas file.
- **Search (`lumi-search`)**: `Model: "Gemini Helium (Medium)"`.
- **Builder (`lumi-builder`)**: `Model: "Gemini Neon (High)"` — implementasi rapi + test terkait + bukti `FACT`.
- **Reviewer (`lumi-reviewer`)**: `Model: "Gemini Neon (XHigh)"` — 1× audit menyeluruh terhadap spec, kualitas kode, dan hasil test.
- **Design Critic (`agikit-design-critic`)**: `Model: "Gemini Neon (High)"`.
- *Fallback Antigravity lama*: `Helium->flash_lite, Neon->flash, Carbon->pro`.

Konfirmasikan secara singkat bahwa **Lumitome Medium** aktif. Jika user juga menyertakan tugas dalam pesan yang sama, langsung lanjutkan mengerjakannya memakai alur mode ini.
