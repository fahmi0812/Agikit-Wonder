---
name: lumitome-normal
description: >-
  Aktifkan mode Lumitome Normal (Thinking: Gemini 4 Neon, Search: Gemini 4 Hydrogen,
  Builder: Gemini 4 Hydrogen rigor tinggi, Reviewer: Gemini 4 Neon rigor tinggi — default).
---

# Aktifkan Lumitome Normal

Jalankan perintah berikut untuk mengaktifkan dan memverifikasi mode **Lumitome Normal**:

```bash
/usr/bin/python3 ~/.gemini/config/plugins/lumitome/scripts/lumi_ctl.py normal
```

## Ketentuan Mode Lumitome Normal
- **Thinking (`lumi-thinking`)**: `Model: "flash"` (Gemini 4 Neon · effort Medium) — spec + acceptance criteria jelas.
- **Search (`lumi-search`)**: `Model: "flash_lite"` (Gemini 4 Hydrogen · effort Medium).
- **Builder (`lumi-builder`)**: `Model: "flash_lite"` (Gemini 4 Hydrogen · effort High/rigor tinggi) — wajib jalankan test/verifikasi nyata + lampirkan `FACT`.
- **Reviewer (`lumi-reviewer`)**: `Model: "flash"` (Gemini 4 Neon · effort High/rigor tinggi) — 1× review menyeluruh (Standards + Spec + cek diff).

Konfirmasikan secara singkat bahwa **Lumitome Normal** aktif. Jika user juga menyertakan tugas dalam pesan yang sama, langsung lanjutkan mengerjakannya memakai alur mode ini.
