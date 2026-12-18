---
name: lumitome-normal
description: >-
  Aktifkan mode Lumitome Normal (Thinking: Gemini Neon (Medium), Search: Gemini Helium (Medium),
  Builder: Gemini Helium (High), Reviewer & Design Critic: Gemini Neon (High) — default).
---

# Aktifkan Lumitome Normal

Jalankan perintah berikut untuk mengaktifkan dan memverifikasi mode **Lumitome Normal**:

```bash
python3 ~/.gemini/config/plugins/lumitome/scripts/lumi_ctl.py normal
```

## Ketentuan Mode Lumitome Normal
- **Thinking (`lumi-thinking`)**: `Model: "Gemini Neon (Medium)"` — spec + acceptance criteria jelas.
- **Search (`lumi-search`)**: `Model: "Gemini Helium (Medium)"`.
- **Builder (`lumi-builder`)**: `Model: "Gemini Helium (High)"` — wajib jalankan test/verifikasi nyata + lampirkan `FACT`.
- **Reviewer (`lumi-reviewer`)**: `Model: "Gemini Neon (High)"` — 1× review menyeluruh (Standards + Spec + cek diff & Witness).
- **Design Critic (`agikit-design-critic`)**: `Model: "Gemini Neon (High)"`.
- *Fallback Antigravity lama*: `Helium->flash_lite, Neon->flash, Carbon->pro`.

Konfirmasikan secara singkat bahwa **Lumitome Normal** aktif. Jika user juga menyertakan tugas dalam pesan yang sama, langsung lanjutkan mengerjakannya memakai alur mode ini.
