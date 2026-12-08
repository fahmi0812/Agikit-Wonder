<div align="center">

<img src="assets/logo.png" alt="Agikit-Wonder" width="180" />

# Agikit-Wonder

Agikit-Wonder adalah bundel agentic modular mutakhir untuk **Antigravity** (8 plugin native + 5 Mode Lumitome + 3 MCP lokal) dan **Harness AI lainnya** (Claude Code, Cursor, Codex, OpenCode, Gemini CLI) dilengkapi dengan portable BM25 Skill Router.

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Plugins](https://img.shields.io/badge/Plugins-8-emerald.svg)](router/CATALOG.md)
[![Skills](https://img.shields.io/badge/Skills-78-purple.svg)](router/CATALOG.md)
[![Antigravity + Universal](https://img.shields.io/badge/Antigravity-Universal-orange.svg)](router/AGENTS-UNIVERSAL.md)

</div>

---

## 1. Install via Prompt di Antigravity (Recommended)

Salin prompt di bawah ini ke chat Antigravity Anda:

```markdown
Tolong klon repositori https://github.com/fahmi0812/Agikit-Wonder.git ke direktori sementara, jalankan `python3 scripts/install.py --target antigravity` (atau `python scripts/install.py --target antigravity` di Windows), lalu verifikasi seluruh 8 plugin & 3 server MCP (`lumitome-codemem`, `lumi-rust-blender`, `lumi-cloakbrowser`) via `GetAllPlugins` serta `python3 router/skill_router.py --self-test` (atau `python router/skill_router.py --self-test`). Tampilkan kartu Marketplace resmi Google untuk memasang:
- Modern Web Guidance (`antigravity-plugins-official/plugin/modern-web-guidance-plugin`)
- Elephant-Goldfish Model (EGM) (`antigravity-plugins-official/plugin/egm`)
```

---

## 2. Install via Prompt di Harness Lain (Claude Code, Cursor, Codex, OpenCode, Gemini CLI)

Salin prompt di bawah ini ke AI harness Anda:

```markdown
Tolong klon repositori https://github.com/fahmi0812/Agikit-Wonder.git ke direktori sementara, jalankan `./install.sh --target claude` atau `python scripts/install.py --target claude` (sesuaikan target dengan harness yang sedang digunakan seperti `cursor`, `codex`, `opencode`, atau `generic`), tautkan panduan `AGENTS-UNIVERSAL.md`, dan gunakan `python router/skill_router.py "<ringkasan tugas>" --top 5` agar hanya memuat maksimal 5 skill relevan per tugas untuk efisiensi konteks.
```

---

## 3. Install Manual via Terminal (Lintas-Platform Windows, Linux, & macOS)

Jalankan perintah berikut di terminal Anda:

- **Linux / macOS:**
  ```bash
  git clone https://github.com/fahmi0812/Agikit-Wonder.git
  cd Agikit-Wonder
  ./install.sh --target antigravity   # Atau pilih: claude, cursor, codex, opencode, generic
  ```

- **Windows PowerShell:**
  ```powershell
  git clone https://github.com/fahmi0812/Agikit-Wonder.git
  cd Agikit-Wonder
  .\install.ps1 --target antigravity   # Atau: python scripts/install.py --target antigravity
  ```

---

## 4. Daftar 8 Plugin Modular

| Nama Plugin | Jumlah Skill | MCP Terkait | Fokus Domain |
| :--- | :---: | :--- | :--- |
| **agikit-loopdesign** | 10 | - | Desain UI iteratif, design tokens, dan taste-skill anti-slop |
| **lumi-cad-sipil** | 7 | - | CAD parametrik, build123d, DXF, dan DFM manufaktur |
| **lumi-fullstack-rust** | 8 | `lumitome-codemem` | Arsitektur Rust, fast-anything, OWASP security & stack diagram |
| **lumi-gamedev-godot** | 27 | - | Godot 4.7 gamedev (2D/3D, shader, AI, network & testing) |
| **lumi-motion-3d** | 10 | `lumi-motion-3d_lumi-rust-blender` | Blender 3D, GSAP, Remotion video & motionmaxxing |
| **lumi-office-kuliah** | 9 | - | Akademik Indonesia (EYD V, tesis), presentasi & dokumen |
| **lumi-stealth-browser** | 1 | `lumi-stealth-browser_lumi-cloakbrowser` | Penjelajahan privat anti-deteksi dan manajemen cookie |
| **lumitome** | 6 | `lumitome_lumitome-codemem` | Orkestrasi multi-agen 4 peran dengan 5 mode eksekusi |

Lihat daftar skill selengkapnya di [router/CATALOG.md](router/CATALOG.md).

---

## 5. 5 Mode Lumitome

Lumitome menyediakan 5 mode eksekusi multi-agen serial/paralel untuk kontrol kualitas dan kecepatan kerja agen:

| Mode | Thinking | Search | Builder | Reviewer | Karakteristik & Rigor |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Lumitome Low** (`/lumitome-low`) | Neon | Hydrogen | Hydrogen | Neon | Fast-path cepat (1-2 file), 1x review cepat. |
| **Lumitome Normal** (`/lumitome-normal`) | Neon | Hydrogen | Hydrogen | Neon | Standar default, Builder wajib jalankan test, 1x review menyeluruh. |
| **Lumitome Medium** (`/lumitome-medium`) | Neon | Hydrogen | Neon | Carbon | Perencanaan bertahap, edge cases, review Carbon. |
| **Lumitome High** (`/lumitome-high`) | Carbon | Hydrogen | Neon | Carbon | Arsitektur ketat, Repro-Before-Edit, Review Carbon 2 sumbu paralel. |
| **Lumitome Ultra** (`/lumitome-ultra`) | Carbon | Hydrogen | Neon | Carbon | Deep pre-mortem, full test/lint, Review Carbon 2 sumbu + Adversarial Audit. |

Gunakan `/lumitome-status` untuk memeriksa atau mengganti mode yang sedang aktif.

---

## 6. Keamanan, Privasi & Lisensi

- **Zero Kredensial & Telemetri:** Repositori ini bersih dari file `.env`, kunci privat SSH, token API, dan telemetri tersembunyi.
- **Safety Guard Bawaan:** Pemblokiran otomatis terhadap eksekusi `git push --force`, penulisan ke branch `main`, penggunaan `sudo`, serta akses langsung ke file sensitif.
- **Kebijakan CAPTCHA:** Penggunaan ekstensi penjelajahan privat (`CloakBrowser`) diwajibkan untuk berhenti total pada tantangan CAPTCHA / anti-bot manusia.
- **Lisensi:** Didistribusikan di bawah [Lisensi MIT](LICENSE). Lihat juga catatan [NOTICE.md](NOTICE.md).
