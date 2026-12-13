---
name: lumitome-low
description: >-
  Aktifkan mode Lumitome Low (Thinking: Gemini 4 Neon, Search: Gemini 4 Hydrogen,
  Builder: Gemini 4 Hydrogen, Reviewer: Gemini 4 Neon — fast-path aktif, 1x review cepat).
---

# Aktifkan Lumitome Low

Jalankan perintah berikut untuk mengaktifkan dan memverifikasi mode **Lumitome Low**:

```bash
python3 ~/.gemini/config/plugins/lumitome/scripts/lumi_ctl.py low
```

## Ketentuan Mode Lumitome Low
- **Thinking (`lumi-thinking`)**: `Model: "flash"` (Gemini 4 Neon · effort Medium) — spec ringkas 3–5 poin.
- **Search (`lumi-search`)**: `Model: "flash_lite"` (Gemini 4 Hydrogen · effort Medium).
- **Builder (`lumi-builder`)**: `Model: "flash_lite"` (Gemini 4 Hydrogen · effort Medium) — fast-path 1–2 file berisiko rendah boleh langsung ke Builder, wajib jalankan verifikasi nyata + bukti FACT.
- **Reviewer (`lumi-reviewer`)**: `Model: "flash"` (Gemini 4 Neon · effort Medium) — 1× review cepat (wajib `review-packet` + verifikasi mandiri bila Witness `UNRUN`/`STALE`/`FAILED`).

Konfirmasikan secara singkat bahwa **Lumitome Low** aktif. Jika user juga menyertakan tugas dalam pesan yang sama, langsung lanjutkan mengerjakannya memakai alur mode ini.
