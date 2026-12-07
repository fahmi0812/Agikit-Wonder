# Lumitome Agentic Modes (Antigravity Plugin)

Adaptasi native dari sistem delegasi 4 peran `/subagent` Lumitome untuk Antigravity — lengkap dengan 5 preset mode (`Low`, `Normal`, `Medium`, `High`, `Ultra`), penegakan hook (`PreInvocation`, `PreToolUse`, `Stop`), protokol `BLOCKED` satu pintu, dan guard keamanan global.

## 5 Mode Tersedia (Slash Command di Chat)

| Perintah | Thinking | Search | Builder | Reviewer | Rigor & Review |
|---|---|---|---|---|---|
| `/lumitome-low` | Neon (`flash`) | Hydrogen (`flash_lite`) | Hydrogen (`flash_lite`) | Neon (`flash`) | Fast-path 1–2 file, 1× review cepat |
| `/lumitome-normal` | Neon (`flash`) | Hydrogen (`flash_lite`) | Hydrogen (`flash_lite`) | Neon (`flash`) | Default · wajib test (`FACT`), 1× review menyeluruh |
| `/lumitome-medium` | Neon (`flash`) | Hydrogen (`flash_lite`) | Neon (`flash`) | Carbon (`pro`) | Plan bertahap + edge cases, 1× review Carbon |
| `/lumitome-high` | Carbon (`pro`) | Hydrogen (`flash_lite`) | Neon (`flash`) | Carbon (`pro`) | Repro-Before-Edit, **Review Carbon 2 sumbu paralel** |
| `/lumitome-ultra` | Carbon (`pro`) | Hydrogen (`flash_lite`) | Neon (`inherit` / `flash`) | Carbon (`pro`) | Pre-mortem + full test/lint, **Review Carbon 2 sumbu + Adversarial** |

**Tips untuk `Lumitome Ultra`:** jika dropdown chat utama diset ke **Gemini 4 Neon (ExtraHigh)**, `lumi-builder` otomatis mewarisi **Neon ExtraHigh** (`inherit`), sementara `Thinking`/`Reviewer` tetap di **Carbon (`pro`)** dan `Search` tetap di **Hydrogen (`flash_lite`)**.

## Kontrol Tambahan
- `/lumitome-status` — cek mode aktif, ubah alur `serial` / `paralel`, atau matikan sementara (`/lumitome-off` / `/lumitome-on`).
- Matikan/nyalakan seluruh plugin 1 klik di menu **Customizations → Plugins → Lumitome Agentic Modes**.
