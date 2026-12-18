---
name: lumitome-ultra
description: >-
  Aktifkan mode Lumitome Ultra (Thinking: Gemini Carbon (High) deep pre-mortem, Search: Gemini Helium (Medium),
  Builder: Gemini Neon (XHigh), Reviewer & Design Critic: Gemini Carbon (High) 2 sumbu + adversarial audit).
---

# Aktifkan Lumitome Ultra

Jalankan perintah berikut untuk mengaktifkan dan memverifikasi mode **Lumitome Ultra**:

```bash
python3 ~/.gemini/config/plugins/lumitome/scripts/lumi_ctl.py ultra
```

## Ketentuan Mode Lumitome Ultra
- **Thinking (`lumi-thinking`)**: `Model: "Gemini Carbon (High)"` — deep architecture + **Pre-Mortem 3 risiko/edge-cases**.
- **Search (`lumi-search`)**: `Model: "Gemini Helium (Medium)"` — eksplorasi menyeluruh (boleh paralel ≤3).
- **Builder (`lumi-builder`)**: `Model: "Gemini Neon (XHigh)"` (eksplisit tanpa *downgrade* meski chat utama `Neon (Medium/High)`) — wajib *Repro-Before-Edit* + implementasi produksi + full test & lint + bukti `FACT`.
- **Reviewer (`lumi-reviewer`)**: `Model: "Gemini Carbon (High)"` — **WAJIB 2 sumbu paralel + Adversarial Audit**: `[Reviewer-Spec & Adversarial]` (satu-satunya sumbu runner test independen penuh) ∥ `[Reviewer-Standards & Security]` (audit `review-packet`/diff/konvensi/keamanan tanpa rerun test suite penuh).
- **Design Critic (`agikit-design-critic`)**: `Model: "Gemini Carbon (High)"`.
- *Fallback Antigravity lama*: `Helium->flash_lite, Neon->flash, Carbon->pro`.

Konfirmasikan secara singkat bahwa **Lumitome Ultra** aktif. Jika user juga menyertakan tugas dalam pesan yang sama, langsung lanjutkan mengerjakannya memakai alur mode ini.
