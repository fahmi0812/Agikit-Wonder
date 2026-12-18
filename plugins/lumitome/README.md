# Lumitome Agentic Modes (Antigravity Plugin)

Adaptasi native dari sistem delegasi 4 peran `/subagent` Lumitome untuk Antigravity — lengkap dengan 5 preset mode (`Low`, `Normal`, `Medium`, `High`, `Ultra`), penegakan hook (`PreInvocation`, `PreToolUse`, `Stop`), protokol `BLOCKED` satu pintu, dan guard keamanan global.

## 5 Mode Tersedia (Slash Command di Chat)

| Perintah | Thinking | Search | Builder | Reviewer | Design Critic | Rigor & Review |
|---|---|---|---|---|---|---|
| `/lumitome-low` | `Gemini Helium (High)` | `Gemini Helium (Low)` | `Gemini Helium (Medium)` | `Gemini Neon (Medium)` | `Gemini Neon (Medium)` | Fast-path 1–2 file, 1× review cepat |
| `/lumitome-normal` | `Gemini Neon (Medium)` | `Gemini Helium (Medium)` | `Gemini Helium (High)` | `Gemini Neon (High)` | `Gemini Neon (High)` | Default · wajib test (`FACT`), 1× review menyeluruh |
| `/lumitome-medium` | `Gemini Neon (High)` | `Gemini Helium (Medium)` | `Gemini Neon (High)` | `Gemini Neon (XHigh)` | `Gemini Neon (High)` | Plan bertahap + edge cases, 1× review `Neon (XHigh)` |
| `/lumitome-high` | `Gemini Carbon (Medium)` | `Gemini Helium (Medium)` | `Gemini Neon (High)` | `Gemini Neon (High)` [Spec] \|\| `Gemini Carbon (Medium)` [Standards] | `Gemini Carbon (Medium)` | Repro-Before-Edit, **Review 2 sumbu paralel (split per axis)** |
| `/lumitome-ultra` | `Gemini Carbon (High)` | `Gemini Helium (Medium)` | `Gemini Neon (XHigh)` | `Gemini Carbon (High)` | `Gemini Carbon (High)` | Pre-mortem + full test/lint, **Review Carbon 2 sumbu + Adversarial** |

- **`agikit-design-critic`:** otomatis memakai model kelas Reviewer per mode (`Gemini Neon (Medium/High)` di Low–Medium, `Gemini Carbon (Medium/High)` di High–Ultra).
- **Anti-Downgrade `Lumitome Ultra`:** `lumi-builder` selalu memakai **`Gemini Neon (XHigh)`** secara eksplisit (tidak turun meski chat utama memakai `Neon (Medium/High)`).
- **Fallback Antigravity lama** *(jika enum eksplisit tidak tersedia)*: `Helium->flash_lite`, `Neon->flash`, `Carbon->pro`.

## Kontrol Tambahan
- `/lumitome-status` — cek mode aktif, ubah alur `serial` / `paralel`, atau matikan sementara (`/lumitome-off` / `/lumitome-on`).
- Matikan/nyalakan seluruh plugin 1 klik di menu **Customizations → Plugins → Lumitome Agentic Modes**.
