---
name: lumitome-medium
description: >-
  Aktifkan mode Lumitome Medium (Thinking: Gemini 4 Neon rigor tinggi, Search: Gemini 4 Hydrogen,
  Builder: Gemini 4 Neon rigor tinggi, Reviewer: Gemini 4 Carbon).
---

# Aktifkan Lumitome Medium

Jalankan perintah berikut untuk mengaktifkan dan memverifikasi mode **Lumitome Medium**:

```bash
/usr/bin/python3 ~/.gemini/config/plugins/lumitome/scripts/lumi_ctl.py medium
```

## Ketentuan Mode Lumitome Medium
- **Thinking (`lumi-thinking`)**: `Model: "flash"` (Gemini 4 Neon · effort High/rigor tinggi) — rencana bertahap + identifikasi edge cases & dampak lintas file.
- **Search (`lumi-search`)**: `Model: "flash_lite"` (Gemini 4 Hydrogen · effort Medium).
- **Builder (`lumi-builder`)**: `Model: "flash"` (Gemini 4 Neon · effort High/rigor tinggi) — implementasi rapi + test terkait + bukti `FACT`.
- **Reviewer (`lumi-reviewer`)**: `Model: "pro"` (Gemini 4 Carbon · effort Medium) — 1× audit kelas Carbon terhadap spec, kualitas kode, dan hasil test.

Konfirmasikan secara singkat bahwa **Lumitome Medium** aktif. Jika user juga menyertakan tugas dalam pesan yang sama, langsung lanjutkan mengerjakannya memakai alur mode ini.
