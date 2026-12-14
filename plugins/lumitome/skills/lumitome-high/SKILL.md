---
name: lumitome-high
description: >-
  Aktifkan mode Lumitome High (Thinking: Gemini 4 Carbon, Search: Gemini 4 Hydrogen,
  Builder: Gemini 4 Neon rigor tinggi, Reviewer: Gemini 4 Carbon 2 sumbu paralel).
---

# Aktifkan Lumitome High

Jalankan perintah berikut untuk mengaktifkan dan memverifikasi mode **Lumitome High**:

```bash
python3 ~/.gemini/config/plugins/lumitome/scripts/lumi_ctl.py high
```

## Ketentuan Mode Lumitome High
- **Thinking (`lumi-thinking`)**: `Model: "pro"` (Gemini 4 Carbon · effort Medium) — analisis arsitektur, kontrak I/O, & strategi verifikasi.
- **Search (`lumi-search`)**: `Model: "flash_lite"` (Gemini 4 Hydrogen · effort Medium).
- **Builder (`lumi-builder`)**: `Model: "flash"` (Gemini 4 Neon · effort High/rigor tinggi) — wajib *Repro-Before-Edit* untuk bugfix + jalankan test & lint terkait + bukti `FACT`.
- **Reviewer (`lumi-reviewer`)**: `Model: "pro"` (Gemini 4 Carbon · effort Medium) — **WAJIB 2 sumbu paralel**: `[Reviewer-Spec]` (satu-satunya sumbu runner test independen penuh) ∥ `[Reviewer-Standards]` (audit `review-packet`/diff/konvensi/keamanan tanpa rerun test suite penuh).

Konfirmasikan secara singkat bahwa **Lumitome High** aktif. Jika user juga menyertakan tugas dalam pesan yang sama, langsung lanjutkan mengerjakannya memakai alur mode ini.
