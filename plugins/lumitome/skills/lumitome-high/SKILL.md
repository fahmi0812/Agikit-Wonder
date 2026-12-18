---
name: lumitome-high
description: >-
  Aktifkan mode Lumitome High (Thinking: Gemini Carbon (Medium), Search: Gemini Helium (Medium),
  Builder: Gemini Neon (High), Reviewer: Gemini Neon (High) [Spec] || Gemini Carbon (Medium) [Standards],
  Design Critic: Gemini Carbon (Medium)).
---

# Aktifkan Lumitome High

Jalankan perintah berikut untuk mengaktifkan dan memverifikasi mode **Lumitome High**:

```bash
python3 ~/.gemini/config/plugins/lumitome/scripts/lumi_ctl.py high
```

## Ketentuan Mode Lumitome High
- **Thinking (`lumi-thinking`)**: `Model: "Gemini Carbon (Medium)"` — analisis arsitektur, kontrak I/O, & strategi verifikasi.
- **Search (`lumi-search`)**: `Model: "Gemini Helium (Medium)"`.
- **Builder (`lumi-builder`)**: `Model: "Gemini Neon (High)"` — wajib *Repro-Before-Edit* untuk bugfix + jalankan test & lint terkait + bukti `FACT`.
- **Reviewer (`lumi-reviewer`)**: **WAJIB 2 sumbu paralel**: `[Reviewer-Spec]` (`Model: "Gemini Neon (High)"`, satu-satunya sumbu runner test independen penuh) ∥ `[Reviewer-Standards]` (`Model: "Gemini Carbon (Medium)"`, audit `review-packet`/diff/konvensi/keamanan tanpa rerun test suite penuh; default jika axis ambigu: `Gemini Carbon (Medium)`).
- **Design Critic (`agikit-design-critic`)**: `Model: "Gemini Carbon (Medium)"`.
- *Fallback Antigravity lama*: `Helium->flash_lite, Neon->flash, Carbon->pro`.

Konfirmasikan secara singkat bahwa **Lumitome High** aktif. Jika user juga menyertakan tugas dalam pesan yang sama, langsung lanjutkan mengerjakannya memakai alur mode ini.
