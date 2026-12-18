---
name: lumitome-low
description: >-
  Aktifkan mode Lumitome Low (Thinking: Gemini Helium (High), Search: Gemini Helium (Low),
  Builder: Gemini Helium (Medium), Reviewer & Design Critic: Gemini Neon (Medium) — fast-path aktif, 1x review cepat).
---

# Aktifkan Lumitome Low

Jalankan perintah berikut untuk mengaktifkan dan memverifikasi mode **Lumitome Low**:

```bash
python3 ~/.gemini/config/plugins/lumitome/scripts/lumi_ctl.py low
```

## Ketentuan Mode Lumitome Low
- **Thinking (`lumi-thinking`)**: `Model: "Gemini Helium (High)"` — spec ringkas 3–5 poin.
- **Search (`lumi-search`)**: `Model: "Gemini Helium (Low)"`.
- **Builder (`lumi-builder`)**: `Model: "Gemini Helium (Medium)"` — fast-path 1–2 file berisiko rendah boleh langsung ke Builder, wajib jalankan verifikasi nyata + bukti `FACT`.
- **Reviewer (`lumi-reviewer`)**: `Model: "Gemini Neon (Medium)"` — 1× review cepat (wajib `review-packet` + verifikasi mandiri bila Witness `UNRUN`/`STALE`/`FAILED`).
- **Design Critic (`agikit-design-critic`)**: `Model: "Gemini Neon (Medium)"`.
- *Fallback Antigravity lama*: `Helium->flash_lite, Neon->flash, Carbon->pro`.

Konfirmasikan secara singkat bahwa **Lumitome Low** aktif. Jika user juga menyertakan tugas dalam pesan yang sama, langsung lanjutkan mengerjakannya memakai alur mode ini.
