---
name: lumitome-ultra
description: >-
  Aktifkan mode Lumitome Ultra (Thinking: Gemini 4 Carbon deep pre-mortem, Search: Gemini 4 Hydrogen,
  Builder: Gemini 4 Neon ExtraHigh-inherit/flash, Reviewer: Gemini 4 Carbon 2 sumbu + adversarial audit).
---

# Aktifkan Lumitome Ultra

Jalankan perintah berikut untuk mengaktifkan dan memverifikasi mode **Lumitome Ultra**:

```bash
python3 ~/.gemini/config/plugins/lumitome/scripts/lumi_ctl.py ultra
```

## Ketentuan Mode Lumitome Ultra
- **Thinking (`lumi-thinking`)**: `Model: "pro"` (Gemini 4 Carbon · effort High/deep rigor) — deep architecture + **Pre-Mortem 3 risiko/edge-cases**.
- **Search (`lumi-search`)**: `Model: "flash_lite"` (Gemini 4 Hydrogen · effort Medium) — eksplorasi menyeluruh (boleh paralel ≤3).
- **Builder (`lumi-builder`)**: `Model: "inherit"` otomatis bila chat utama memakai **Gemini 4 Neon (ExtraHigh)**, selain itu `Model: "flash"` (Gemini 4 Neon) — wajib *Repro-Before-Edit* + implementasi produksi + full test & lint + bukti `FACT`.
- **Reviewer (`lumi-reviewer`)**: `Model: "pro"` (Gemini 4 Carbon · effort High/adversarial rigor) — **WAJIB 2 sumbu paralel + Adversarial Audit**: `[Reviewer-Spec & Adversarial]` (satu-satunya sumbu runner test independen penuh) ∥ `[Reviewer-Standards & Security]` (audit `review-packet`/diff/konvensi/keamanan tanpa rerun test suite penuh).

Konfirmasikan secara singkat bahwa **Lumitome Ultra** aktif. Jika user juga menyertakan tugas dalam pesan yang sama, langsung lanjutkan mengerjakannya memakai alur mode ini.
